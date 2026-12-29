"""Tests for Phase C: physics, AST guard, plugins, HTML adapter, Manim codegen, telemetry & error classifier."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.physics import resolve_collision_1d, simulate_free_fall, simulate_kinematics_1d
from engine.planner.universal_planner import plan_prompt_to_dsl_v2
from engine.plugins import validate_plugin_manifest
from engine.renderer.html_adapter import build_scene_html_document
from engine.renderer.manim_code_gen import generate_manim_code_for_dsl
from engine.security import execute_approved_python_local, inspect_python_source
from engine.telemetry import check_runtime_dependencies, classify_error, collect_system_metrics
from engine.tts import synthesize_narration_wav


def test_physics_free_fall_and_collision_conservation() -> None:
    samples, fidelity = simulate_free_fall(y0=3.0, ground_y=0.0, duration_sec=1.0)
    assert fidelity == "simplified_physics"
    assert samples[-1].y < samples[0].y

    ks, kf = simulate_kinematics_1d(x0=-3.0, v0=1.0, accel=2.0, friction_coeff=0.0, duration_sec=1.0)
    assert kf == "exact_physics"
    assert ks[-1].x > ks[0].x

    col = resolve_collision_1d(10.0, 4.0, 2.0, 0.0, restitution=0.9)
    assert abs(col["pBefore"] - col["pAfter"]) < 1e-4


def test_python_ast_guard_blocks_ai_and_os_calls() -> None:
    bad_ai = "import openai\nprint('hi')"
    r1 = inspect_python_source(bad_ai)
    assert r1.safe is False
    assert any("openai" in v for v in r1.violations)

    bad_sub = "import subprocess\nsubprocess.run(['dir'])"
    r2 = inspect_python_source(bad_sub)
    assert r2.safe is False

    good = "from manim import Scene, Circle\nclass S(Scene):\n    def construct(self):\n        pass\n"
    r3 = inspect_python_source(good)
    assert r3.safe is True
    # Disabled when ALLOW_CUSTOM_PYTHON is not enabled (cloud default)
    exec_res = execute_approved_python_local(good, approved_sha256=r3.sha256)
    assert exec_res["ok"] is False


def test_plugin_manifest_policy_and_semver() -> None:
    ok = validate_plugin_manifest({
        "id": "demo-pack",
        "name": "Demo Science Pack",
        "version": "1.0.0",
        "type": "knowledge_pack",
        "policy": "strict_no_ai",
        "permissions": ["knowledge:read", "assets:register"],
    })
    assert ok.valid is True

    bad = validate_plugin_manifest({
        "id": "ai-pack",
        "name": "OpenAI Helper",
        "version": "1.0",
        "type": "knowledge_pack",
        "policy": "ai",
        "permissions": ["root"],
    })
    assert bad.valid is False
    assert len(bad.errors) >= 3


def test_html_adapter_and_manim_codegen() -> None:
    dsl = plan_prompt_to_dsl_v2("Explain 2 + 2 using two groups of apples.")
    code = generate_manim_code_for_dsl(dsl)
    assert "class Scene01_" in code
    assert "from manim import" in code
    html_doc = build_scene_html_document(dsl.scenes[0])
    assert "window.__seekTo" in html_doc


def test_telemetry_and_error_classifier() -> None:
    metrics = collect_system_metrics()
    assert metrics["ramTotalGb"] > 0
    assert metrics["diskTotalGb"] > 0
    deps = check_runtime_dependencies()
    assert deps["checks"]["manim"]["available"] is True
    assert deps["checks"]["ffmpeg"]["available"] is True
    assert classify_error("pdflatex missing").code == "LATEX_UNAVAILABLE"
    assert classify_error("Out of memory").retryable is True


def test_tts_offline_fallback(tmp_path: Path) -> None:
    out_wav = tmp_path / "test_tts.wav"
    res = synthesize_narration_wav("Two plus two equals four.", out_wav, language="en")
    assert res["ok"] is True
    assert out_wav.is_file() and out_wav.stat().st_size > 100
