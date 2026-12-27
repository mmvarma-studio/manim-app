"""17 supported spatial/semantic relationships and action compatibility mappings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

RelationshipType = Literal[
    "contains",
    "belongs_to",
    "beside",
    "above",
    "below",
    "inside",
    "outside",
    "attached_to",
    "moves_toward",
    "moves_away_from",
    "follows",
    "connected_to",
    "grouped_with",
    "compared_with",
    "distributed_among",
    "orbits",
    "falls_toward",
]

VALID_RELATIONSHIPS: set[str] = {
    "contains",
    "belongs_to",
    "beside",
    "above",
    "below",
    "inside",
    "outside",
    "attached_to",
    "moves_toward",
    "moves_away_from",
    "follows",
    "connected_to",
    "grouped_with",
    "compared_with",
    "distributed_among",
    "orbits",
    "falls_toward",
}


@dataclass(frozen=True)
class PlannedRelationship:
    source: str
    relation: RelationshipType
    target: str
    description: str


# Maps (concept) -> recommended actions for compatible objects
CONCEPT_ACTION_RULES: dict[str, list[str]] = {
    "addition": ["appear", "combine", "count", "highlight"],
    "subtraction": ["appear", "separate", "count", "highlight"],
    "multiplication": ["appear", "group", "count", "highlight"],
    "division": ["appear", "distribute", "count", "highlight"],
    "fractions": ["appear", "divide", "highlight"],
    "area": ["draw", "highlight"],
    "perimeter": ["draw", "highlight"],
    "speed": ["appear", "drive", "rotate_wheels", "follow_path"],
    "motion": ["appear", "drive", "move"],
    "gravity": ["appear", "fall", "bounce"],
    "bar_graph": ["appear", "group", "count", "highlight"],
    "line_graph": ["appear", "drive", "move", "highlight"],
    "pie_chart": ["appear", "count", "divide", "highlight"],
    "pictograph": ["appear", "group", "count"],
    "solar_system": ["appear", "orbit", "rotate"],
    "water_cycle": ["appear", "move", "rain", "highlight"],
    "computer_processing": ["appear", "send_data", "process", "receive_data"],
    "probability": ["appear", "rotate", "count", "highlight"],
    "classroom": ["appear", "highlight"],
    "comparison": ["appear", "group", "count", "highlight"],
}


def select_compatible_actions(available_actions: list[str], concept: str) -> list[str]:
    """Intersect concept's ideal actions with what the object actually supports."""
    preferred = CONCEPT_ACTION_RULES.get(concept, ["appear", "highlight"])
    compat = [a for a in preferred if a in available_actions or a in {"appear", "highlight"}]
    return compat or ["appear", "highlight"]
