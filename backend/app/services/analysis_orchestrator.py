"""Coordinates the hybrid pipeline:

validate -> deterministic rules -> (optional) reputation lookup -> (optional) AI context ->
evidence verification -> risk + confidence -> Scam DNA -> response.

The final report is always assembled here from validated signals; model prose never decides
the score.
"""

import asyncio
import logging
import re
import secrets
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.core.config import Settings
from app.rules.scoring import (
    LLM_CRITICAL_ASK_CATEGORIES,
    LLM_INSTALL_ASK_PATTERN,
    LLM_SKIP_MIN_CATEGORIES,
    LLM_SKIP_RULE_SCORE,
    LLM_WARNING_PATTERN,
    MIN_TEXT_CHARS_FOR_ANALYSIS,
    RELATED_CATEGORY_GROUPS,
    SEVERITY_FACTOR,
)
from app.rules.signals import NEGATION_AFTER, NEGATION_BEFORE, NEGATION_INSIDE
from app.rules.taxonomy import CATEGORY_TITLES, RULES_VERSION
from app.rules.topics import HINT_WEIGHT, TOPICS
from app.schemas.analysis import (
    AnalysisResponse,
    EngineInfo,
    Evidence,
    Extraction,
    Finding,
    Intelligence,
    UrlAssessment,
)
from app.schemas.common import (
    AnalysisStatus,
    Category,
    Confidence,
    EvidenceSource,
    ExtractionMethod,
    IntelStatus,
    Language,
    ScamType,
    Severity,
    Verdict,
)
from app.services import report_text
from app.services.circuit_breaker import CircuitBreaker
from app.services.evidence_validator import clean_quote, locate_quote, sanitize_model_text
from app.services.llm_provider import (
    COOLING_DOWN,
    ContextAnalyzer,
    LlmFinding,
    LlmOutput,
    ProviderError,
    classify_exception,
)
from app.services.localization import LanguageRequest, localize_response
from app.services.risk_engine import (
    compute_confidence,
    compute_risk,
    inconclusive_label,
    is_scoring_eligible,
)
from app.services.rule_engine import RawFinding, RuleResult, run_rules, url_indicator_findings
from app.services.scam_dna_builder import build_scam_dna
from app.services.text_normalizer import has_analyzable_content, normalize_text
from app.services.threat_intelligence import IntelResult, ThreatIntelProvider
from app.services.url_parser import HIDDEN_CHARACTERS, ParsedUrl, parse_url, strip_hidden

log = logging.getLogger("scamtrace.analysis")

_SEV_ORDER = {Severity.LOW: 0, Severity.MEDIUM: 1, Severity.HIGH: 2, Severity.CRITICAL: 3}
_THREAT_WORDS = {
    "SOCIAL_ENGINEERING": "phishing or deceptive content",
    "MALWARE": "malware",
    "UNWANTED_SOFTWARE": "unwanted software",
    "POTENTIAL_HARMFUL_APPLICATION": "harmful apps",
}
_GENERIC_ACTION = "Verify independently through an official channel before acting."
_FINDING_ACTIONS = {
    Category.MALICIOUS_REPUTATION_MATCH: "Do not open the link. If you already did, use the "
                                         "Safety Coach.",
}


@dataclass
class TextContext:
    """What the pipeline needs to know about where the analysed text came from."""

    method: ExtractionMethod = ExtractionMethod.DIRECT_TEXT
    complete: bool = True
    truncated: bool = False
    notes: list[str] = field(default_factory=list)
    default_source: EvidenceSource = EvidenceSource.USER_TEXT
    source_at: Callable[[int], EvidenceSource] | None = None  # offset -> evidence source
    known_urls: list[tuple[str, int, int]] = field(default_factory=list)
    extra_findings: list[RawFinding] = field(default_factory=list)
    extra_limitations: list[str] = field(default_factory=list)
    allow_llm: bool = True
    inconclusive_reason: str | None = None
    language: LanguageRequest = field(default_factory=LanguageRequest)


class AnalysisOrchestrator:
    def __init__(
        self, settings: Settings, llm: ContextAnalyzer | None, intel: ThreatIntelProvider,
    ) -> None:
        self.settings = settings
        self.llm = llm
        self.intel = intel
        self._llm_slots = asyncio.Semaphore(settings.llm_concurrency)
        self.breaker = CircuitBreaker(
            settings.llm_breaker_threshold, settings.llm_breaker_cooldown_seconds)

    @property
    def provider_name(self) -> str:
        """'gemini', 'openai' or 'none' (a custom injected analyzer reports its own `name`)."""
        if self.llm is None:
            return "none"
        return str(getattr(self.llm, "name", "custom"))

    @property
    def mode(self) -> str:
        return "live" if self.llm is not None else "degraded_demo"

    @property
    def provider_status(self) -> str:
        """'unconfigured' | 'ok' | 'cooling_down'. Never calls the provider."""
        return "unconfigured" if self.llm is None else self.breaker.state

    # ---- public entry points -----------------------------------------------------------------

    async def analyze_text(
        self, raw: str, language: LanguageRequest | None = None, input_source: str = "text",
    ) -> AnalysisResponse:
        normalized = normalize_text(raw, self.settings.max_text_chars)
        is_voice_transcript = input_source == "voice_transcript"
        ctx = TextContext(
            method=ExtractionMethod.VOICE_TRANSCRIPT if is_voice_transcript
            else ExtractionMethod.DIRECT_TEXT,
            notes=normalized.notes,
            extra_limitations=[
                "Analysed from a voice recording transcript you reviewed. "
                "Misheard words can change the result."
            ] if is_voice_transcript else [],
            language=language or LanguageRequest(),
        )
        return await self.run(normalized.text, ctx)

    async def analyze_url(
        self, raw_url: str, context_text: str | None, language: LanguageRequest | None = None,
    ) -> AnalysisResponse:
        parsed = parse_url(raw_url, self.settings.max_url_chars)  # raises INVALID_URL
        # Hidden (zero-width / bidi) characters never reach the analysed text or display fields.
        url_text = strip_hidden(raw_url).strip()
        prefix = ""
        notes: list[str] = []
        if url_text != raw_url.strip():
            notes.append("Invisible or direction-changing characters were removed; they are "
                         "sometimes used to hide wording.")
        if context_text and context_text.strip():
            ctx_norm = normalize_text(context_text, self.settings.max_text_chars)
            prefix = ctx_norm.text + "\n"
            notes.extend(ctx_norm.notes)
        if parsed.assumed_scheme:
            notes.append("No http/https was given, so https:// was assumed for analysis.")
        text = prefix + url_text
        # The rule engine re-parses the cleaned URL, so the hidden-character indicator (only
        # visible on the raw input) is carried over as an extra finding.
        hidden = [f for f in url_indicator_findings(parsed, url_text, len(prefix))
                  if f.rule_id == f"url:{HIDDEN_CHARACTERS}"]
        ctx = TextContext(
            method=ExtractionMethod.URL_ONLY if not prefix else ExtractionMethod.DIRECT_TEXT,
            notes=notes, known_urls=[(url_text, len(prefix), len(text))],
            allow_llm=bool(prefix), language=language or LanguageRequest(),
            extra_findings=hidden,
        )
        return await self.run(text, ctx, primary_url=parsed)

    # ---- core --------------------------------------------------------------------------------

    async def run(
        self, text: str, ctx: TextContext, primary_url: ParsedUrl | None = None,
    ) -> AnalysisResponse:
        rules: RuleResult = run_rules(text, known_urls=ctx.known_urls)
        raw = list(rules.findings) + list(ctx.extra_findings)

        # Reputation lookups for the links we found (at most 3, deduplicated).
        intel_result, intel_findings = await self._reputation(rules, text)
        raw.extend(intel_findings)

        analyzable = has_analyzable_content(text, MIN_TEXT_CHARS_FOR_ANALYSIS) or bool(rules.urls)
        pre = compute_risk(raw)
        llm_used = False
        llm_attempted = False
        llm_agreed = False
        notes: list[str] = []
        if self._should_call_llm(ctx, text, pre.score, len(pre.contributions), analyzable):
            llm_attempted = True
            llm_out, llm_error = await self._call_llm(
                text, sorted({c.value for c in pre.contributions}), ctx.language.rendered)
            if llm_out is not None:
                llm_used = True
                added, dropped, agreed = self._merge_llm(text, raw, llm_out)
                raw.extend(added)
                llm_agreed = agreed
                if dropped:
                    notes.append(f"{dropped} AI-suggested finding(s) were discarded because their "
                                 "evidence could not be verified in the text.")
            elif llm_error == COOLING_DOWN:
                notes.append("AI contextual check skipped: the AI provider failed several times "
                             "in a row, so it is paused for a short time. Only built-in rules "
                             "were applied.")
            else:
                notes.append(f"AI contextual check unavailable ({llm_error}).")

        findings = self._finalize(text, raw, ctx)
        risk = compute_risk(raw)
        eligible_raw = [r for r in raw if is_scoring_eligible(r)]

        inconclusive_reason = self._inconclusive_reason(
            ctx, analyzable, findings, llm_attempted, llm_used)
        if inconclusive_reason:
            verdict, label, score = Verdict.INCONCLUSIVE, inconclusive_label(), None
            confidence = Confidence.LOW
        else:
            verdict, label, score = risk.verdict, risk.label, risk.score
            confidence = compute_confidence(
                findings=raw, text_len=len(text), extraction_complete=ctx.complete,
                llm_used=llm_used, llm_agreed=llm_agreed, intel_status=intel_result.status,
                llm_attempted=llm_attempted, text=text)

        primary = self._primary_type(eligible_raw, verdict, text)
        status = self._status(verdict, ctx, llm_attempted, llm_used, intel_result, rules)
        url_assessment = self._url_assessment(primary_url, rules)
        intelligence = Intelligence(
            provider=intel_result.provider, status=intel_result.status,
            checked_at=intel_result.checked_at, disclosure=intel_result.disclosure)

        response = AnalysisResponse(
            analysis_id="an_" + secrets.token_urlsafe(9),
            status=status, verdict=verdict, risk_score=score, risk_label=label,
            confidence=confidence, primary_category=primary,
            secondary_categories=list(risk.contributions)[:6],
            summary=report_text.build_summary(
                verdict, label, findings, primary, inconclusive_reason),
            findings=findings,
            scam_dna=build_scam_dna(findings) if verdict != Verdict.INCONCLUSIVE else [],
            url_assessment=url_assessment,
            extraction=Extraction(
                method=ctx.method, complete=ctx.complete, text=text, truncated=ctx.truncated,
                notes=ctx.notes),
            intelligence=intelligence,
            recommended_actions=report_text.build_actions(findings, verdict),
            limitations=report_text.build_limitations(
                method=ctx.method, llm_used=llm_used, llm_attempted=llm_attempted,
                degraded=self.llm is None, urls_seen=bool(rules.urls),
                intel_status=intel_result.status, extraction_complete=ctx.complete,
                extra=ctx.extra_limitations),
            engine=EngineInfo(
                mode=self.mode, llm_used=llm_used,  # type: ignore[arg-type]
                rules_version=RULES_VERSION, notes=notes),
            created_at=datetime.now(UTC).isoformat(),
        )
        response = localize_response(response, ctx.language, inconclusive_reason)
        log.info("analysis_done", extra={
            "event": "analysis", "mode": self.mode, "llm_used": llm_used,
            "provider_status": intel_result.status.value})
        return response

    # ---- stages ------------------------------------------------------------------------------

    def _should_call_llm(
        self, ctx: TextContext, text: str, rule_score: int, n_categories: int, analyzable: bool,
    ) -> bool:
        if self.llm is None or not ctx.allow_llm or not analyzable:
            return False
        if not has_analyzable_content(text, 20):
            return False
        # Rules alone are overwhelming: skip the paid call.
        return not (rule_score >= LLM_SKIP_RULE_SCORE and n_categories >= LLM_SKIP_MIN_CATEGORIES)

    async def _call_llm(
        self, text: str, rule_categories: list[str], language: Language = Language.EN,
    ) -> tuple[LlmOutput | None, str]:
        """One provider call (never a second translation call), guarded by the breaker."""
        assert self.llm is not None
        if not self.breaker.allow():
            return None, COOLING_DOWN
        budget = self.settings.llm_timeout * (self.settings.llm_retries + 1) + 6
        try:
            # English keeps the v1 two-argument call so existing adapters keep working unchanged.
            call = (self.llm.analyze(text, rule_categories) if language == Language.EN
                    else self.llm.analyze(text, rule_categories, response_language=language.value))
            async with self._llm_slots:
                out = await asyncio.wait_for(call, budget)
        except ProviderError as exc:
            kind: str = exc.kind
        except TimeoutError:
            kind = "timeout"
        except Exception as exc:
            kind = classify_exception(exc).kind
        else:
            self.breaker.record_success()
            return out, ""
        self.breaker.record_failure(kind)
        return None, kind

    def _merge_llm(
        self, text: str, existing: list[RawFinding], out: LlmOutput,
    ) -> tuple[list[RawFinding], int, bool]:
        added: list[RawFinding] = []
        dropped = 0
        rule_categories = {r.category for r in existing}
        supporting = {r.category for r in existing if r.source != EvidenceSource.LLM_CONTEXTUAL}
        agreed = False
        scam_type = out.scam_type if out.scam_type not in (
            ScamType.NONE_DETECTED, ScamType.OTHER) else None
        for item in out.findings[:10]:
            exists, start, end = locate_quote(text, item.quote)
            if not exists:
                dropped += 1
                continue
            quote = clean_quote(item.quote)
            if item.category in rule_categories:
                agreed = True
            overlap = any(
                e.category == item.category and e.start is not None and start is not None
                and end is not None and e.end is not None and e.start < end and start < e.end
                for e in existing + added)
            if overlap or sum(1 for e in existing + added if e.category == item.category) >= 2:
                continue
            state = self._critical_ask_state(text, item, start, end)
            if state == "negated":
                continue  # a warning sentence, never a request: do not show or score it
            explanation = sanitize_model_text(item.explanation, 300)
            corroborated = self._llm_corroborated(item, supporting) or state == "ask"
            added.append(RawFinding(
                category=item.category, severity=item.severity, confidence=item.confidence,
                title=CATEGORY_TITLES[item.category],
                explanation=explanation if len(explanation) >= 10 else
                "The wording matches a known scam tactic.",
                action=_FINDING_ACTIONS.get(item.category, _GENERIC_ACTION),
                source=EvidenceSource.LLM_CONTEXTUAL, quote=quote, start=start, end=end,
                rule_id="llm", scam_types=(scam_type,) if scam_type else (),
                corroborated=corroborated, critical_ask=state == "ask",
            ))
        return added, dropped, agreed

    @staticmethod
    def _llm_corroborated(item: LlmFinding, supporting: set[Category]) -> bool:
        """True if a rule/URL/reputation finding supports the same or a related category."""
        if item.category in supporting:
            return True
        return any(item.category in group and supporting & group
                   for group in RELATED_CATEGORY_GROUPS)

    @staticmethod
    def _critical_ask_state(
        text: str, item: LlmFinding, start: int | None, end: int | None,
    ) -> str:
        """'ask' (grounded explicit request), 'negated' (inside a warning) or 'none'."""
        if item.category not in LLM_CRITICAL_ASK_CATEGORIES or start is None or end is None:
            return "none"
        quote = text[start:end]
        sentence_start = max(text.rfind(c, 0, start) for c in ".!?\n\u0964") + 1
        before = text[sentence_start:start]
        after = text[end:end + 25]
        if (re.search(LLM_WARNING_PATTERN, before, re.IGNORECASE | re.UNICODE)
                or NEGATION_BEFORE.search(text[max(0, start - 45):start])
                or NEGATION_AFTER.search(after) or NEGATION_INSIDE.search(quote)):
            return "negated"
        if (item.category == Category.UNEXPECTED_ATTACHMENT_OR_DOWNLOAD
                and not re.search(LLM_INSTALL_ASK_PATTERN, quote, re.IGNORECASE)):
            return "none"
        return "ask"

    async def _reputation(
        self, rules: RuleResult, text: str,
    ) -> tuple[IntelResult, list[RawFinding]]:
        if not self.intel.enabled or not rules.urls:
            return IntelResult(IntelStatus.NOT_REQUESTED, self.intel.name), []
        seen: set[str] = set()
        targets: list[tuple[ParsedUrl, int, int, str]] = []
        for item in rules.urls:
            if item[0].normalized_url not in seen and len(targets) < 3:
                seen.add(item[0].normalized_url)
                targets.append(item)
        results = await asyncio.gather(
            *(self.intel.check(t[0].normalized_url) for t in targets), return_exceptions=True)
        clean: list[IntelResult] = []
        findings: list[RawFinding] = []
        for target, result in zip(targets, results, strict=True):
            if isinstance(result, BaseException):
                clean.append(IntelResult(IntelStatus.ERROR, self.intel.name))
                continue
            clean.append(result)
            if result.status == IntelStatus.MATCH:
                names = ", ".join(sorted({_THREAT_WORDS.get(t, "a known threat")
                                          for t in result.threat_types})) or "a known threat"
                _, start, end, url_text = target
                findings.append(RawFinding(
                    Category.MALICIOUS_REPUTATION_MATCH, Severity.CRITICAL, Confidence.HIGH,
                    "Link found on a threat list",
                    f"The link appears in {self.intel.name.replace('_', ' ')} as {names}.",
                    _FINDING_ACTIONS[Category.MALICIOUS_REPUTATION_MATCH],
                    EvidenceSource.THREAT_INTELLIGENCE, url_text, start, end,
                    component="reputation", rule_id="intel:match",
                    scam_types=(ScamType.PHISHING_CREDENTIALS,),
                    evidence_source=EvidenceSource.THREAT_INTELLIGENCE,
                ))
        return _aggregate_intel(clean, self.intel.name), findings

    def _finalize(self, text: str, raw: list[RawFinding], ctx: TextContext) -> list[Finding]:
        ordered = sorted(raw, key=lambda r: (-_SEV_ORDER[r.severity],
                                             r.start if r.start is not None else 10**9,
                                             r.category.value))
        findings: list[Finding] = []
        for item in ordered:
            evidence: Evidence | None = None
            if item.quote:
                exists, start, end = locate_quote(text, item.quote, item.start, item.end)
                if not exists:
                    continue  # never present evidence that is not in the source
                if item.source in (EvidenceSource.URL_PARSER, EvidenceSource.THREAT_INTELLIGENCE):
                    source = item.source
                elif start is not None and ctx.source_at is not None:
                    source = ctx.source_at(start)
                else:
                    source = ctx.default_source
                evidence = Evidence(quote=clean_quote(item.quote), start=start, end=end,
                                    source=source, component=item.component)
            findings.append(Finding(
                id=f"finding_{len(findings) + 1:03d}", category=item.category,
                severity=item.severity, confidence=item.confidence, title=item.title,
                explanation=item.explanation, evidence=evidence,
                recommended_action=item.action, source=item.source))
        return findings

    @staticmethod
    def _inconclusive_reason(
        ctx: TextContext, analyzable: bool, findings: list[Finding], llm_attempted: bool,
        llm_used: bool,
    ) -> str | None:
        if ctx.inconclusive_reason:
            return ctx.inconclusive_reason
        if not analyzable and not findings:
            return "There is too little text to assess. Paste the full message if you can."
        if not ctx.complete and not findings:
            return "The text could not be read completely, so nothing reliable can be said."
        if llm_attempted and not llm_used and not findings:
            return ("Our contextual AI check was unavailable and the built-in rules found nothing, "
                    "so we can't say much either way.")
        return None

    @staticmethod
    def _primary_type(
        findings: list[RawFinding], verdict: Verdict, text: str = "",
    ) -> ScamType:
        if verdict in (Verdict.INCONCLUSIVE, Verdict.NO_STRONG_INDICATORS) or not findings:
            return ScamType.NONE_DETECTED
        votes: Counter[ScamType] = Counter()
        for scam_type, patterns in TOPICS.items():
            hits = sum(1 for p in patterns if p.search(text))
            if hits:
                votes[scam_type] += hits
        for finding in findings:
            for scam_type in finding.scam_types:
                votes[scam_type] += HINT_WEIGHT * SEVERITY_FACTOR[finding.severity]
        if not votes:
            return ScamType.OTHER
        return votes.most_common(1)[0][0]

    @staticmethod
    def _status(
        verdict: Verdict, ctx: TextContext, llm_attempted: bool, llm_used: bool,
        intel: IntelResult, rules: RuleResult,
    ) -> AnalysisStatus:
        if verdict == Verdict.INCONCLUSIVE:
            return AnalysisStatus.INCONCLUSIVE
        failed_provider = intel.status in (
            IntelStatus.UNAVAILABLE, IntelStatus.TIMEOUT, IntelStatus.ERROR)
        if failed_provider or (llm_attempted and not llm_used) or not ctx.complete:
            return AnalysisStatus.PARTIAL
        return AnalysisStatus.COMPLETED

    @staticmethod
    def _url_assessment(primary: ParsedUrl | None, rules: RuleResult) -> UrlAssessment | None:
        if primary is not None:
            return primary.to_assessment()
        if rules.urls:
            return rules.urls[0][0].to_assessment()
        return None


def _aggregate_intel(results: list[IntelResult], provider: str) -> IntelResult:
    if not results:
        return IntelResult(IntelStatus.NOT_REQUESTED, provider)
    pick = next((r for r in results if r.status == IntelStatus.MATCH), None)
    if pick is None:
        for status in (IntelStatus.ERROR, IntelStatus.TIMEOUT, IntelStatus.UNAVAILABLE):
            pick = next((r for r in results if r.status == status), None)
            if pick:
                break
    if pick is None:
        pick = results[0]
    return IntelResult(pick.status, provider, pick.threat_types, pick.checked_at, pick.disclosure)
