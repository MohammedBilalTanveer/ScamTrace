"""Deterministic Safety Coach. Critical steps come from vetted data; no AI, no invented numbers.

Plan text is chosen by language from static catalogs (English: `data/coach/situations.json`;
Hindi/Kannada: the `coach` section of `data/i18n/<lang>.json`). Official resources are chosen by
`region` only, never by language, and are shown exactly as stored in the verified registry.
"""

from app.schemas.analysis import RecommendedAction
from app.schemas.common import ActionPriority, Language, TranslationStatus
from app.schemas.content import CoachRequest, Resource, SafetyPlan
from app.services import content_repo
from app.services.localization.catalog_loader import load_catalog
from app.services.localization.language_registry import get_language, rendered_language
from app.services.localization.response_localizer import combine_status


def _resources(request: CoachRequest) -> list[Resource]:
    resources: list[Resource] = []
    if request.region == "IN":
        for item in content_repo.resources():
            if item["region"] == "IN" and request.situation.value in item["applies_to"]:
                resources.append(Resource(**{k: item[k] for k in Resource.model_fields}))
    return resources


def build_plan(request: CoachRequest) -> SafetyPlan:
    requested = request.effective_response_language
    lang = rendered_language(requested)
    if lang == Language.EN:
        data = content_repo.coach_data()
    else:
        catalog = load_catalog(lang.value)
        assert catalog is not None
        data = catalog["coach"]
    entry = data["situations"][request.situation.value]
    steps = [RecommendedAction(priority=ActionPriority(p), title=t, description=d)
             for p, t, d in entry["steps"]]
    resources = _resources(request)

    info = get_language(requested)
    statuses = {TranslationStatus(info.coach) if info.coach != "fallback"
                else TranslationStatus.FALLBACK}
    if resources and lang != Language.EN:
        # Official names/descriptions stay in English (never machine-translated).
        statuses.add(TranslationStatus.PARTIAL)
    return SafetyPlan(
        situation=request.situation,
        urgent_first=entry["urgent_first"],
        steps=steps,
        do_not=entry["do_not"],
        preserve_evidence=entry["preserve_evidence"],
        resources=resources,
        disclaimer=data["disclaimer"],
        language=lang,
        translation_status=combine_status(statuses),
    )
