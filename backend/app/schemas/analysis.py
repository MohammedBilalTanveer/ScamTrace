"""Request/response models for the analyze endpoints (docs/API_CONTRACT.md §4–§5)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import (
    ActionPriority,
    AnalysisStatus,
    Category,
    Certainty,
    Confidence,
    DetectedLanguage,
    DetectionConfidence,
    EvidenceSource,
    ExtractionMethod,
    InputLanguage,
    InputMode,
    IntelStatus,
    Language,
    ScamType,
    Severity,
    StageName,
    TranslationStatus,
    Verdict,
)

SCORE_DISCLAIMER = (
    "This is an indicator score from 0 to 100 based on the signals we found. "
    "It is not a probability that this is a scam, and a low score does not prove it is safe."
)


class Evidence(BaseModel):
    quote: str
    start: int | None = None  # code-point offsets into extraction.text, half-open [start, end)
    end: int | None = None
    source: EvidenceSource
    component: str | None = None  # e.g. "host" for URL-derived evidence


class Finding(BaseModel):
    id: str
    category: Category
    severity: Severity
    confidence: Confidence
    title: str
    explanation: str
    evidence: Evidence | None = None
    recommended_action: str
    source: EvidenceSource


class ScamStage(BaseModel):
    stage: StageName
    title: str
    description: str
    finding_ids: list[str]
    certainty: Certainty


class UrlAssessment(BaseModel):
    normalized_url: str
    display_url: str  # query/fragment redacted
    scheme: str
    host: str
    host_ascii: str
    registered_domain: str
    is_ip_literal: bool
    is_punycode: bool
    is_shortener: bool
    port: int | None = None
    indicators: list[str] = Field(default_factory=list)


class Extraction(BaseModel):
    method: ExtractionMethod
    complete: bool
    text: str
    truncated: bool = False
    notes: list[str] = Field(default_factory=list)


class Intelligence(BaseModel):
    provider: str = "none"
    status: IntelStatus = IntelStatus.NOT_REQUESTED
    checked_at: str | None = None
    disclosure: str | None = None


class RecommendedAction(BaseModel):
    priority: ActionPriority
    title: str
    description: str


class EngineInfo(BaseModel):
    mode: Literal["live", "degraded_demo"]
    llm_used: bool
    rules_version: str
    notes: list[str] = Field(default_factory=list)


class LanguageBlock(BaseModel):
    """Language provenance of a report (contract §8.4). Defaults keep v1 consumers unaffected."""

    detected: DetectedLanguage = DetectedLanguage.UNKNOWN
    detection_confidence: DetectionConfidence = DetectionConfidence.LOW
    input_language: InputLanguage = InputLanguage.AUTO
    effective_input_language: DetectedLanguage = DetectedLanguage.UNKNOWN
    response_language: Language = Language.EN
    rendered_language: Language = Language.EN
    translation_status: TranslationStatus = TranslationStatus.REVIEWED
    notes: list[str] = Field(default_factory=list)


class AnalysisResponse(BaseModel):
    analysis_id: str
    status: AnalysisStatus
    verdict: Verdict
    risk_score: int | None = Field(default=None, ge=0, le=100)
    risk_label: str
    confidence: Confidence
    primary_category: ScamType
    secondary_categories: list[Category] = Field(default_factory=list)
    summary: str
    findings: list[Finding] = Field(default_factory=list)
    scam_dna: list[ScamStage] = Field(default_factory=list)
    url_assessment: UrlAssessment | None = None
    extraction: Extraction
    intelligence: Intelligence
    recommended_actions: list[RecommendedAction] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    engine: EngineInfo
    score_disclaimer: str = SCORE_DISCLAIMER
    created_at: str
    language: LanguageBlock = Field(default_factory=LanguageBlock)


# ---- requests -------------------------------------------------------------------------------


class LanguageFields(BaseModel):
    """v1.1 request fields. Codes are exact and case-sensitive; unknown codes are a 422."""

    model_config = ConfigDict(str_strip_whitespace=False)
    input_language: InputLanguage = InputLanguage.AUTO
    response_language: Language | None = None

    @property
    def effective_response_language(self) -> Language:
        return self.response_language or Language.EN


class TextRequest(LanguageFields):
    # Upper bound is enforced again against settings.max_text_chars in the service layer.
    text: str = Field(min_length=1, max_length=200_000)
    input_source: Literal["text", "voice_transcript"] = "text"
    # Deprecated alias of `response_language`, used only when that field is absent.
    language: Language | None = None

    @property
    def effective_response_language(self) -> Language:
        return self.response_language or self.language or Language.EN


class UrlRequest(LanguageFields):
    url: str = Field(min_length=1, max_length=8192)
    context_text: str | None = Field(default=None, max_length=200_000)


class EmailRequest(LanguageFields):
    raw: str = Field(min_length=1, max_length=8_000_000)


# ---- meta -----------------------------------------------------------------------------------


class MetaLimits(BaseModel):
    max_text_chars: int
    max_upload_bytes: int
    max_url_chars: int
    image_types: list[str]
    max_audio_bytes: int = 5 * 1024 * 1024
    max_audio_seconds: int = 120
    audio_types: list[str] = Field(default_factory=list)


class MetaFeatures(BaseModel):
    llm: bool
    llm_provider: str = "none"  # "gemini" | "openai" | "none"
    url_intel: bool
    ocr: bool
    email_file: bool
    voice_transcription: bool = False
    transcription_provider: Literal["openai", "gemini", "none"] = "none"


class MetaPrivacy(BaseModel):
    stores_content: Literal[False] = False
    notice: str
    provider_disclosure: str | None = None  # non-null whenever mode == "live"
    transcription_disclosure: str | None = None  # non-null whenever transcription is enabled


CatalogStatus = Literal["reviewed", "unreviewed", "fallback"]


class LanguageDetail(BaseModel):
    code: Language
    native_label: str
    english_label: str
    script: str
    report: CatalogStatus
    coach: CatalogStatus
    relay: CatalogStatus
    detection: Literal["strong", "basic", "none"]
    beta: bool


class MetaResponse(BaseModel):
    version: str
    mode: Literal["live", "degraded_demo"]
    input_modes: list[InputMode]
    limits: MetaLimits
    features: MetaFeatures
    languages: list[Language]
    rules_version: str
    privacy: MetaPrivacy
    language_details: list[LanguageDetail] = Field(default_factory=list)
    input_language_detection: bool = True
    report_language_mode: Literal["catalog", "catalog_plus_ai"] = "catalog"
    provider_status: Literal["unconfigured", "ok", "cooling_down"] = "unconfigured"
    transcription_status: Literal["unconfigured", "ok", "cooling_down"] = "unconfigured"
