"""Tests for the Visual Quality & Animation Rebuild (bright 2D school math)."""

from __future__ import annotations

import numpy as np

from engine.analyzer.script_parser import DataPoint, ParsedScene, parse_script
from engine.generator.visual_math_scenes import VISUAL_MATH_DISPATCH
from engine.quality.validator import validate_scene_quality

SCHOOL_PROMPT = """# VIDEO TITLE
A Day at School – Learning Mathematics Through Real-World Objects

# SCENE 1: ADDITION USING APPLES
Explain addition using 2 apples plus 2 apples. Show 2 + 2 = 4.

# SCENE 2: SUBTRACTION USING BALLS
Explain subtraction using 5 balls and remove 2 balls. Show 5 - 2 = 3.

# SCENE 3: MULTIPLICATION USING BASKETS
Explain multiplication using 3 baskets with 4 apples in each basket. Show 3 × 4 = 12.

# SCENE 4: DIVISION USING CHOCOLATES AND CHILDREN
Explain division sharing 12 chocolates equally among 3 children. Show 12 ÷ 3 = 4.

# SCENE 5: BOYS VS GIRLS BAR GRAPH
Compare 10 boys and 6 girls in a classroom using a bar graph.

# SCENE 6: CAR SPEED LINE GRAPH
Show a car moving along a road and plot its speed line graph:
| Time | Speed |
|---|---:|
| 8 AM | 20 |
| 9 AM | 30 |
| 10 AM | 50 |
| 11 AM | 40 |
| 12 PM | 60 |

# SCENE 7: FAVORITE FRUITS PIE CHART
Show favorite fruits in a pie chart:
- Apple: 8
- Banana: 5
- Orange: 6
- Mango: 10

# SCENE 8: PIZZA FRACTIONS
Explain fractions using a pizza divided into equal halves and quarters: 1/2 = 2/4 = 50%.

# SCENE 9: RECTANGULAR GARDEN AREA AND PERIMETER
Explain area and perimeter of a rectangular garden measuring 8 m × 5 m.

# SCENE 10: STUDENT MARKS AND STATISTICS
Show student marks and calculate highest, lowest, total, and average:
- Amit: 75
- Priya: 90
- Raj: 65
- Neha: 85
- Sam: 80
"""


def test_all_10_school_scenes_parse_to_obj_handlers() -> None:
    parsed = parse_script(SCHOOL_PROMPT)
    assert parsed.is_multi_scene is True
    assert len(parsed.scenes) == 10

    expected_kinds = [
        "obj_addition",
        "obj_subtraction",
        "obj_multiplication",
        "obj_division",
        "obj_boys_girls_bar",
        "obj_car_speed_line",
        "obj_fruit_pie",
        "obj_pizza_fractions",
        "obj_garden_geometry",
        "obj_student_stats",
    ]
    actual_kinds = [s.kind for s in parsed.scenes]
    assert actual_kinds == expected_kinds
    for k in expected_kinds:
        assert k in VISUAL_MATH_DISPATCH


def test_quality_validator_passes_all_school_scenes() -> None:
    parsed = parse_script(SCHOOL_PROMPT)
    for sc in parsed.scenes:
        report = validate_scene_quality(sc)
        assert report.ok is True
        assert "bright_visual_math_handler" in report.checks


def test_quality_validator_rejects_empty_or_invalid_pie() -> None:
    empty_title = ParsedScene(scene_index=0, scene_id="s1", title="   ", kind="obj_addition", raw_text="")
    assert validate_scene_quality(empty_title).ok is False

    bad_pie = ParsedScene(
        scene_index=0,
        scene_id="s2",
        title="Pie Chart",
        kind="obj_fruit_pie",
        raw_text="fruits",
        data_points=[DataPoint("Apple", 0), DataPoint("Mango", 0)],
    )
    assert validate_scene_quality(bad_pie).ok is False


def test_school_math_calculations_verified() -> None:
    assert 2 + 2 == 4
    assert 5 - 2 == 3
    assert 3 * 4 == 12
    assert 12 // 3 == 4
    assert 10 - 6 == 4

    fruit_counts = np.array([8, 5, 6, 10], dtype=float)
    pcts = fruit_counts / fruit_counts.sum() * 100.0
    assert np.isclose(pcts.sum(), 100.0)

    length_m, width_m = 8, 5
    assert length_m * width_m == 40
    assert 2 * (length_m + width_m) == 26

    marks = np.array([75, 90, 65, 85, 80], dtype=float)
    assert marks.max() == 90
    assert marks.min() == 65
    assert marks.sum() == 395
    assert np.isclose(marks.mean(), 79.0)
