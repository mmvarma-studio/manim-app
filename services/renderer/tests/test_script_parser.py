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
