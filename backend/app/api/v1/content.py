from fastapi import APIRouter, Depends

from app.api.deps import get_container
from app.core.container import Container
from app.core.errors import AppError, ErrorCode
from app.core.rate_limit import enforce_rate_limit
from app.rules.taxonomy import RULES_VERSION
from app.schemas.analysis import (
    MetaFeatures,
    MetaLimits,
    MetaPrivacy,
    MetaResponse,
)
from app.schemas.common import InputMode
from app.schemas.content import (
    CoachRequest,
    FamilySummaryRequest,
    FamilySummaryResponse,
    RadarResponse,
    SafetyPlan,
    ScenarioDebrief,
    ScenarioDefinition,
    ScenarioEvaluateRequest,
    ScenarioEvaluation,
    ScenarioListResponse,
)
from app.services import content_repo, safety_advisor, share_summary
from app.services.share_summary import SUPPORTED

router = APIRouter()

PRIVACY_NOTICE = (
    "Your message, email or screenshot is analysed in memory and is not stored. Nothing is saved "
    "or logged. If a link reputation service is enabled, only a short fingerprint of the link is "
    "sent to it."
)


@router.get("/meta", response_model=MetaResponse, tags=["meta"])
async def meta(container: Container = Depends(get_container)) -> MetaResponse:
    s = container.settings
    orch = container.orchestrator
    return MetaResponse(
        version=s.app_version,
        mode=orch.mode,  # type: ignore[arg-type]
        input_modes=list(InputMode),
        limits=MetaLimits(
            max_text_chars=s.max_text_chars, max_upload_bytes=s.max_upload_bytes,
            max_url_chars=s.max_url_chars, image_types=["image/png", "image/jpeg", "image/webp"]),
        features=MetaFeatures(
            llm=orch.llm is not None, llm_provider=orch.provider_name, url_intel=orch.intel.enabled,
            ocr=orch.llm is not None, email_file=True),
        languages=list(SUPPORTED),  # only languages whose Family Relay text has been authored
        rules_version=RULES_VERSION,
        privacy=MetaPrivacy(stores_content=False, notice=PRIVACY_NOTICE),
    )


@router.get("/scenarios", response_model=ScenarioListResponse, tags=["scenarios"])
async def list_scenarios() -> ScenarioListResponse:
    return ScenarioListResponse(scenarios=content_repo.scenario_summaries())


def _get_scenario(scenario_id: str) -> ScenarioDefinition:
    scenario = content_repo.scenarios().get(scenario_id)
    if scenario is None:
        raise AppError(ErrorCode.NOT_FOUND, "That case was not found.", 404)
    return scenario


@router.get("/scenarios/{scenario_id}", response_model=ScenarioDefinition, tags=["scenarios"])
async def get_scenario(scenario_id: str) -> ScenarioDefinition:
    return _get_scenario(scenario_id)


@router.post("/scenarios/{scenario_id}/evaluate", response_model=ScenarioEvaluation,
             tags=["scenarios"])
async def evaluate_scenario(scenario_id: str, body: ScenarioEvaluateRequest) -> ScenarioEvaluation:
    scenario = _get_scenario(scenario_id)
    choice = next((c for c in scenario.choices if c.id == body.choice_id), None)
    if choice is None:
        raise AppError(ErrorCode.INVALID_INPUT, "That choice is not part of this case.", 422)
    all_ids = [c.id for c in scenario.clues]
    found = [cid for cid in dict.fromkeys(body.found_clue_ids) if cid in all_ids]
    return ScenarioEvaluation(
        choice_id=choice.id, classification=choice.classification, feedback=choice.feedback,
        clues_found=len(found), clues_total=len(all_ids),
        missed_clue_ids=[cid for cid in all_ids if cid not in found],
        debrief=ScenarioDebrief.model_validate(scenario.final_debrief.model_dump()),
        can_continue=True,  # unsafe choices never block progress: the learner can recover
    )


@router.post("/coach/plan", response_model=SafetyPlan, tags=["coach"],
             dependencies=[Depends(enforce_rate_limit)])
async def coach_plan(body: CoachRequest) -> SafetyPlan:
    return safety_advisor.build_plan(body)


@router.post("/family/summary", response_model=FamilySummaryResponse, tags=["family"],
             dependencies=[Depends(enforce_rate_limit)])
async def family_summary(body: FamilySummaryRequest) -> FamilySummaryResponse:
    return share_summary.build_family_summary(body)


@router.get("/radar/patterns", response_model=RadarResponse, tags=["radar"])
async def radar_patterns() -> RadarResponse:
    return content_repo.radar()
