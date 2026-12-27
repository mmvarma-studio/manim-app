"""Tests for upgraded Zero-AI script_parser, topic lock, and algebra identity scenes."""

from __future__ import annotations

import sys
from pathlib import Path

RENDERER_ROOT = Path(__file__).resolve().parents[1]
if str(RENDERER_ROOT) not in sys.path:
    sys.path.insert(0, str(RENDERER_ROOT))

from engine.analyzer.script_parser import count_detected_scenes, parse_script

USER_PROMPT = """
Create a professional, visually rich educational mathematics animation video explaining the algebraic identity **(a + b)² = a² + 2ab + b²**.

## 1. Opening – Introduce the Problem
Show two colorful blocks:
- Block A labeled a.
- Block B labeled b.
(a + b)² = (a + b) × (a + b)
Voice-over:
"What does a plus b whole square mean? It means multiplying a plus b by itself. But how can we expand it? Let's discover it visually!"

## 2. Build the Large Square
Create one large square using actual geometric shapes.
- Width = a + b
- Height = a + b

## 3. Divide the Square into Four Regions
Animate a vertical dividing line and a horizontal dividing line across the large square.
Voice-over:
"Look carefully! Our large square has become four smaller shapes."

## 4. Explain Each Area Visually
Zoom into each region individually.
- Blue square: a × a = a²
- Orange rectangle: b × a = ab
- Green rectangle: a × b = ab
- Purple square: b × b = b²

## 5. Combine the Areas
Display:
a² + ab + ab + b²
ab + ab = 2ab
(a + b)² = a² + 2ab + b²
Voice-over:
"Now let's add the areas of all four regions."

## 6. Real Numerical Example
Set:
a = 3
b = 2
(3 + 2)² = 9 + 12 + 4 = 25
5 × 5 = 25
Voice-over:
"Let's check our formula with real numbers."

## 7. Real-World Application – Garden Design
Transform the geometric square into a beautiful square garden.
Voice-over:
"This formula is not just mathematics on paper."

## 8. Final Concept Recap
Bring back the original four-region square.
(a + b)² = a² + 2ab + b²

## STRICT VISUAL GENERATION RULES
1. Use real animated geometric shapes.

## FINAL OUTPUT
Generate a complete, continuous, high-quality educational Manim MP4 video.
"""


def test_user_prompt_parses_into_exact_eight_algebra_scenes() -> None:
    script = parse_script(USER_PROMPT)
    assert script.is_multi_scene is True
    assert len(script.scenes) == 8
    assert count_detected_scenes(USER_PROMPT) == 8

    expected_kinds = [
        "alg_opening",
        "alg_build_square",
        "alg_divide_regions",
        "alg_explain_areas",
        "alg_combine_terms",
        "alg_numeric_example",
        "alg_garden_app",
        "alg_recap",
    ]
    assert [s.kind for s in script.scenes] == expected_kinds


def test_voiceover_captions_and_params_extracted() -> None:
    script = parse_script(USER_PROMPT)
    assert "multiplying a plus b by itself" in script.scenes[0].caption
    assert "four smaller shapes" in script.scenes[2].caption
    assert script.scenes[5].params.get("a") == "3"
    assert script.scenes[5].params.get("b") == "2"
    assert script.scenes[0].params.get("identity") == "a_plus_b_sq"


def test_meta_sections_are_stripped() -> None:
    script = parse_script(USER_PROMPT)
    titles = [s.title.lower() for s in script.scenes]
    assert all("strict visual" not in t for t in titles)
    assert all("final output" not in t for t in titles)


def test_matrix_prompt_regression() -> None:
    prompt = """
# VIDEO TITLE
MATRICES

# SCENE 1: Introduction to Matrices
A matrix is a rectangular array of numbers.

# SCENE 2: Matrix Addition
A = [[1, 2], [3, 4]]
B = [[5, 6], [7, 8]]
"""
    script = parse_script(prompt)
    assert script.is_multi_scene is True
    assert len(script.scenes) == 2
    assert script.scenes[0].kind == "matrix_intro"
    assert script.scenes[1].kind == "matrix_addition"
