"""Loads and validates static content (scenarios, radar patterns, coach plans, resources)."""

import json
from functools import lru_cache
from pathlib import Path

from app.schemas.content import (
    PatternSummary,
    RadarResponse,
    ScenarioDefinition,
    ScenarioSummary,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache
def scenarios() -> dict[str, ScenarioDefinition]:
    items = [ScenarioDefinition.model_validate(_load(p))
             for p in sorted((DATA_DIR / "scenarios").glob("*.json"))]
    for item in items:
        _check_scenario(item)
    return {item.id: item for item in items}


def _check_scenario(item: ScenarioDefinition) -> None:
    """Fail fast at startup if a scenario's clue offsets don't match its evidence text."""
    evidence = {e.id: e.content for e in item.evidence_items}
    for clue in item.clues:
        content = evidence[clue.evidence_id]
        if content[clue.start:clue.end] != clue.excerpt:
            raise ValueError(f"scenario {item.id}: clue {clue.id} offsets do not match")


def scenario_summaries() -> list[ScenarioSummary]:
    return [ScenarioSummary(**s.model_dump(include=set(ScenarioSummary.model_fields)))
            for s in scenarios().values()]


@lru_cache
def radar() -> RadarResponse:
    raw = _load(DATA_DIR / "scam_patterns" / "patterns.json")
    return RadarResponse(
        label=raw["label"], patterns=[PatternSummary.model_validate(p) for p in raw["patterns"]])


@lru_cache
def coach_data() -> dict:
    return _load(DATA_DIR / "coach" / "situations.json")


@lru_cache
def resources() -> list[dict]:
    return _load(DATA_DIR / "regional_resources" / "resources.json")["resources"]
