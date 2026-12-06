"""Risk (indicator score) and confidence calculation. Pure functions, no I/O."""

from dataclasses import dataclass

from app.rules.scoring import (
    BANDS,
    CATEGORY_WEIGHTS,
    COERCION_BONUS,
    CORROBORATION_BONUS,
    INCONCLUSIVE_LABEL,
    LLM_MIN_SCORING_CONFIDENCE,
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


def compute_risk(findings: list[RawFinding]) -> RiskResult:
    """One weight per category, scaled by the strongest severity in it; never negative."""
    strongest: dict[Category, Severity] = {}
    for finding in findings:
        if not is_scoring_eligible(finding):
            continue
        current = strongest.get(finding.category)
        if current is None or _SEV_ORDER[finding.severity] > _SEV_ORDER[current]:
            strongest[finding.category] = finding.severity
    contributions = {
        cat: CATEGORY_WEIGHTS[cat] * SEVERITY_FACTOR[sev] for cat, sev in strongest.items()
    }
    total = sum(contributions.values())
    present = set(contributions)
    if present & ACTION_REQUEST_CATEGORIES and present & PRESSURE_CATEGORIES:
        total += CORROBORATION_BONUS
    if present & LURE_CATEGORIES and present & PRESSURE_CATEGORIES:
        total += LURE_PRESSURE_BONUS
    if Category.AUTHORITY_IMPERSONATION in present and present & {
            Category.FEAR_OR_THREAT, Category.SECRECY_OR_ISOLATION}:
        total += COERCION_BONUS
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
) -> Confidence:
    """Confidence in the *assessment*, independent of how high or low the risk score is."""
    if not extraction_complete or text_len < 25:
        return Confidence.LOW
    if intel_status == IntelStatus.MATCH:
        return Confidence.HIGH
    scored = [f for f in findings if is_scoring_eligible(f)]
    if not scored:
        # Nothing found: only the contextual model reading the whole text lends some assurance.
        return Confidence.MEDIUM if llm_used and text_len >= 60 else Confidence.LOW
    points = 0
    categories = {f.category for f in scored}
    points += 1 if len(categories) >= 2 else 0
    points += 1 if len(categories) >= 3 else 0
    points += 1 if any(f.confidence == Confidence.HIGH and f.start is not None for f in scored) else 0
    points += 1 if text_len >= 60 else 0
    points += 1 if llm_used and llm_agreed else 0
    if points >= 4:
        return Confidence.HIGH
    return Confidence.MEDIUM if points >= 2 else Confidence.LOW
