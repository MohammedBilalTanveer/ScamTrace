"""Builds the ordered, evidence-supported attack sequence ("Scam DNA")."""

from app.rules.scoring import CATEGORY_WEIGHTS
from app.rules.taxonomy import IMPACT_BY_CATEGORY, STAGE_BY_CATEGORY
from app.schemas.analysis import Finding, ScamStage
from app.schemas.common import Category, Certainty, StageName

_STAGE_ORDER = [
    StageName.LURE, StageName.TRUST_BUILDING, StageName.PRESSURE,
    StageName.REQUESTED_ACTION, StageName.POTENTIAL_IMPACT,
]
_STAGE_TITLES = {
    StageName.LURE: "The lure",
    StageName.TRUST_BUILDING: "Building false trust",
    StageName.PRESSURE: "Pressure to act",
    StageName.REQUESTED_ACTION: "What they want you to do",
    StageName.POTENTIAL_IMPACT: "What could happen next",
}


def build_scam_dna(findings: list[Finding]) -> list[ScamStage]:
    """Only stages backed by at least one finding are emitted; impact is marked as inferred."""
    by_stage: dict[StageName, list[Finding]] = {}
    for finding in findings:
        stage = STAGE_BY_CATEGORY.get(finding.category)
        if stage is not None:
            by_stage.setdefault(stage, []).append(finding)

    stages: list[ScamStage] = []
    for stage in _STAGE_ORDER:
        if stage == StageName.POTENTIAL_IMPACT:
            impact = _impact_stage(findings)
            if impact is not None:
                stages.append(impact)
            continue
        group = by_stage.get(stage)
        if not group:
            continue
        titles = list(dict.fromkeys(f.title for f in group))[:3]
        stages.append(ScamStage(
            stage=stage, title=_STAGE_TITLES[stage], description="; ".join(titles) + ".",
            finding_ids=[f.id for f in group], certainty=Certainty.SUPPORTED,
        ))
    return stages


def _impact_stage(findings: list[Finding]) -> ScamStage | None:
    impactful = [f for f in findings if f.category in IMPACT_BY_CATEGORY]
    if not impactful:
        return None
    lead = max(impactful, key=lambda f: CATEGORY_WEIGHTS[f.category])
    title, description = IMPACT_BY_CATEGORY[lead.category]
    return ScamStage(
        stage=StageName.POTENTIAL_IMPACT, title=title,
        description=description + " This is inferred from the request above, not confirmed.",
        finding_ids=[f.id for f in impactful if f.category == Category(lead.category)],
        certainty=Certainty.INFERRED,
    )
