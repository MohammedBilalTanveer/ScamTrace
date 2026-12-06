"""Risk (indicator score) and confidence calculation. Pure functions, no I/O."""

from dataclasses import dataclass

from app.rules.scoring import (
    BANDS,
    CATEGORY_WEIGHTS,
    COERCION_BONUS,
    CONFIDENCE_MIN_WORDS_FOR_HIGH,
    CONFIDENCE_MIN_WORDS_FOR_MEDIUM,
    CONFIDENCE_SHORT_LINE_CHARS,
    CORROBORATION_BONUS,
    INCONCLUSIVE_LABEL,
    LLM_CRITICAL_ASK_FLOOR,
    LLM_MIN_SCORING_CONFIDENCE,
    LLM_ONLY_SCORE_CAP,
    LLM_UNCORROBORATED_CAP,
    LURE_CATEGORIES,
    LURE_PRESSURE_BONUS,
    SEVERITY_FACTOR,
)
from app.rules.taxonomy import ACTION_REQUEST_CATEGORIES, PRESSURE_CATEGORIES
from app.schemas.common import (
    Category,
    Confidence,
    EvidenceSource,
    IntelStatus,
    Severity,
    Verdict,
)
from app.services.rule_engine import RawFinding

_SEV_ORDER = {Severity.LOW: 0, Severity.MEDIUM: 1, Severity.HIGH: 2, Severity.CRITICAL: 3}
_CONF_ORDER = {Confidence.LOW: 0, Confidence.MEDIUM: 1, Confidence.HIGH: 2}


@dataclass
class RiskResult:
    score: int
    verdict: Verdict
    label: str
    contributions: dict[Category, float]  # category -> points, sorted by points desc


def is_scoring_eligible(finding: RawFinding) -> bool:
    """LLM findings below the minimum confidence are shown but never raise the score."""
    if finding.source == EvidenceSource.LLM_CONTEXTUAL:
        return _CONF_ORDER[finding.confidence] >= _CONF_ORDER[Confidence(LLM_MIN_SCORING_CONFIDENCE)]
    return True


def band_for(score: int) -> tuple[Verdict, str]:
    for lower, verdict, label in BANDS:
        if score >= lower:
            return verdict, label
    return Verdict.NO_STRONG_INDICATORS, BANDS[-1][2]


def _is_uncorroborated_llm(finding: RawFinding) -> bool:
    return finding.source == EvidenceSource.LLM_CONTEXTUAL and not finding.corroborated


def compute_risk(findings: list[RawFinding]) -> RiskResult:
    """One weight per category, scaled by the strongest severity in it; never negative.

    Categories supported only by uncorroborated LLM findings are dampened (see scoring config).
    """
    strongest: dict[Category, Severity] = {}
    solid: set[Category] = set()
    for finding in findings:
        if not is_scoring_eligible(finding):
            continue
        current = strongest.get(finding.category)
        if current is None or _SEV_ORDER[finding.severity] > _SEV_ORDER[current]:
            strongest[finding.category] = finding.severity
        if not _is_uncorroborated_llm(finding):
            solid.add(finding.category)
    raw_points = {cat: CATEGORY_WEIGHTS[cat] * SEVERITY_FACTOR[sev] for cat, sev in strongest.items()}
    core = {c: v for c, v in raw_points.items() if c in solid}
    weak = {c: v for c, v in raw_points.items() if c not in solid}
    core_total = sum(core.values())
    weak_total = sum(weak.values())
    weak_cap = LLM_UNCORROBORATED_CAP if core_total > 0 else LLM_ONLY_SCORE_CAP
    weak_used = min(weak_total, weak_cap)
    factor = weak_used / weak_total if weak_total else 0.0
    contributions = {**core, **{c: v * factor for c, v in weak.items()}}
    total = core_total + weak_used
    present = set(core)  # bonuses never come from dampened findings
    if present & ACTION_REQUEST_CATEGORIES and present & PRESSURE_CATEGORIES:
        total += CORROBORATION_BONUS
    if present & LURE_CATEGORIES and present & PRESSURE_CATEGORIES:
        total += LURE_PRESSURE_BONUS
    if Category.AUTHORITY_IMPERSONATION in present and present & {
            Category.FEAR_OR_THREAT, Category.SECRECY_OR_ISOLATION}:
        total += COERCION_BONUS
    if core_total == 0:
        total = min(total, LLM_ONLY_SCORE_CAP)
    if any(f.critical_ask and is_scoring_eligible(f) for f in findings):
        total = max(total, LLM_CRITICAL_ASK_FLOOR)
    score = max(0, min(100, round(total)))
    verdict, label = band_for(score)
    ordered = dict(sorted(contributions.items(), key=lambda kv: kv[1], reverse=True))
    return RiskResult(score, verdict, label, ordered)


def inconclusive_label() -> str:
    return INCONCLUSIVE_LABEL


def compute_confidence(
    *,
    findings: list[RawFinding],
    text_len: int,
    extraction_complete: bool,
    llm_used: bool,
    llm_agreed: bool,
    intel_status: IntelStatus,
    llm_attempted: bool = False,
    text: str | None = None,
) -> Confidence:
    """Confidence in the *assessment*, independent of how high or low the risk score is.

    Computed here only: the model's self-reported confidence is never used. Caps (see scoring
    config): short or context-free input, LLM-only evidence and a degraded LLM call all limit it.
    """
    if not extraction_complete or text_len < 25:
        return Confidence.LOW
    if intel_status == IntelStatus.MATCH:
        return Confidence.HIGH
    scored = [f for f in findings if is_scoring_eligible(f)]
    independent = [f for f in scored if f.source != EvidenceSource.LLM_CONTEXTUAL]
    cap = Confidence.HIGH
    if text is not None:
        words = len(text.split())
        has_link = "://" in text or "www." in text.lower()
        single_line = "\n" not in text.strip()
        if words < CONFIDENCE_MIN_WORDS_FOR_MEDIUM:
            cap = Confidence.LOW
        elif words < CONFIDENCE_MIN_WORDS_FOR_HIGH or (
                single_line and not has_link and text_len < CONFIDENCE_SHORT_LINE_CHARS):
            cap = Confidence.MEDIUM
    if not scored:
        # Nothing found: only the contextual model reading the whole text lends some assurance.
        base = Confidence.MEDIUM if llm_used and text_len >= 60 else Confidence.LOW
        return _min_conf(base, cap)
    if not independent:
        cap = _min_conf(cap, Confidence.MEDIUM)  # the model alone is not corroboration
        if all(_is_uncorroborated_llm(f) for f in scored):
            cap = Confidence.LOW
    if llm_attempted and not llm_used:
        cap = _min_conf(cap, Confidence.MEDIUM)  # the contextual check failed or degraded
    points = 0
    categories = {f.category for f in scored}
    points += 1 if len(categories) >= 2 else 0
    points += 1 if len(categories) >= 3 else 0
    points += 1 if any(f.confidence == Confidence.HIGH and f.start is not None
                       for f in independent) else 0
    points += 1 if text_len >= 60 else 0
    points += 1 if llm_used and llm_agreed and independent else 0
    base = Confidence.HIGH if points >= 4 else Confidence.MEDIUM if points >= 2 else Confidence.LOW
    return _min_conf(base, cap)


def _min_conf(a: Confidence, b: Confidence) -> Confidence:
    return a if _CONF_ORDER[a] <= _CONF_ORDER[b] else b
