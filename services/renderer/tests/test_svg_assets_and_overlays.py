"""Tests for bundled Fluent Flat SVG assets, SVGMobject loading & hybrid overlays."""

from __future__ import annotations

from pathlib import Path

import pytest

from engine.object_registry.registry import ObjectRegistry
from engine.object_registry.svg_loader import (
    ASSETS_ROOT,
    PROCEDURAL_ARTICULATED_PREFERRED,
    get_svg_path,
    load_contextual_icon,
)


def test_attribution_and_manifest_exist() -> None:
    assert (ASSETS_ROOT / "ATTRIBUTION.md").is_file()
    assert (ASSETS_ROOT / "manifest.json").is_file()


def test_all_registered_objects_have_svg_files() -> None:
    reg = ObjectRegistry()
    objs = reg.all_objects()
    assert len(objs) == 66
    missing = [f"{m.category}/{m.id}" for m in objs if get_svg_path(m.id, m.category) is None]
    assert missing == [], f"Missing SVG assets: {missing}"


def test_svg_backed_objects_and_procedural_fallback() -> None:
    reg = ObjectRegistry()
    for meta in reg.all_objects():
        mob = reg.build(meta.id)
        if meta.id in PROCEDURAL_ARTICULATED_PREFERRED:
            assert mob is not None
        else:
            assert getattr(mob, "svg_backed", False) is True, f"{meta.id} should be SVG-backed"
            assert mob.width > 0.01 and mob.height > 0.01
    # Procedural opt-out still works cleanly
    apple_proc = reg.build("apple", use_svg=False)
    assert getattr(apple_proc, "svg_backed", False) is False


@pytest.mark.parametrize(
    ("obj_id", "attrs"),
    [
        ("car", ("rear_wheel", "front_wheel")),
        ("bus", ("rear_wheel", "front_wheel")),
        ("bicycle", ("rear_wheel", "front_wheel")),
        ("train", ("wheels", "rear_wheel", "front_wheel")),
        ("rocket", ("flame",)),
        ("clock", ("hour_hand", "minute_hand")),
        ("thermometer", ("mercury",)),
        ("bottle", ("liquid",)),
        ("beaker", ("liquid",)),
        ("bulb", ("glow_halo",)),
        ("traffic_light", ("red_light", "yellow_light", "green_light")),
    ],
)
def test_hybrid_animated_overlays_attached(obj_id: str, attrs: tuple[str, ...]) -> None:
    reg = ObjectRegistry()
    mob = reg.build(obj_id, with_overlays=True)
    assert getattr(mob, "svg_backed", False) is True
    for attr in attrs:
        assert getattr(mob, attr, None) is not None, f"{obj_id} missing overlay attr {attr}"


def test_contextual_icons_load() -> None:
    for oid in ("apple", "banana", "sun", "cloud", "bulb", "battery", "rocket", "book", "tree", "flower", "student", "laptop"):
        icon = load_contextual_icon(oid, height=0.52)
        assert icon is not None
        assert abs(icon.height - 0.52) < 0.05
