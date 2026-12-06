"""Renders a finished English AnalysisResponse in the requested response language.

The analysis itself (rules, AI check, evidence verification, score, confidence) always runs on
the original normalised text and produces English wording. This module then:

* detects the input language of `extraction.text` (never modified);
* maps category / severity / stage / action / limitation identifiers to the catalog of the
  rendered language (evidence quotes, offsets, URLs and identifiers are never touched);
* computes `translation_status` with the contract precedence
  ``fallback > partial > ai_assisted > unreviewed > reviewed``.

When the rendered language is English the English fields are returned byte-identical.
"""

from dataclasses import dataclass

from app.schemas.analysis import (
    AnalysisResponse,
    Finding,
    LanguageBlock,
    RecommendedAction,
    ScamStage,
)
from app.schemas.common import (
    Category,
    DetectedLanguage,
    EvidenceSource,
    InputLanguage,
    Language,
    ScamType,
    StageName,
    TranslationStatus,
    Verdict,
)
from app.services.localization.catalog_loader import fill, load_catalog, translate_english
from app.services.localization.language_detector import detect_language, is_in_language_script
from app.services.localization.language_registry import get_language, rendered_language

_PRECEDENCE = (
    TranslationStatus.REVIEWED, TranslationStatus.UNREVIEWED, TranslationStatus.AI_ASSISTED,
    TranslationStatus.PARTIAL, TranslationStatus.FALLBACK,
)


def combine_status(statuses: set[TranslationStatus]) -> TranslationStatus:
    """The highest-precedence status present (reviewed when the set is empty)."""
    best = TranslationStatus.REVIEWED
    for status in statuses:
        if _PRECEDENCE.index(status) > _PRECEDENCE.index(best):
            best = status
    return best


def base_status(requested: Language) -> TranslationStatus:
    """Status of the static catalog alone for a requested language."""
    info = get_language(requested)
    if not info.has_catalog:
        return TranslationStatus.FALLBACK
    return TranslationStatus(info.report)


@dataclass(frozen=True)
class LanguageRequest:
    input_language: InputLanguage = InputLanguage.AUTO
    response_language: Language = Language.EN

    @property
    def rendered(self) -> Language:
        return rendered_language(self.response_language)


class _Renderer:
    """Catalog lookups for one rendered language; records anything left in English."""

    def __init__(self, lang: Language) -> None:
        self.lang = lang
        catalog = load_catalog(lang.value)
        assert catalog is not None, f"no catalog for {lang}"
        self.c = catalog
        self.missing = False

    def message(self, english: str) -> str:
        translated = translate_english(english, self.lang.value)
        if translated is None:
            self.missing = True
            return english
        return translated

    def messages(self, items: list[str]) -> list[str]:
        return [self.message(item) for item in items]

    def finding(self, finding: Finding) -> Finding:
        entry = self.c["category"][finding.category.value]
        explanation = entry["explanation"]
        if finding.source == EvidenceSource.LLM_CONTEXTUAL:
            # Model prose is kept (it was requested in this language); only the fixed
            # fallback sentence is a catalog string.
            explanation = self.message(finding.explanation) if is_llm_fallback(
                finding.explanation) else finding.explanation
        return finding.model_copy(update={
            "title": entry["title"], "explanation": explanation,
            "recommended_action": entry["action"]})

    def action(self, action: RecommendedAction) -> RecommendedAction:
        en = load_catalog("en")
        assert en is not None
        for key, value in en["action"].items():
            if value["title"] == action.title and value["description"] == action.description:
                local = self.c["action"][key]
                return action.model_copy(update={
                    "title": local["title"], "description": local["description"]})
        self.missing = True
        return action

    def summary(
        self, verdict: Verdict, findings: list[Finding], primary: ScamType, reason: str | None,
    ) -> str:
        s = self.c["summary"]
        if verdict == Verdict.INCONCLUSIVE:
            text = self.message(reason) if reason else s["inconclusive_default"]
            return fill(s["inconclusive"], reason=text)
        if verdict == Verdict.NO_STRONG_INDICATORS:
            return s["no_strong_indicators"]
        titles = list(dict.fromkeys(f.title for f in findings))[:3]
        count = len(findings)
        phrase = self.c["scam_type"].get(primary.value, self.c["scam_type"]["other"])
        return fill(
            s["body"], lead=s[f"lead_{verdict.value}"], phrase=phrase, count=count,
            signal_word=s["signal_one"] if count == 1 else s["signal_many"],
            titles=s["title_separator"].join(titles))

    def stage(self, stage: ScamStage, by_id: dict[str, Finding]) -> ScamStage:
        group = [by_id[i] for i in stage.finding_ids if i in by_id]
        if stage.stage == StageName.POTENTIAL_IMPACT and group:
            impact = self.c["impact"].get(group[0].category.value)
            if impact is None:
                self.missing = True
                return stage
            return stage.model_copy(update={
                "title": impact["title"],
                "description": impact["description"] + self.c["impact_inferred"]})
        titles = list(dict.fromkeys(f.title for f in group))[:3]
        sep = self.c["summary"]["title_separator"]
        return stage.model_copy(update={
            "title": self.c["stage"][stage.stage.value],
            "description": sep.join(titles) + self.c["summary"]["stage_list_end"]})


def is_llm_fallback(explanation: str) -> bool:
    en = load_catalog("en")
    assert en is not None
    return explanation == en["messages"]["llm_fallback_explanation"]


def _llm_status(findings: list[Finding], rendered: Language) -> set[TranslationStatus]:
    out: set[TranslationStatus] = set()
    for finding in findings:
        if finding.source != EvidenceSource.LLM_CONTEXTUAL or is_llm_fallback(finding.explanation):
            continue
        if is_in_language_script(finding.explanation, rendered.value):
            out.add(TranslationStatus.AI_ASSISTED)
        else:
            out.add(TranslationStatus.PARTIAL)  # the model ignored the requested language
    return out


def _language_notes(
    rendered: Language, requested: Language, status: TranslationStatus,
    statuses: set[TranslationStatus], detected: DetectedLanguage, effective: DetectedLanguage,
    request: LanguageRequest, has_text: bool,
) -> list[str]:
    catalog = load_catalog(rendered.value)
    assert catalog is not None
    notes_c, names = catalog["language_notes"], catalog["language_name"]
    notes: list[str] = []
    if status == TranslationStatus.FALLBACK:
        notes.append(fill(notes_c["fallback"], language=names[requested.value]))
    if get_language(rendered).report == "unreviewed":
        notes.append(fill(notes_c["unreviewed"], language=names[rendered.value]))
    if TranslationStatus.PARTIAL in statuses:
        notes.append(fill(notes_c["partial"], language=names[rendered.value]))
    if TranslationStatus.AI_ASSISTED in statuses:
        notes.append(notes_c["ai_assisted"])
    if effective == DetectedLanguage.MIXED:
        notes.append(notes_c["detection_mixed"])
    elif effective == DetectedLanguage.UNKNOWN:
        if has_text:
            notes.append(notes_c["detection_unknown"])
    else:
        coverage = get_language(effective.value).detection
        if coverage != "strong":
            notes.append(fill(notes_c[f"detection_{coverage}"], language=names[effective.value]))
    if (request.input_language != InputLanguage.AUTO
            and detected not in (DetectedLanguage.UNKNOWN, DetectedLanguage.MIXED)
            and detected.value != request.input_language.value):
        notes.append(fill(notes_c["override_differs"],
                          language=names[request.input_language.value],
                          detected=names[detected.value]))
    return notes


def localize_response(
    response: AnalysisResponse, request: LanguageRequest, inconclusive_reason: str | None = None,
) -> AnalysisResponse:
    detection = detect_language(response.extraction.text)
    effective = (detection.language if request.input_language == InputLanguage.AUTO
                 else DetectedLanguage(request.input_language.value))
    requested = request.response_language
    rendered = request.rendered
    statuses: set[TranslationStatus] = {base_status(requested)}
    update: dict[str, object] = {}

    findings = response.findings
    if rendered != Language.EN:
        r = _Renderer(rendered)
        findings = [r.finding(f) for f in response.findings]
        by_id = {f.id: f for f in findings}
        update = {
            "findings": findings,
            "risk_label": r.c["label"][response.verdict.value],
            "summary": r.summary(response.verdict, findings, response.primary_category,
                                 inconclusive_reason),
            "scam_dna": [r.stage(s, by_id) for s in response.scam_dna],
            "recommended_actions": [r.action(a) for a in response.recommended_actions],
            "limitations": r.messages(response.limitations),
            "engine": response.engine.model_copy(
                update={"notes": r.messages(response.engine.notes)}),
            "extraction": response.extraction.model_copy(
                update={"notes": r.messages(response.extraction.notes)}),
            "score_disclaimer": r.c["score_disclaimer"],
        }
        if response.intelligence.disclosure:
            update["intelligence"] = response.intelligence.model_copy(
                update={"disclosure": r.message(response.intelligence.disclosure)})
        if r.missing:
            statuses.add(TranslationStatus.PARTIAL)
    statuses |= _llm_status(findings, rendered)
    status = combine_status(statuses)
    update["language"] = LanguageBlock(
        detected=detection.language, detection_confidence=detection.confidence,
        input_language=request.input_language, effective_input_language=effective,
        response_language=requested, rendered_language=rendered, translation_status=status,
        notes=_language_notes(rendered, requested, status, statuses, detection.language,
                              effective, request, bool(response.extraction.text.strip())),
    )
    return response.model_copy(update=update)


def category_title(category: Category, lang: Language) -> str:
    catalog = load_catalog(rendered_language(lang).value)
    assert catalog is not None
    return str(catalog["category"][category.value]["title"])
