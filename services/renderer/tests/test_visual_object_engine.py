"""Tests for Phases A–F: AutomaticVisualObjectEngine (all 12 tests), Composer, Layout & Builders."""

from __future__ import annotations

import pytest

from engine.object_registry.composer import AutomaticObjectComposer
from engine.object_registry.registry import ObjectRegistry
from engine.scene_planner.layout import Box2D, LayoutEngine
from engine.visual_mapping.engine import AutomaticVisualObjectEngine


@pytest.fixture()
def engine() -> AutomaticVisualObjectEngine:
    return AutomaticVisualObjectEngine(ObjectRegistry())


def test_01_addition_selects_counting_object(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Explain addition.")
    assert plan.supported is True
    assert plan.concept == "addition"
    assert any(o.id in {"apple", "ball"} for o in plan.selected_objects)


def test_02_addition_using_bananas_respects_explicit(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Explain addition using bananas.")
    assert plan.supported is True
    ids = [o.id for o in plan.selected_objects]
    assert "banana" in ids
    assert "apple" not in ids


def test_03_compare_boys_and_girls_bar_graph(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Compare boys and girls in a classroom using a bar graph.")
    ids = {o.id for o in plan.selected_objects}
    assert {"boy", "girl"}.issubset(ids)
    assert plan.concept == "bar_graph"
    assert plan.environment == "classroom"
    assert any(r.relation == "compared_with" for r in plan.relationships)


def test_04_bicycle_moves(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Explain how a bicycle moves.")
    ids = {o.id for o in plan.selected_objects}
    assert "bicycle" in ids
    assert plan.environment == "road"


def test_05_division_chocolates_children(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Explain division using twelve chocolates shared among three children.")
    objs = {o.id: o for o in plan.selected_objects}
    assert "chocolate" in objs and objs["chocolate"].quantity == 12
    assert "child" in objs and objs["child"].quantity == 3
    assert any(r.relation == "distributed_among" for r in plan.relationships)


def test_06_water_cycle(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Explain the water cycle.")
    ids = {o.id for o in plan.selected_objects}
    assert {"sun", "cloud"}.issubset(ids)
    assert plan.environment == "nature"


def test_07_line_graph_car_speed(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Explain a line graph using the speed of a car.")
    assert plan.concept == "line_graph"
    assert "car" in {o.id for o in plan.selected_objects}
    assert plan.environment == "road"


def test_08_computer_system(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Explain a computer system.")
    ids = {o.id for o in plan.selected_objects}
    assert {"keyboard", "cpu", "monitor"}.issubset(ids)
    assert plan.environment == "computer_lab"


def test_09_probability_dice(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Explain probability using dice.")
    assert plan.concept == "probability"
    assert "die" in {o.id for o in plan.selected_objects}


def test_10_bicycle_and_car(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Explain a concept using a bicycle and a car.")
    ids = {o.id for o in plan.selected_objects}
    assert {"bicycle", "car"}.issubset(ids)


def test_11_composer_handles_blueprint_and_honest_failure() -> None:
    reg = ObjectRegistry()
    composer = AutomaticObjectComposer(reg)
    res_ok = composer.compose("truck")
    assert res_ok.ok is True and res_ok.object_meta is not None
    assert reg.find_exact("truck") is not None
    res_bad = composer.compose("flurbwidget")
    assert res_bad.ok is False


def test_12_classroom_teacher_and_students(engine: AutomaticVisualObjectEngine) -> None:
    plan = engine.plan("Explain a classroom with a teacher and students.")
    ids = {o.id for o in plan.selected_objects}
    assert {"teacher", "student", "desk"}.issubset(ids)
    assert plan.environment == "classroom"


def test_layout_grid_no_overlaps() -> None:
    layout = LayoutEngine()
    pts = layout.place_grid(12, max_cols=4, cell_w=1.25, cell_h=1.15)
    boxes = [Box2D(x, y, 0.85, 0.85) for x, y in pts]
    assert len(boxes) == 12
    assert layout.validate_no_overlaps(boxes) is True


def test_procedural_builders_instantiate() -> None:
    reg = ObjectRegistry()
    for obj_id in ("boy", "girl", "child", "teacher", "pizza", "cake", "chocolate", "basket", "bicycle", "bus", "tree", "desk", "keyboard", "cpu", "monitor", "die", "atom", "battery", "bulb"):
        mob = reg.build(obj_id)
        assert mob is not None
