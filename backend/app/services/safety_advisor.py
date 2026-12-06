"""Deterministic Safety Coach. Critical steps come from vetted data; no AI, no invented numbers."""

from app.schemas.analysis import RecommendedAction
from app.schemas.common import ActionPriority, Language
from app.schemas.content import CoachRequest, Resource, SafetyPlan
from app.services import content_repo


def build_plan(request: CoachRequest) -> SafetyPlan:
    data = content_repo.coach_data()
    entry = data["situations"][request.situation.value]
    steps = [RecommendedAction(priority=ActionPriority(p), title=t, description=d)
             for p, t, d in entry["steps"]]
    resources: list[Resource] = []
    if request.region == "IN":
        for item in content_repo.resources():
            if item["region"] == "IN" and request.situation.value in item["applies_to"]:
                resources.append(Resource(**{k: item[k] for k in Resource.model_fields}))
    return SafetyPlan(
        situation=request.situation,
        urgent_first=entry["urgent_first"],
        steps=steps,
        do_not=entry["do_not"],
        preserve_evidence=entry["preserve_evidence"],
        resources=resources,
        disclaimer=data["disclaimer"],
        language=Language.EN,  # plans are authored in English only; see API notes
    )
