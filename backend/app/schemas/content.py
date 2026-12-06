"""Scenario, coach, family-relay and radar models (docs/API_CONTRACT.md §5)."""

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.analysis import RecommendedAction
from app.schemas.common import Category, Language, ScamType, Situation, TranslationStatus

# ---- scenarios ------------------------------------------------------------------------------


class ScenarioClue(BaseModel):
    id: str
    evidence_id: str
    excerpt: str
    start: int
    end: int
    category: Category
    explanation: str


class ScenarioEvidenceItem(BaseModel):
    id: str
    type: str
    title: str
    content: str
    clue_ids: list[str]


class ScenarioChoice(BaseModel):
    id: str
    label: str
    classification: Literal["safe", "unsafe", "partial"]
    feedback: str
    next: str


class ScenarioStage(BaseModel):
    stage: str
    title: str
    description: str
    clue_ids: list[str]


class ScenarioDebrief(BaseModel):
    explanation: str
    safest_actions: list[str]
    takeaway: str


class ScenarioDefinition(BaseModel):
    id: str
    title: str
    category: ScamType
    difficulty: Literal["beginner", "intermediate", "advanced"]
    estimated_minutes: int
    briefing: str
    learning_objectives: list[str]
    fictional_disclaimer: str
    evidence_items: list[ScenarioEvidenceItem]
    clues: list[ScenarioClue]
    choices: list[ScenarioChoice]
    stages: list[ScenarioStage]
    final_debrief: ScenarioDebrief
    hints: list[str] = Field(default_factory=list)
    tags: list[str]
    language: str = "en"
    version: str


class ScenarioSummary(BaseModel):
    id: str
    title: str
    category: ScamType
    difficulty: str
    estimated_minutes: int
    tags: list[str]
    language: str
    version: str


class ScenarioListResponse(BaseModel):
    scenarios: list[ScenarioSummary]


class ScenarioEvaluateRequest(BaseModel):
    found_clue_ids: list[str] = Field(default_factory=list, max_length=100)
    choice_id: str = Field(min_length=1, max_length=100)


class ScenarioEvaluation(BaseModel):
    choice_id: str
    classification: Literal["safe", "unsafe", "partial"]
    feedback: str
    clues_found: int
    clues_total: int
    missed_clue_ids: list[str]
    debrief: ScenarioDebrief
    can_continue: bool = True


# ---- coach ----------------------------------------------------------------------------------


class CoachRequest(BaseModel):
    situation: Situation
    region: Literal["IN", "generic"] = "generic"
    response_language: Language | None = None
    language: Language | None = None  # deprecated alias of response_language
    scam_type: ScamType | None = None

    @property
    def effective_response_language(self) -> Language:
        return self.response_language or self.language or Language.EN


class Resource(BaseModel):
    name: str
    description: str
    url: str | None = None
    contact: str | None = None
    region: str
    source_url: str
    last_verified_at: str


class SafetyPlan(BaseModel):
    situation: Situation
    urgent_first: str
    steps: list[RecommendedAction]
    do_not: list[str]
    preserve_evidence: list[str]
    resources: list[Resource]
    disclaimer: str
    language: Language  # the language the plan is actually written in
    translation_status: TranslationStatus = TranslationStatus.REVIEWED


# ---- family relay ---------------------------------------------------------------------------


class FamilySummaryRequest(BaseModel):
    analysis_id: str | None = Field(default=None, max_length=100)
    summary: str = Field(min_length=1, max_length=2000)
    findings_categories: list[Category] = Field(default_factory=list, max_length=20)
    language: Language = Language.EN


class FamilySummaryResponse(BaseModel):
    text: str
    masked: Literal[True] = True
    language: Language
    translation_note: str | None = None
    translation_status: TranslationStatus = TranslationStatus.REVIEWED


# ---- radar ----------------------------------------------------------------------------------


class PatternSummary(BaseModel):
    id: str
    title: str
    category: ScamType
    label: str
    description: str
    tactics: list[Category]
    example: str
    protection: list[str]


class RadarResponse(BaseModel):
    label: str
    patterns: list[PatternSummary]
