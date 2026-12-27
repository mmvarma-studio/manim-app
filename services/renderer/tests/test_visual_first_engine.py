"""Tests for the Visual-First Objects, Bright Environments & Minimal-Text Engine."""

from __future__ import annotations

import pytest

from engine.analyzer.script_parser import ParsedScene
from engine.generator.storyboard_fallback import (
    MICRO_CAPTION_MAX,
    select_visual_metaphor,
    summarize_micro_caption,
)
from engine.object_registry.registry import ObjectRegistry
from engine.visual_mapping.engine import AutomaticVisualObjectEngine
from engine.visual_mapping.environments import ENVIRONMENTS


def test_all_66_objects_instantiate_with_bounds() -> None:
    reg = ObjectRegistry()
    all_objs = reg.all_objects()
    assert len(all_objs) >= 65
    for meta in all_objs:
        mob = reg.build(meta.id, scale=0.92)
        assert mob is not None, f"Failed to build {meta.id}"
        assert mob.width > 0 or mob.height > 0, f"Empty bounds for {meta.id}"


def test_all_9_environments_configured() -> None:
    expected = {
        "clean_math",
        "classroom",
        "road",
        "garden",
        "space",
        "nature",
        "computer_lab",
        "shop",
        "lab",
    }
    assert expected.issubset(set(ENVIRONMENTS.keys()))
    for env_id, spec in ENVIRONMENTS.items():
        if env_id == "space":
            assert spec.is_dark is True
        else:
            assert spec.is_dark is False


@pytest.mark.parametrize(
    ("raw", "expected_len"),
    [
        ("In this scene, let's understand how a red car rolls smoothly down a highway while wheels rotate without slipping.", MICRO_CAPTION_MAX),
        ("Short line", MICRO_CAPTION_MAX),
        ("- Bullet item with extra text\nSecond line that should be dropped completely.", MICRO_CAPTION_MAX),
    ],
)
def test_micro_caption_enforces_single_line_budget(raw: str, expected_len: int) -> None:
    res = summarize_micro_caption(raw)
    assert "\n" not in res
    assert len(res) <= expected_len


@pytest.mark.parametrize(
    ("prompt", "expected_obj", "expected_env"),
    [
        ("Show time passing on a clock", "clock", "classroom"),
        ("A rocket launches from Earth into space", "rocket", "space"),
        ("Explain temperature with a thermometer and beaker", "thermometer", "lab"),
        ("Explain light splitting through a prism", "prism", "lab"),
        ("Explain machines with a gear and pendulum", "gear", "lab"),
        ("A magnet attracts metal", "magnet", "lab"),
        ("A train travels on a track", "train", "road"),
        ("Compare weight using a balance scale", "balance_scale", "clean_math"),
    ],
)
def test_new_real_world_objects_and_environments_map(
    prompt: str, expected_obj: str, expected_env: str
) -> None:
    engine = AutomaticVisualObjectEngine(ObjectRegistry())
    plan = engine.plan(prompt)
    assert plan.supported is True
    ids = {o.id for o in plan.selected_objects}
    assert expected_obj in ids, f"Expected {expected_obj} in {ids} for {prompt!r}"
    assert plan.environment == expected_env, f"Expected {expected_env}, got {plan.environment}"


def test_abstract_scenes_choose_visual_metaphor_never_bullets() -> None:
    s_summary = ParsedScene(
        scene_index=0,
        scene_id="scene_1",
        kind="generic_summary",
        title="Summary",
        raw_text="- Plan clearly\n- Build visually\n- Test results",
        bullets=["Plan clearly", "Build visually", "Test results"],
    )
    assert select_visual_metaphor(s_summary) == "cycle_ring"

    s_cmp = ParsedScene(
        scene_index=0,
        scene_id="scene_2",
        kind="generic_visual",
        title="Speed vs Velocity",
        raw_text="Compare speed versus velocity",
        bullets=["Scalar", "Vector"],
    )
    assert select_visual_metaphor(s_cmp) == "balance_compare"

    s_steps = ParsedScene(
        scene_index=0,
        scene_id="scene_3",
        kind="generic_visual",
        title="Workflow",
        raw_text="- Gather\n- Analyze\n- Publish",
        bullets=["Gather", "Analyze", "Publish"],
    )
    assert select_visual_metaphor(s_steps) == "icon_pipeline"
