from fastapi import APIRouter, Depends

from app.api.deps import get_container
from app.core.container import Container
from app.core.errors import AppError, ErrorCode
from app.core.rate_limit import enforce_rate_limit
from app.rules.taxonomy import RULES_VERSION
from app.schemas.analysis import (
    LanguageDetail,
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
from app.services.localization import LANGUAGES, catalog_languages

router = APIRouter()

PRIVACY_NOTICE = (
    "Not stored by SCAMTRACE: your message, email or screenshot is analysed in memory and is not "
    "saved or logged by SCAMTRACE. Links are analysed as text and are never opened by our "
    "server. If a link reputation service is enabled, URL-related data (a short fingerprint of "
    "the link) is sent to it. Please do not submit passwords, PINs or one-time codes."
)
_PROVIDER_LABELS = {"gemini": "Google Gemini", "openai": "OpenAI"}


def provider_disclosure(provider: str) -> str:
    """Live-mode disclosure. Deliberately makes no claim about the provider's own retention."""
    name = _PROVIDER_LABELS.get(provider, "the configured AI provider")
    return (
        f"Live mode: the text you submit, or the text extracted from your email, is sent to "
        f"{name} for analysis. For screenshots, the image (re-encoded, metadata removed) is sent "
        f"to {name} to read its text, and that text is then analysed. SCAMTRACE does not store "
        f"it, but {name} processes it under its own terms and data policies. Links are analysed "
        "as text and are never opened by our server; optional link reputation lookups send "
        "URL-related data to the reputation service."
    )


def transcription_disclosure(provider: str) -> str:
    name = _PROVIDER_LABELS.get(provider, "the configured transcription provider")
    return (
        f"Voice transcription is enabled: after you confirm, your recording is sent to {name} "
        f"for transcription. SCAMTRACE does not store it; {name} processes it under its own "
        "terms and data policies. Review and edit the transcript before analysing it."
    )


@router.get("/meta", response_model=MetaResponse, tags=["meta"])
async def meta(container: Container = Depends(get_container)) -> MetaResponse:
    s = container.settings
    orch = container.orchestrator
    transcription = container.transcription
    input_modes = list(InputMode)
    if not transcription.enabled:
        input_modes.remove(InputMode.VOICE)
    return MetaResponse(
        version=s.app_version,
        mode=orch.mode,  # type: ignore[arg-type]
        input_modes=input_modes,
        limits=MetaLimits(
            max_text_chars=s.max_text_chars, max_upload_bytes=s.max_upload_bytes,
            max_url_chars=s.max_url_chars, image_types=["image/png", "image/jpeg", "image/webp"],
            max_audio_bytes=s.max_audio_bytes, max_audio_seconds=s.max_audio_seconds,
            audio_types=["audio/webm", "audio/ogg", "audio/mp4", "audio/wav", "audio/mpeg"]),
        features=MetaFeatures(
            llm=orch.llm is not None, llm_provider=orch.provider_name, url_intel=orch.intel.enabled,
            ocr=orch.llm is not None, email_file=True,
            voice_transcription=transcription.enabled,
            transcription_provider=transcription.provider_name),
        languages=catalog_languages(),  # response languages with a catalog (v1 meaning)
        rules_version=RULES_VERSION,
        privacy=MetaPrivacy(
            stores_content=False, notice=PRIVACY_NOTICE,
            provider_disclosure=provider_disclosure(orch.provider_name)
            if orch.mode == "live" else None,
            transcription_disclosure=transcription_disclosure(transcription.provider_name)
            if transcription.enabled else None),
        language_details=[LanguageDetail(
            code=i.code, native_label=i.native_label, english_label=i.english_label,
            script=i.script, report=i.report, coach=i.coach, relay=i.relay,
            detection=i.detection, beta=i.beta) for i in LANGUAGES],
        input_language_detection=True,
        report_language_mode="catalog_plus_ai" if orch.llm is not None else "catalog",
        provider_status=orch.provider_status,  # type: ignore[arg-type]
        transcription_status=transcription.status,  # type: ignore[arg-type]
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
