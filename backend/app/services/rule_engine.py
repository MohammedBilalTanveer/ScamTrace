"""Deterministic rule engine: turns text (and URLs found in it) into evidence-backed raw findings."""

from dataclasses import dataclass, field

from app.core.errors import AppError
from app.rules.brands import BRANDS
from app.rules.negation import CLAUSE_BREAK
from app.rules.signals import (
    BRAND_MENTIONS,
    NEGATION_AFTER,
    NEGATION_BEFORE,
    NEGATION_INSIDE,
    SIGNALS,
    Signal,
)
from app.rules.signals_intent import INTENT_SIGNALS
from app.rules.signals_kn import KN_SIGNALS
from app.schemas.common import (
    Category,
    Confidence,
    EvidenceSource,
    ScamType,
    Severity,
)
from app.services.url_parser import ParsedUrl, UrlIndicator, find_urls, parse_url

MAX_PER_CATEGORY = 2
NEGATION_WINDOW = 45
URL_ACTION = (
    "Do not open this link. To use the service, type its official website address yourself or "
    "open the official app."
)


@dataclass
class RawFinding:
    category: Category
    severity: Severity
    confidence: Confidence
    title: str
    explanation: str
    action: str
    source: EvidenceSource  # rule_engine | url_parser | llm_contextual | threat_intelligence
    quote: str | None = None
    start: int | None = None
    end: int | None = None
    component: str | None = None
    rule_id: str = ""
    scam_types: tuple[ScamType, ...] = ()
    evidence_source: EvidenceSource = EvidenceSource.USER_TEXT
    # LLM findings only: False when no rule/URL evidence supports them (they are then dampened).
    corroborated: bool = True
    # LLM findings only: a grounded, non-negated explicit ask (gets the score floor).
    critical_ask: bool = False


@dataclass
class RuleResult:
    findings: list[RawFinding] = field(default_factory=list)
    urls: list[tuple[ParsedUrl, int, int, str]] = field(default_factory=list)  # parsed,start,end,text


def _clause(text: str, start: int, end: int, limit: int = 120) -> str:
    """The clause around [start, end): bounded by , ; . ! ? newline or danda (and `limit`)."""
    lo = max(0, start - limit)
    hi = min(len(text), end + limit)
    left = max((text.rfind(c, lo, start) for c in CLAUSE_BREAK), default=-1)
    right_hits = [i for i in (text.find(c, end, hi) for c in CLAUSE_BREAK) if i >= 0]
    return text[max(left + 1, lo):min(right_hits) if right_hits else hi]


def _guarded_out(text: str, start: int) -> bool:
    window = text[max(0, start - NEGATION_WINDOW):start]
    return bool(NEGATION_BEFORE.search(window))


def _run_signal(signal: Signal, text: str, has_url: bool = True) -> list[RawFinding]:
    out: list[RawFinding] = []
    if signal.requires_url and not has_url:
        return out
    for pattern in signal.patterns:
        for match in pattern.finditer(text):
            if signal.clause_exclude is not None and signal.clause_exclude.search(
                    _clause(text, match.start(), match.end())):
                continue
            if signal.guarded and (
                _guarded_out(text, match.start()) or NEGATION_INSIDE.search(match.group(0))
                or NEGATION_AFTER.search(text[match.end():match.end() + 25])
            ):
                continue
            out.append(RawFinding(
                category=signal.category, severity=signal.severity, confidence=signal.confidence,
                title=signal.title, explanation=signal.explanation, action=signal.action,
                source=EvidenceSource.RULE_ENGINE, quote=match.group(0), start=match.start(),
                end=match.end(), rule_id=signal.id, scam_types=signal.scam_types,
            ))
            if len(out) >= 6:
                return out
    return out


def _overlaps(a: RawFinding, b: RawFinding) -> bool:
    return a.start is not None and b.start is not None and a.end is not None and b.end is not None \
        and a.start < b.end and b.start < a.end


def _limit_per_category(findings: list[RawFinding]) -> list[RawFinding]:
    kept: list[RawFinding] = []
    for finding in sorted(findings, key=lambda f: (f.start if f.start is not None else -1)):
        same = [k for k in kept if k.category == finding.category]
        if len(same) >= MAX_PER_CATEGORY or any(_overlaps(k, finding) for k in same):
            continue
        kept.append(finding)
    return kept


def _component_span(url_text: str, parsed: ParsedUrl, component: str) -> tuple[int, int] | None:
    needle = {"host": parsed.host, "port": f":{parsed.port}" if parsed.port else ""}.get(component)
    if not needle:
        return None
    index = url_text.lower().find(needle.lower())
    if index < 0 or url_text[index:index + len(needle)].lower() != needle.lower():
        return None
    return index, index + len(needle)


def url_indicator_findings(
    parsed: ParsedUrl, url_text: str, offset: int | None,
) -> list[RawFinding]:
    """Findings for a parsed URL. `offset` is where url_text begins in the analysed text."""
    out: list[RawFinding] = []
    for ind in parsed.indicators:
        out.append(_indicator_to_finding(ind, parsed, url_text, offset))
    return out


def _indicator_to_finding(
    ind: UrlIndicator, parsed: ParsedUrl, url_text: str, offset: int | None,
) -> RawFinding:
    span = _component_span(url_text, parsed, ind.component)
    if span is None:
        span = (0, len(url_text))
    start, end = span
    quote = url_text[start:end]
    confidence = Confidence.HIGH if ind.severity in (Severity.HIGH, Severity.CRITICAL) \
        else Confidence.MEDIUM
    return RawFinding(
        category=ind.category, severity=ind.severity, confidence=confidence, title=ind.title,
        explanation=ind.explanation, action=URL_ACTION, source=EvidenceSource.URL_PARSER,
        quote=quote, start=None if offset is None else offset + start,
        end=None if offset is None else offset + end, component=ind.component,
        rule_id=f"url:{ind.code}", scam_types=(ScamType.PHISHING_CREDENTIALS,),
        evidence_source=EvidenceSource.URL_PARSER,
    )


def _text_brand_findings(
    text: str, parsed_urls: list[ParsedUrl], url_spans: list[tuple[int, int]],
    has_request: bool, has_threat: bool,
) -> list[RawFinding]:
    """Brand named in the text while linked pages are not that brand's official domains."""
    out: list[RawFinding] = []
    official_by_name = {b.name: b.official for b in BRANDS}
    for name, pattern in BRAND_MENTIONS:
        # Mentions inside a URL are already covered by the URL's own indicators.
        match = next((m for m in pattern.finditer(text)
                      if not any(s <= m.start() < e for s, e in url_spans)), None)
        if not match:
            continue
        official = official_by_name.get(name, frozenset())
        foreign = [u for u in parsed_urls if u.registered_domain not in official]
        if foreign and len(foreign) == len(parsed_urls):
            out.append(RawFinding(
                Category.BRAND_IMPERSONATION, Severity.HIGH, Confidence.MEDIUM,
                f"Mentions {name} but links elsewhere",
                f"The message presents itself as {name}, but the link goes to "
                f"{foreign[0].registered_domain}, which is not one of its known official domains.",
                "Do not use the link. Contact the company through its official app or website.",
                EvidenceSource.RULE_ENGINE, match.group(0), match.start(), match.end(),
                rule_id="brand_vs_link",
                scam_types=(ScamType.PHISHING_CREDENTIALS, ScamType.BANKING_KYC),
            ))
            break
        if not parsed_urls and (has_request or has_threat):
            out.append(RawFinding(
                Category.BRAND_IMPERSONATION, Severity.MEDIUM, Confidence.LOW,
                f"Claims to be from {name}",
                f"The message uses the {name} name while asking for sensitive action. The sender's "
                "identity cannot be verified from the message.",
                "Contact the company using the number on your card or its official app.",
                EvidenceSource.RULE_ENGINE, match.group(0), match.start(), match.end(),
                rule_id="brand_claim",
                scam_types=(ScamType.PHISHING_CREDENTIALS, ScamType.BANKING_KYC),
            ))
            break
    return out


def run_rules(
    text: str, url_limit: int = 5, known_urls: list[tuple[str, int, int]] | None = None,
) -> RuleResult:
    """Run every deterministic check over `text`. Offsets refer to code points of `text`.

    `known_urls` are (url_text, start, end) spans the caller already located (e.g. the URL
    endpoint's own input); URL-looking substrings overlapping them are not analysed twice.
    """
    result = RuleResult()
    raw: list[RawFinding] = []
    has_url = bool(known_urls) or bool(find_urls(text, limit=1))
    for signal in (*SIGNALS, *INTENT_SIGNALS, *KN_SIGNALS):
        raw.extend(_run_signal(signal, text, has_url))

    known = list(known_urls or [])
    spans = known + [
        u for u in find_urls(text, limit=url_limit)
        if not any(u[1] < k[2] and k[1] < u[2] for k in known)
    ]
    parsed_for_brand: list[ParsedUrl] = []
    for url_text, start, end in spans[:url_limit]:
        try:
            parsed = parse_url(url_text)
        except AppError:
            if "@" in url_text and "//" in url_text:
                raw.append(RawFinding(
                    Category.LOOKALIKE_DOMAIN, Severity.HIGH, Confidence.HIGH,
                    "Link hides its real destination behind a username",
                    "Text before an @ sign in a link is ignored by browsers; the real destination "
                    "is what comes after it.",
                    URL_ACTION, EvidenceSource.URL_PARSER, url_text, start, end,
                    component="url", rule_id="url:userinfo_trick",
                    evidence_source=EvidenceSource.URL_PARSER,
                ))
            continue
        result.urls.append((parsed, start, end, url_text))
        parsed_for_brand.append(parsed)
        raw.extend(url_indicator_findings(parsed, url_text, start))

    categories = {f.category for f in raw}
    has_request = bool(categories & {Category.OTP_HARVESTING, Category.CREDENTIAL_HARVESTING,
                                     Category.UPFRONT_PAYMENT})
    has_threat = bool(categories & {Category.FEAR_OR_THREAT, Category.URGENCY_PRESSURE})
    url_spans = [(item[1], item[2]) for item in result.urls]
    raw.extend(_text_brand_findings(text, parsed_for_brand, url_spans, has_request, has_threat))

    result.findings = _limit_per_category(raw)
    return result
