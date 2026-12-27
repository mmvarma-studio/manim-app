"""EnvironmentRegistry selecting bright illustrated backdrops and placement zones."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class EnvironmentSpec:
    id: str
    name: str
    background_color: str
    sky_color: str = "#F8FAFC"
    ground_color: str = "#CBD5E1"
    accent_color: str = "#2563EB"
    ground_y: float = -1.95
    has_ground: bool = False
    is_dark: bool = False
    supporting_objects: tuple[str, ...] = ()
    placement_zones: dict[str, tuple[float, float]] = field(default_factory=dict)


ENVIRONMENTS: dict[str, EnvironmentSpec] = {
    "clean_math": EnvironmentSpec(
        id="clean_math",
        name="Clean Math Grid",
        background_color="#F8FAFC",
        sky_color="#F8FAFC",
        ground_color="#E2E8F0",
        accent_color="#2563EB",
        ground_y=-2.05,
        placement_zones={"main": (0.0, 0.15), "equation": (0.0, -1.85)},
    ),
    "classroom": EnvironmentSpec(
        id="classroom",
        name="Classroom",
        background_color="#F8FAFC",
        sky_color="#FEFCE8",
        ground_color="#D6B58A",
        accent_color="#15803D",
        ground_y=-1.95,
        has_ground=True,
        supporting_objects=("desk",),
        placement_zones={"teacher": (-3.9, -0.45), "students": (1.8, -0.55), "board": (0.0, 0.85)},
    ),
    "road": EnvironmentSpec(
        id="road",
        name="Road",
        background_color="#E0F2FE",
        sky_color="#BAE6FD",
        ground_color="#475569",
        accent_color="#F59E0B",
        ground_y=-1.55,
        has_ground=True,
        placement_zones={"start": (-4.6, -0.7), "end": (4.6, -0.7)},
    ),
    "garden": EnvironmentSpec(
        id="garden",
        name="Garden",
        background_color="#F0FDF4",
        sky_color="#DCFCE7",
        ground_color="#4ADE80",
        accent_color="#16A34A",
        ground_y=-1.85,
        has_ground=True,
        supporting_objects=("tree", "flower"),
        placement_zones={"center": (0.0, -0.35)},
    ),
    "space": EnvironmentSpec(
        id="space",
        name="Outer Space",
        background_color="#0B1224",
        sky_color="#0B1224",
        ground_color="#1E293B",
        accent_color="#38BDF8",
        ground_y=-2.15,
        is_dark=True,
        placement_zones={"sun": (0.0, 0.0), "orbit": (0.0, 0.0)},
    ),
    "nature": EnvironmentSpec(
        id="nature",
        name="Natural Environment",
        background_color="#E0F2FE",
        sky_color="#E0F2FE",
        ground_color="#22C55E",
        accent_color="#0284C7",
        ground_y=-1.85,
        has_ground=True,
        supporting_objects=("sun", "cloud"),
        placement_zones={"sun": (-5.0, 1.85), "cloud": (2.0, 1.8), "water": (0.0, -2.35)},
    ),
    "computer_lab": EnvironmentSpec(
        id="computer_lab",
        name="Computer Workspace",
        background_color="#F1F5F9",
        sky_color="#E2E8F0",
        ground_color="#CBD5E1",
        accent_color="#4F46E5",
        ground_y=-1.85,
        has_ground=True,
        placement_zones={"input": (-4.1, -0.15), "cpu": (0.0, -0.15), "output": (4.1, -0.15)},
    ),
    "shop": EnvironmentSpec(
        id="shop",
        name="Shop",
        background_color="#FFFBEB",
        sky_color="#FEF3C7",
        ground_color="#D97706",
        accent_color="#EA580C",
        ground_y=-1.9,
        has_ground=True,
        supporting_objects=("basket",),
        placement_zones={"counter": (0.0, -0.55)},
    ),
    "lab": EnvironmentSpec(
        id="lab",
        name="Science Lab",
        background_color="#F0F9FF",
        sky_color="#E0F2FE",
        ground_color="#94A3B8",
        accent_color="#0284C7",
        ground_y=-1.75,
        has_ground=True,
        supporting_objects=("beaker",),
        placement_zones={"bench_left": (-3.3, -0.45), "bench_center": (0.0, -0.45), "bench_right": (3.3, -0.45)},
    ),
}

CONCEPT_ENVIRONMENT_MAP: dict[str, str] = {
    "classroom": "classroom",
    "bar_graph": "classroom",
    "speed": "road",
    "motion": "road",
    "travel": "road",
    "safety": "road",
    "line_graph": "road",
    "area": "garden",
    "perimeter": "garden",
    "nature_life": "garden",
    "solar_system": "space",
    "water_cycle": "nature",
    "weather": "nature",
    "photosynthesis": "nature",
    "computer_processing": "computer_lab",
    "communication": "computer_lab",
    "shopping": "shop",
    "finance": "shop",
    "temperature": "lab",
    "magnetism": "lab",
    "optics": "lab",
    "chemistry_lab": "lab",
    "mechanics": "lab",
    "electricity": "lab",
    "measurement": "clean_math",
    "time": "classroom",
    "balance": "clean_math",
}


def select_environment(concept: str, explicit_keywords: set[str]) -> EnvironmentSpec:
    if "space" in explicit_keywords or "solar" in explicit_keywords or "planet" in explicit_keywords or "rocket" in explicit_keywords or "moon" in explicit_keywords:
        return ENVIRONMENTS["space"]
    if "classroom" in explicit_keywords or "school" in explicit_keywords or ("teacher" in explicit_keywords and "student" in explicit_keywords):
        return ENVIRONMENTS["classroom"]
    if "lab" in explicit_keywords or "beaker" in explicit_keywords or "flask" in explicit_keywords or "thermometer" in explicit_keywords or "magnet" in explicit_keywords or "prism" in explicit_keywords or "experiment" in explicit_keywords:
        return ENVIRONMENTS["lab"]
    if "garden" in explicit_keywords or "flower" in explicit_keywords or "park" in explicit_keywords or "forest" in explicit_keywords:
        return ENVIRONMENTS["garden"]
    if "road" in explicit_keywords or "bicycle" in explicit_keywords or "car" in explicit_keywords or "bus" in explicit_keywords or "train" in explicit_keywords or "traffic" in explicit_keywords:
        return ENVIRONMENTS["road"]
    if "computer" in explicit_keywords or "laptop" in explicit_keywords or "cpu" in explicit_keywords or "phone" in explicit_keywords:
        return ENVIRONMENTS["computer_lab"]
    if "shop" in explicit_keywords or "store" in explicit_keywords or "market" in explicit_keywords or "coin" in explicit_keywords or "buy" in explicit_keywords:
        return ENVIRONMENTS["shop"]
    if "ocean" in explicit_keywords or "river" in explicit_keywords or "mountain" in explicit_keywords or "rain" in explicit_keywords or "weather" in explicit_keywords or "boat" in explicit_keywords:
        return ENVIRONMENTS["nature"]
    env_id = CONCEPT_ENVIRONMENT_MAP.get(concept, "clean_math")
    return ENVIRONMENTS[env_id]
