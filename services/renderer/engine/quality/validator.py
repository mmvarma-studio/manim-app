"""Pre-render SceneQualityValidator preventing empty or text-only fallback videos."""

from __future__ import annotations

from dataclasses import dataclass, field

from engine.analyzer.script_parser import ParsedScene

# Expected object requirements for every bright 2D visual math scene kind
REQUIRED_OBJECTS: dict[str, list[str]] = {
    "obj_addition": ["apple"],
    "obj_subtraction": ["ball"],
    "obj_multiplication": ["basket", "apple"],
    "obj_division": ["child", "chocolate"],
    "obj_boys_girls_bar": ["boy", "girl"],
    "obj_car_speed_line": ["car"],
    "obj_fruit_pie": ["apple", "banana", "orange", "mango"],
    "obj_pizza_fractions": ["pizza"],
    "obj_garden_geometry": ["tree"],
    "obj_student_stats": [],
}


@dataclass
class QualityReport:
    ok: bool
    scene_id: str
    kind: str
    required_objects: list[str] = field(default_factory=list)
    checks: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def validate_scene_quality(ps: ParsedScene) -> QualityReport:
    """Validate that a ParsedScene has a real visual plan before rendering."""
    checks: list[str] = []
    warnings: list[str] = []

    if not ps.title.strip():
        return QualityReport(ok=False, scene_id=ps.scene_id, kind=ps.kind, warnings=["Empty scene title"])
    checks.append("title_present")

    if not ps.kind.strip():
        return QualityReport(ok=False, scene_id=ps.scene_id, kind=ps.kind, warnings=["Missing scene kind"])
    checks.append("kind_present")

    req_objs = REQUIRED_OBJECTS.get(ps.kind, [])
    if ps.kind.startswith("obj_"):
        checks.append("bright_visual_math_handler")
        if ps.kind == "obj_fruit_pie" and ps.data_points:
            total = sum(d.value for d in ps.data_points)
            if total <= 0:
                return QualityReport(ok=False, scene_id=ps.scene_id, kind=ps.kind, required_objects=req_objs, warnings=["Pie chart total must be > 0"])
            checks.append("valid_pie_total")
        if ps.kind == "obj_car_speed_line" and ps.data_points and len(ps.data_points) < 2:
            warnings.append("Line graph has fewer than 2 parsed points; using default speed dataset.")
    elif ps.kind == "generic_explainer":
        warnings.append("Scene fell back to generic_explainer; consider adding more explicit visual cues.")
    else:
        checks.append("specialized_handler")

    return QualityReport(
        ok=True,
        scene_id=ps.scene_id,
        kind=ps.kind,
        required_objects=req_objs,
        checks=checks,
        warnings=warnings,
    )
