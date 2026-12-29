"""Tests for full multi-sentence discourse parsing, domain disambiguation & completeness."""

from __future__ import annotations

from engine.math_engine import analyze_formula
from engine.planner.universal_planner import plan_prompt_to_dsl_v2

EIGHT_PROMPTS = [
    ("addition", "Show two apples and add three more apples. Count all apples and explain why the answer is five."),
    ("algebra", "Explain the formula (a+b)^2 using a geometric square. Show how the square is divided into four parts and derive a²+2ab+b²."),
    ("gravity", "Explain gravity using Earth and an apple falling towards the ground. Show gravitational attraction and explain the force."),
    ("motion", "Show a car moving around a stationary ball on a curved path. Display velocity and acceleration vectors."),
    ("water_mol", "Explain how a water molecule forms using two hydrogen atoms and one oxygen atom. Show the atoms, bonds and molecular structure."),
    ("temperature", "Explain temperature using hot and cold water. Show particle movement and explain why particles move differently at different temperatures."),
    ("bar_chart", "Compare the number of boys and girls in three classrooms using an animated bar chart. Show the values and explain the comparison."),
    ("seed_plant", "Explain how a seed grows into a plant, showing germination, roots, stem, leaves and the development of the plant."),
]


def test_all_eight_prompts_route_accurately() -> None:
    plans = {key: plan_prompt_to_dsl_v2(prompt) for key, prompt in EIGHT_PROMPTS}

    # Test 1: 2 + 3 = 5 apples (NOT hardcoded 2 + 2 = 4!)
    p1 = plans["addition"]
    assert p1.conceptId == "math_visual_addition"
    assert p1.scenes[-1].mathData["lhs"] == 2
    assert p1.scenes[-1].mathData["rhs"] == 3
    assert p1.scenes[-1].mathData["result"] == 5
    assert p1.completeness.passed is True

    # Test 2: (a+b)^2 geometric proof (NOT division!)
    p2 = plans["algebra"]
    assert p2.conceptId == "algebra_square_identity"
    assert len(p2.scenes) >= 4
    assert any("partition" in s.templateKind for s in p2.scenes)
    assert p2.completeness.passed is True

    # Test 3: Gravity Earth + falling apple + force arrows
    p3 = plans["gravity"]
    assert p3.conceptId == "physics_gravity_fall"
    assert any("force" in s.templateKind for s in p3.scenes)
    assert any("fall" in s.templateKind for s in p3.scenes)

    # Test 4: Car moving around stationary ball on curved path + velocity + acceleration
    p4 = plans["motion"]
    assert p4.conceptId == "physics_curved_motion"
    assert len(p4.scenes) >= 6
    assert any("velocity" in s.templateKind for s in p4.scenes)
    assert any("accel" in s.templateKind for s in p4.scenes)

    # Test 5: Water molecule H2O (2 H + 1 O + covalent bonds + 104.5° bent shape)
    p5 = plans["water_mol"]
    assert p5.conceptId == "chemistry_water_molecule"
    assert any("bond" in s.templateKind for s in p5.scenes)
    assert any("structure" in s.templateKind for s in p5.scenes)

    # Test 6: Temperature hot vs cold water particle movement (NOT photosynthesis!)
    p6 = plans["temperature"]
    assert p6.conceptId == "physics_thermal_particles"
    assert any("particles" in s.templateKind for s in p6.scenes)

    # Test 7: Grouped bar chart boys & girls across 3 classrooms with illustrative disclosure
    p7 = plans["bar_chart"]
    assert p7.conceptId == "stats_grouped_bar_chart"
    cd = p7.scenes[0].chartData
    assert cd is not None and len(cd["categories"]) == 3
    assert cd["seriesLabels"] == ["Boys", "Girls"]
    assert p7.completeness.illustrativeItems

    # Test 8: Seed -> germination -> roots -> stem -> leaves -> plant (NOT photosynthesis / child!)
    p8 = plans["seed_plant"]
    assert p8.conceptId == "biology_seed_germination"
    stages = [s.mathData.get("stage") for s in p8.scenes]
    assert stages == ["seed", "germination", "roots", "stem", "leaves", "plant"]
    assert p8.completeness.sequencePreserved is True


def test_sympy_formula_analysis() -> None:
    res = analyze_formula("Explain (a+b)^2 geometrically")
    assert len(res) >= 1
    assert res[0].kind == "binomial_square"
    assert res[0].sympy_verified is True
    assert "2ab" in (res[0].expanded_unicode or "")
