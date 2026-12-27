"""EnvironmentRegistry selecting appropriate backdrops and placement zones."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class EnvironmentSpec:
    id: str
    name: str
    background_color: str
    has_ground: bool = False
    supporting_objects: tuple[str, ...] = ()
    placement_zones: dict[str, tuple[float, float]] = field(default_factory=dict)


ENVIRONMENTS: dict[str, EnvironmentSpec] = {
    "clean_math": EnvironmentSpec(
        id="clean_math",
        name="Clean Math Grid",
        background_color="#0F172A",
        placement_zones={"main": (0.0, 0.2), "equation": (0.0, -1.7)},
    ),
    "classroom": EnvironmentSpec(
        id="classroom",
        name="Classroom",
        background_color="#0F172A",
        has_ground=True,
        supporting_objects=("desk",),
        placement_zones={"teacher": (-4.0, -0.3), "students": (1.5, -0.4), "board": (0.0, 1.4)},
    ),
    "road": EnvironmentSpec(
        id="road",
        name="Road",
        background_color="#0F172A",
        has_ground=True,
        placement_zones={"start": (-4.4, -0.2), "end": (4.4, -0.2)},
    ),
    "garden": EnvironmentSpec(
        id="garden",
        name="Garden",
        background_color="#0F172A",
        has_ground=True,
        supporting_objects=("tree",),
        placement_zones={"center": (0.0, -0.1)},
    ),
    "space": EnvironmentSpec(
        id="space",
        name="Outer Space",
        background_color="#050816",
        placement_zones={"sun": (0.0, 0.0), "orbit": (0.0, 0.0)},
    ),
    "nature": EnvironmentSpec(
        id="nature",
        name="Natural Environment",
        background_color="#0F172A",
        has_ground=True,
        supporting_objects=("sun", "cloud"),
        placement_zones={"sun": (-4.8, 2.0), "cloud": (2.2, 2.0), "water": (0.0, -2.5)},
    ),
    "computer_lab": EnvironmentSpec(
        id="computer_lab",
        name="Computer Workspace",
        background_color="#0F172A",
        has_ground=True,
        placement_zones={"input": (-4.2, 0.0), "cpu": (0.0, 0.0), "output": (4.2, 0.0)},
    ),
    "shop": EnvironmentSpec(
        id="shop",
        name="Shop",
        background_color="#0F172A",
        has_ground=True,
        supporting_objects=("basket",),
        placement_zones={"counter": (0.0, -0.6)},
    ),
}

CONCEPT_ENVIRONMENT_MAP: dict[str, str] = {
    "classroom": "classroom",
    "bar_graph": "classroom",
    "speed": "road",
    "motion": "road",
    "line_graph": "road",
    "area": "garden",
    "perimeter": "garden",
    "solar_system": "space",
    "water_cycle": "nature",
    "photosynthesis": "nature",
    "computer_processing": "computer_lab",
    "shopping": "shop",
}


def select_environment(concept: str, explicit_keywords: set[str]) -> EnvironmentSpec:
    if "classroom" in explicit_keywords or ("teacher" in explicit_keywords and "student" in explicit_keywords):
        return ENVIRONMENTS["classroom"]
    if "garden" in explicit_keywords:
        return ENVIRONMENTS["garden"]
    if "road" in explicit_keywords or "bicycle" in explicit_keywords or "car" in explicit_keywords:
        return ENVIRONMENTS["road"]
    if "space" in explicit_keywords or "solar" in explicit_keywords or "planet" in explicit_keywords:
        return ENVIRONMENTS["space"]
    if "computer" in explicit_keywords:
        return ENVIRONMENTS["computer_lab"]
    env_id = CONCEPT_ENVIRONMENT_MAP.get(concept, "clean_math")
    return ENVIRONMENTS[env_id]
