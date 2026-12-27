"""Unit tests for Pydantic SceneIR validation, security guardrails, and math fallback."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.factory import latex_to_unicode
from app.scene_ir import SceneIR, is_safe_math_expression

IR_DIR = Path(__file__).resolve().parents[1] / "storage" / "milestone_ir"


def test_math_sanitizer_allows_safe_expressions() -> None:
    assert is_safe_math_expression("2 + 3 = 5")
    assert is_safe_math_expression("a^2 + b^2 = c^2")
    assert is_safe_math_expression(r"\frac{1}{2} + \sqrt{9} = 3.5")


def test_math_sanitizer_rejects_dangerous_latex() -> None:
    assert not is_safe_math_expression(r"\input{/etc/passwd}")
    assert not is_safe_math_expression(r"\write18{calc}")
    assert not is_safe_math_expression(r"\usepackage{shellesc}")
    assert not is_safe_math_expression(r"\directlua{os.execute('id')}")


def test_latex_to_unicode_fallback() -> None:
    assert latex_to_unicode("a^2 + b^2 = c^2") == "a² + b² = c²"
    assert latex_to_unicode(r"\sqrt{9} = 3") == "√(9) = 3"
    assert latex_to_unicode(r"\frac{1}{2}") == "(1/2)"


def test_milestone_scene_irs_validate_in_pydantic() -> None:
    files = sorted(IR_DIR.glob("*.json"))
    assert len(files) == 5, f"Expected 5 milestone SceneIR JSON files, found {len(files)}"
    for file in files:
        data = json.loads(file.read_text(encoding="utf-8"))
        scene_ir = SceneIR.model_validate(data)
        assert scene_ir.version == "1.0"
        assert len(scene_ir.scenes) >= 1


def test_rejects_path_traversal_id() -> None:
    sample = json.loads((IR_DIR / "01_blue_circle.json").read_text(encoding="utf-8"))
    sample["scenes"][0]["objects"][0]["id"] = "../evil"
    with pytest.raises(ValidationError):
        SceneIR.model_validate(sample)


def test_rejects_invalid_hex_color() -> None:
    sample = json.loads((IR_DIR / "01_blue_circle.json").read_text(encoding="utf-8"))
    sample["scenes"][0]["objects"][0]["color"] = "blue;import os"
    with pytest.raises(ValidationError):
        SceneIR.model_validate(sample)


def test_rejects_dangling_action_reference() -> None:
    sample = json.loads((IR_DIR / "01_blue_circle.json").read_text(encoding="utf-8"))
    sample["scenes"][0]["actions"][0]["targetId"] = "missing_obj"
    with pytest.raises(ValidationError):
        SceneIR.model_validate(sample)
