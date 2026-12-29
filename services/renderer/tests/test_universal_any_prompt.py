"""Verification tests for arbitrary-prompt universal storyboard, short topics, prose splitting & health fingerprint."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.fingerprint import CODE_FINGERPRINT, compute_code_fingerprint
from app.main import app
from engine.analyzer.script_parser import parse_script
from engine.generator.multi_subject_scenes import _select_universal_objects
from engine.subjects.recognition import SubjectRecognitionEngine
from engine.subjects.validator import ScientificCorrectnessValidator


@pytest.mark.parametrize("prompt", ["pi", "pH", "AI", "DNA", "O2", "π"])
def test_short_real_topics_are_supported(prompt: str) -> None:
    engine = SubjectRecognitionEngine()
    validator = ScientificCorrectnessValidator()
    plan = engine.recognize(prompt)
    assert plan.supported is True, f"Short valid topic rejected: {prompt}"
    res = validator.validate(plan)
    assert res.ok is True, f"Validation failed for '{prompt}': {res.errors}"


@pytest.mark.parametrize("bad", ["", "   ", "!!!", "asdfgh", "qwerty", "zxcvbn", "aaaa", "ababab", "bcdfgh"])
def test_empty_and_keyboard_mash_are_rejected(bad: str) -> None:
    engine = SubjectRecognitionEngine()
    plan = engine.recognize(bad)
    assert plan.supported is False, f"Gibberish accepted: {bad!r}"
    assert plan.unsupported_reason


def test_biology_cell_never_maps_to_battery() -> None:
    plan = SubjectRecognitionEngine().recognize("Explain DNA replication inside a cell.")
    assert plan.supported is True
    assert plan.subject == "biology"
    _, obj_ids = _select_universal_objects(plan)
    assert "battery" not in obj_ids


def test_universal_object_selection_matches_svgs_for_arbitrary_prompts() -> None:
    plan = SubjectRecognitionEngine().recognize(
        "How a thermometer measures temperature inside a beaker using T = C + 273."
    )
    assert plan.supported is True
    env_id, obj_ids = _select_universal_objects(plan)
    assert "thermometer" in obj_ids
    assert "beaker" in obj_ids
    assert env_id != "clean_math"
    assert any("273" in eq for eq in plan.equations)


def test_prose_splitting_respects_3_sentence_and_25_word_thresholds() -> None:
    short_one = parse_script("Explain Newton's second law F = m × a using mass and acceleration.")
    assert short_one.is_multi_scene is False

    short_two = parse_script("Energy cannot be created or destroyed. It only transforms from one form into another.")
    assert short_two.is_multi_scene is False

    three_sent = parse_script(
        "Solar panels capture sunlight using silicon cells. "
        "Electrons move through wires to produce direct current. "
        "An inverter converts that power for home appliances."
    )
    assert three_sent.is_multi_scene is True
    assert 2 <= len(three_sent.scenes) <= 4

    long_two_sent = parse_script(
        "When warm air rises above a sunlit ocean surface, water molecules evaporate rapidly and drift upward into cooler atmospheric layers. "
        "As the rising vapor cools down high in the sky, tiny droplets condense together around dust particles to form visible clouds."
    )
    assert long_two_sent.is_multi_scene is True
    assert 2 <= len(long_two_sent.scenes) <= 4


def test_health_exposes_deterministic_code_fingerprint(tmp_path: Path) -> None:
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["codeFingerprint"] == CODE_FINGERPRINT
    assert len(CODE_FINGERPRINT) == 16

    app_dir = tmp_path / "app"
    eng_dir = tmp_path / "engine"
    app_dir.mkdir()
    eng_dir.mkdir()
    (app_dir / "main.py").write_text("x = 1\n", encoding="utf-8")
    (eng_dir / "logic.py").write_text("y = 2\n", encoding="utf-8")
    fp1 = compute_code_fingerprint(tmp_path)
    fp2 = compute_code_fingerprint(tmp_path)
    assert fp1 == fp2
    (eng_dir / "logic.py").write_text("y = 3\n", encoding="utf-8")
    fp3 = compute_code_fingerprint(tmp_path)
    assert fp3 != fp1
