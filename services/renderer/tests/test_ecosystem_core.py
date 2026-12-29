"""Unit tests for the pure rule-based EN+TE NLP, object selector, planner & scientific validator."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.nlp import detect_language, extract_prompt_semantics
from engine.object_registry.selector import select_visual_objects
from engine.planner.universal_planner import plan_prompt_to_dsl_v2
from engine.validator.suite import check_algebra_identity, convert_unit, safe_eval_numeric, validate_dsl_v2

ACCEPTANCE_PROMPTS = [
    ("math_visual_addition", "apple", "Explain 2 + 2 using two groups of apples. Show two apples, introduce two more, combine them, count all four and explain the answer."),
    ("algebra_square_identity", "square", "Explain (a+b)² using a visual square-area demonstration. Show the component areas and derive a² + 2ab + b²."),
    ("physics_kinematics_collision", "car", "Show a car moving toward a ball. Explain position, velocity, acceleration and collision using appropriate visual movement."),
    ("physics_gravity_fall", "earth", "Explain gravity by showing an object falling toward Earth. Demonstrate the direction of gravitational force."),
    ("chemistry_water_molecule", "atom_o", "Explain how water molecules are formed, showing hydrogen and oxygen atoms and the bonds between them."),
    ("biology_photosynthesis", "plant", "Explain photosynthesis using a plant, sunlight, water entering the roots, carbon dioxide and oxygen release."),
    ("stats_bar_chart", "bar_chart", "Compare the number of boys and girls using a clear animated bar chart with labels and values."),
    ("weather_temperature_thermometer", "thermometer", "Explain temperature using a thermometer and show how the reading changes when an object heats up and cools down."),
    ("story_child_planting_tree", "child", "Create a short animated story about a child planting a tree, watering it and watching it grow."),
]


def test_language_detection_en_and_te() -> None:
    assert detect_language("Explain 2 + 2 using apples.") == "en"
    assert detect_language("రెండు ఆపిల్స్ మరియు రెండు ఆపిల్స్ కూడిక వివరించండి.") == "te"


def test_telugu_apple_addition_plan() -> None:
    dsl = plan_prompt_to_dsl_v2("2 + 2 ఆపిల్స్ ఉపయోగించి కూడిక వివరించండి")
    assert dsl.language == "te"
    assert dsl.conceptId == "math_visual_addition"
    assert dsl.policy == "strict_no_ai"
    assert any(o.assetId == "apple" for s in dsl.scenes for o in s.objects)
    assert dsl.validation.ok is True


def test_all_nine_acceptance_prompts_plan_and_validate() -> None:
    for expected_concept, expected_asset, prompt in ACCEPTANCE_PROMPTS:
        dsl = plan_prompt_to_dsl_v2(prompt)
        assert dsl.dslVersion == "2.0"
        assert dsl.policy == "strict_no_ai"
        assert dsl.conceptId == expected_concept, f"Prompt '{prompt[:40]}...' got {dsl.conceptId}"
        all_assets = {o.assetId for s in dsl.scenes for o in s.objects}
        assert expected_asset in all_assets, f"Expected '{expected_asset}' in {all_assets}"
        assert len(dsl.scenes) >= 5
        assert dsl.validation.ok is True, f"Validation failed: {dsl.validation.checks}"


def test_unsupported_concepts_flagged_honestly() -> None:
    dsl = plan_prompt_to_dsl_v2("Explain quantum entanglement with 3d photoreal fluid dynamics")
    assert len(dsl.validation.unsupportedParts) >= 2
    assert any("Unsupported" in w for w in dsl.validation.warnings)


def test_scientific_math_validators() -> None:
    assert safe_eval_numeric("(2 + 2) * 3") == 12.0
    ok_id, _ = check_algebra_identity("(a+b)^2", "a^2 + 2ab + b^2")
    assert ok_id is True
    ok_conv, val_f, _ = convert_unit(100.0, "°C", "°F")
    assert ok_conv is True and val_f is not None and abs(val_f - 212.0) < 0.01
    ok_bad, _, _ = convert_unit(10.0, "kg", "m/s")
    assert ok_bad is False


def test_contradiction_detected() -> None:
    dsl = plan_prompt_to_dsl_v2("Explain 2 + 2 using apples.")
    dsl.scenes[3].mathData["expectedTotal"] = 5
    dsl.scenes[3].mathData["objectCount"] = 4
    report = validate_dsl_v2(dsl)
    assert report.ok is False
    assert any("Contradiction" in c.message for c in report.checks)


def test_manual_object_override_preserved() -> None:
    ext = extract_prompt_semantics("Explain 2 + 2 using apples.")
    selected = select_visual_objects(ext, manual_overrides={"apple": "orange"})
    assert any(a.asset_id == "orange" and a.source == "manual" for a in selected)
