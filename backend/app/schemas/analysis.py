"""Request/response models for the analyze endpoints (docs/API_CONTRACT.md §4–§5)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import (
    ActionPriority,
    AnalysisStatus,
    Category,
    Certainty,
    Confidence,
    EvidenceSource,
    ExtractionMethod,
    InputMode,
    IntelStatus,
    Language,
    ScamType,
    Severity,
    StageName,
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


# ---- requests -------------------------------------------------------------------------------


class TextRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=False)
    # Upper bound is enforced again against settings.max_text_chars in the service layer.
    text: str = Field(min_length=1, max_length=200_000)
    language: Language | None = None


class UrlRequest(BaseModel):
    url: str = Field(min_length=1, max_length=8192)
    context_text: str | None = Field(default=None, max_length=200_000)


class EmailRequest(BaseModel):
    raw: str = Field(min_length=1, max_length=8_000_000)


# ---- meta -----------------------------------------------------------------------------------


class MetaLimits(BaseModel):
    max_text_chars: int
    max_upload_bytes: int
    max_url_chars: int
    image_types: list[str]


class MetaFeatures(BaseModel):
    llm: bool
    llm_provider: str = "none"  # "gemini" | "openai" | "none"
    url_intel: bool
    ocr: bool
    email_file: bool


class MetaPrivacy(BaseModel):
    stores_content: Literal[False] = False
    notice: str


class MetaResponse(BaseModel):
    version: str
    mode: Literal["live", "degraded_demo"]
    input_modes: list[InputMode]
    limits: MetaLimits
    features: MetaFeatures
    languages: list[Language]
    rules_version: str
    privacy: MetaPrivacy
