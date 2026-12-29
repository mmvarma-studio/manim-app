"""Tests for word-boundary analyzer fixes, script parser, and NumPy matrix math."""

from __future__ import annotations

import numpy as np

from engine.analyzer.pipeline import analyze_prompt
from engine.analyzer.script_parser import parse_script

FULL_16_SCENE_MATRICES = """# VIDEO TITLE
MATRICES – Complete Mathematics Explanation

# SCENE 1: INTRODUCTION TO MATRICES
Show 1, 2, 3, 4, 5, 6 organized into A = [[1, 2, 3], [4, 5, 6]].
Using Manim, show moving numbers and smooth transitions.

# SCENE 2: UNDERSTANDING ROWS AND COLUMNS
A = [[1, 2, 3], [4, 5, 6]]

# SCENE 3: ORDER OR DIMENSION OF A MATRIX
A = [[1, 2, 3], [4, 5, 6]]

# SCENE 4: ELEMENTS OF A MATRIX
A = [[10, 20, 30], [40, 50, 60]]

# SCENE 5: TYPES OF MATRICES
A = [1  2  3]
B = [[1], [2], [3]]
C = [[1, 2, 3], [4, 5, 6]]
D = [[1, 2], [3, 4]]
O = [[0, 0], [0, 0]]
I = [[1, 0], [0, 1]]

# SCENE 6: EQUALITY OF MATRICES
A = [[1, 2], [3, 4]]
B = [[1, 2], [3, 4]]
C = [[1, 2], [3, 5]]

# SCENE 7: MATRIX ADDITION
A = [[1, 2], [3, 4]]
B = [[5, 6], [7, 8]]

# SCENE 8: MATRIX SUBTRACTION
A = [[8, 6], [5, 9]]
B = [[3, 2], [1, 4]]

# SCENE 9: SCALAR MULTIPLICATION
A = [[1, 2], [3, 4]]

# SCENE 10: TRANSPOSE OF A MATRIX
A = [[1, 2, 3], [4, 5, 6]]

# SCENE 11: MATRIX MULTIPLICATION
A = [[1, 2], [3, 4]]
B = [[5, 6], [7, 8]]

# SCENE 12: DETERMINANT OF A 2 × 2 MATRIX
A = [[2, 3], [1, 4]]

# SCENE 13: INVERSE OF A 2 × 2 MATRIX
A = [[2, 1], [1, 1]]

# SCENE 14: REAL-WORLD APPLICATIONS
Student marks and 2D graphics object moving and rotating.

# SCENE 15: PRACTICE QUESTIONS
Q1: Find order of A = [[1, 2, 3], [4, 5, 6]]

# SCENE 16: FINAL SUMMARY
- Matrix
- Rows
- Columns
- Inverse
"""


def test_manim_moving_never_matches_human_walk() -> None:
    res = analyze_prompt("Create an educational Manim video showing matrices moving smoothly.")
    assert res.concept != "human_walk"


def test_real_human_walk_still_matches() -> None:
    assert analyze_prompt("A human walking.").concept == "human_walk"
    assert analyze_prompt("A man walking down the street.").concept == "human_walk"


def test_parses_all_16_matrix_scenes_in_order() -> None:
    script = parse_script(FULL_16_SCENE_MATRICES)
    assert script.is_multi_scene is True
    assert script.title == "MATRICES – Complete Mathematics Explanation"
    assert len(script.scenes) == 16
    assert script.scenes[0].kind == "matrix_intro"
    assert script.scenes[1].kind == "matrix_rows_cols"
    assert script.scenes[2].kind == "matrix_order"
    assert script.scenes[3].kind == "matrix_elements"
    assert script.scenes[4].kind == "matrix_types"
    assert script.scenes[5].kind == "matrix_equality"
    assert script.scenes[6].kind == "matrix_addition"
    assert script.scenes[7].kind == "matrix_subtraction"
    assert script.scenes[8].kind == "matrix_scalar_mult"
    assert script.scenes[9].kind == "matrix_transpose"
    assert script.scenes[10].kind == "matrix_mult"
    assert script.scenes[11].kind == "matrix_determinant"
    assert script.scenes[12].kind == "matrix_inverse"
    assert script.scenes[13].kind == "matrix_applications"
    assert script.scenes[14].kind == "matrix_practice"
    assert script.scenes[15].kind == "matrix_summary"


def test_matrix_math_verifications() -> None:
    a = np.array([[1, 2], [3, 4]])
    b = np.array([[5, 6], [7, 8]])
    assert (a + b).tolist() == [[6, 8], [10, 12]]
    assert (a @ b).tolist() == [[19, 22], [43, 50]]
    assert (np.array([[8, 6], [5, 9]]) - np.array([[3, 2], [1, 4]])).tolist() == [[5, 4], [4, 5]]
    assert (3 * a).tolist() == [[3, 6], [9, 12]]
    assert np.array([[1, 2, 3], [4, 5, 6]]).T.tolist() == [[1, 4], [2, 5], [3, 6]]
    assert round(float(np.linalg.det(np.array([[2, 3], [1, 4]])))) == 5
    inv_a = np.array([[2, 1], [1, 1]], dtype=float)
    assert np.round(np.linalg.inv(inv_a)).astype(int).tolist() == [[1, -1], [-1, 2]]


def test_parses_numbered_bold_step_physics_prompt() -> None:
    prompt = '''Create a visually attractive 2D/2.5D Manim educational physics animation explaining **"Why Does Ice Melt When We Heat It?"**

Show a transparent glass containing ice cubes placed on a table.

Animate the complete process step by step:

1. **Starting condition:** Show solid ice cubes at 0°C. Zoom inside the ice and show water molecules arranged in an organized structure.

2. **Heating process:** Show heat energy transferring from the surroundings into the ice.

3. **Particle visualization:** Gradually increase the vibration of the water molecules as energy is supplied.

4. **Melting process:** Show the ice structure breaking down and changing into liquid water.

5. **Thermometer:** Display an animated thermometer remaining at approximately 0°C until the ice has melted.

6. **Final result:** Show the completely melted ice becoming liquid water.

Narration:
"When we give heat energy to ice, its particles gain energy. At its melting point, the ice begins changing into liquid water."

Use realistic ice cubes, water droplets, animated molecules, heat arrows, a thermometer, and smooth camera zooms.

Generate a complete continuous educational MP4 video, not a slideshow or collection of static images.
'''
    script = parse_script(prompt)
    assert script.is_multi_scene is True
    assert script.title == "Why Does Ice Melt When We Heat It?"
    assert len(script.scenes) == 6
    assert script.scenes[0].title == "Starting condition"
    assert script.scenes[5].title == "Final result"
    assert "heat energy to ice" in script.scenes[5].caption.lower()
    assert "generate a complete" not in script.scenes[5].raw_text.lower()


def test_ice_melting_not_hijacked_by_water_formation() -> None:
    from engine.subjects.recognition import SubjectRecognitionEngine

    engine = SubjectRecognitionEngine()
    ice_plan = engine.recognize("Why does ice melt when we heat it? Show water molecules vibrating in solid and liquid.")
    assert ice_plan.scene_kind != "chem_water_formation"

    water_plan = engine.recognize("Explain how water molecules H2O are formed from hydrogen and oxygen.")
    assert water_plan.scene_kind == "chem_water_formation"


def test_plain_numbered_and_bullet_lists_split_into_scenes() -> None:
    numbered = (
        "1. Evaporation turns liquid water into invisible vapor using heat from the sun.\n"
        "2. Condensation cools rising vapor into tiny cloud droplets in the upper sky.\n"
        "3. Precipitation falls back down to Earth as rain or snow."
    )
    s_num = parse_script(numbered)
    assert s_num.is_multi_scene is True
    assert len(s_num.scenes) == 3

    bullets = (
        "- Photosynthesis absorbs sunlight inside green chlorophyll leaves.\n"
        "- Roots pull water upward while stomata take in carbon dioxide gas.\n"
        "- Plants produce glucose energy and release fresh oxygen."
    )
    s_bul = parse_script(bullets)
    assert s_bul.is_multi_scene is True
    assert len(s_bul.scenes) == 3
    assert s_bul.scenes[0].kind == "bio_photosynthesis"


def test_data_key_value_bullets_do_not_auto_split() -> None:
    chart_prompt = (
        "Create a bar graph of favorite fruits:\n"
        "- Apple: 8\n"
        "- Banana: 5\n"
        "- Orange: 6\n"
        "- Mango: 10"
    )
    script = parse_script(chart_prompt)
    assert script.is_multi_scene is False


def test_multi_paragraph_and_long_prose_split_proportionally() -> None:
    multi_para = (
        "Gravity pulls every object toward the center of Earth at about 9.8 m/s^2.\n\n"
        "An electric circuit requires a closed conductive loop from battery to bulb.\n\n"
        "Inside an atom, protons and neutrons sit in the nucleus while electrons orbit."
    )
    s_para = parse_script(multi_para)
    assert s_para.is_multi_scene is True
    assert len(s_para.scenes) == 3
    assert s_para.scenes[0].kind == "phys_gravity"
    assert s_para.scenes[1].kind == "phys_electric_circuit"
    assert s_para.scenes[2].kind == "chem_atomic_structure"

    long_prose = (
        "Gravity is a fundamental force that attracts any two objects with mass toward one another. "
        "On Earth, gravity gives objects their weight and keeps our atmosphere safely in place. "
        "When an apple detaches from a tree branch, gravity accelerates it steadily downward. "
        "Without air resistance, a feather and a bowling ball would hit the ground together. "
        "This same force also keeps the Moon orbiting around Earth every single month. "
        "Farther out in space, the Sun's massive gravity holds all eight planets in smooth orbits. "
        "Understanding gravity helps engineers launch rockets, satellites, and deep space probes accurately."
    )
    s_prose = parse_script(long_prose)
    assert s_prose.is_multi_scene is True
    assert len(s_prose.scenes) >= 3
    assert all(sc.estimated_duration_sec >= 4.0 for sc in s_prose.scenes)
    assert sum(sc.estimated_duration_sec for sc in s_prose.scenes) > 20.0


def test_max_40_scene_cap_and_pacing_helpers() -> None:
    from engine.analyzer.script_parser import (
        MAX_SCRIPT_SCENES,
        chunk_caption_beats,
        count_detected_scenes,
        estimate_scene_duration,
    )

    assert MAX_SCRIPT_SCENES == 40
    many = "\n\n".join(f"# SCENE {i}: Topic {i}\nExplain concept number {i} clearly." for i in range(1, 46))
    script = parse_script(many)
    assert len(script.scenes) == 40
    assert count_detected_scenes(many) == 40

    # Preserves every word across micro-caption chunks <= 60 chars.
    text = (
        "Gravity pulls objects toward Earth with steady downward acceleration. "
        "Satellites balance gravity with sideways speed so they continuously stay in orbit."
    )
    beats = chunk_caption_beats(text, max_chars=60)
    assert len(beats) >= 3
    assert all(len(b) <= 60 for b in beats)
    assert " ".join(beats).split() == text.split()

    assert estimate_scene_duration("hi") == 4.0
    assert estimate_scene_duration(" ".join(["word"] * 200)) == 25.0
    assert 4.0 < estimate_scene_duration(" ".join(["word"] * 25)) < 25.0


def test_pipeline_does_not_cap_beats_at_4() -> None:
    long_text = (
        "First sentence explains the premise. "
        "Second sentence gives context. "
        "Third sentence adds a detail. "
        "Fourth sentence shows an example. "
        "Fifth sentence explains a constraint. "
        "Sixth sentence wraps up the takeaway."
    )
    res = analyze_prompt(long_text)
    assert len(res.beats) == 6
