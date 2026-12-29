"""Verify code generator, 9-check AST/Manim validator, and bounded deterministic repair."""

from __future__ import annotations

from engine.planner.universal_planner import plan_prompt_to_dsl_v2
from engine.renderer.manim_code_gen import generate_manim_code_for_dsl, generate_scene_code_bundle
from engine.validator.auto_repair import downgrade_latex_calls_in_source, validate_and_repair_bundle
from engine.validator.code_validator import validate_scene_python
from tests.test_discourse_and_completeness import EIGHT_PROMPTS


def test_generated_code_passes_all_nine_checks_for_eight_prompts() -> None:
    for key, prompt in EIGHT_PROMPTS:
        dsl = plan_prompt_to_dsl_v2(prompt)
        bundle = generate_scene_code_bundle(dsl)
        assert bundle, f"Empty bundle for {key}"
        repaired, report = validate_and_repair_bundle(bundle, dsl)
        assert report.ok is True, f"Validation failed for {key}: {report.errors}"
        assert len(repaired) == len(dsl.scenes)
        combined = generate_manim_code_for_dsl(dsl)
        assert "RoundedRectangle(width=1.1, height=0.8" not in combined, "Placeholder emitter still present!"


def test_validator_catches_syntax_and_undefined_refs() -> None:
    dsl = plan_prompt_to_dsl_v2("Explain gravity using Earth and an apple falling.")
    sc = dsl.scenes[0]
    bad_syntax = "def broken(:\n    pass\n"
    _, errs, _ = validate_scene_python(bad_syntax, sc, "Scene01")
    assert any("SyntaxError" in e for e in errs)

    bad_ref = (
        "from manim import Scene\n"
        "class Scene01(Scene):\n"
        "    def construct(self):\n"
        "        self.play(nonexistent_mob)\n"
    )
    _, errs2, _ = validate_scene_python(bad_ref, sc, "Scene01")
    assert any("undefined" in e.lower() for e in errs2)


def test_auto_repair_clamps_timing_and_downgrades_latex() -> None:
    dsl = plan_prompt_to_dsl_v2("Explain (a+b)^2 using a square.")
    bundle = generate_scene_code_bundle(dsl)
    bundle[0]["source"] = bundle[0]["source"].replace("run_time=1.0", "run_time=-2.0")
    repaired, report = validate_and_repair_bundle(bundle, dsl)
    assert report.ok is True
    assert report.repairAttempts >= 1
    assert "run_time=0.60" in repaired[0]["source"]

    patched, entry = downgrade_latex_calls_in_source(
        "eq = make_formula(r'a^2', 'a²', font_size=36, color=pal.ink)",
        "s1",
        1,
    )
    assert entry is not None
    assert "make_text_formula('a²'" in patched
