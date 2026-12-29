"""Offline Manim-safe SVG loader with aspect-safe normalization & hybrid animated overlays.

Loads bundled Microsoft Fluent Emoji Flat (MIT) / Google Noto Color Emoji (Apache 2.0)
SVGs from services/renderer/assets/<category>/<id>.svg, normalizes them to fit registry
bounding boxes, and attaches lightweight Manim procedural overlays for moving sub-parts
so car wheels spin, clock hands tick, rocket flames flicker, and liquids rise cleanly.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Callable

import numpy as np

ASSETS_ROOT = Path(__file__).resolve().parents[2] / "assets"
logger = logging.getLogger("manim.svg_loader")

# Track objects whose SVG could not be parsed so we don't spam warnings or retry endlessly.
_BROKEN_SVGS: set[str] = set()

# Objects with intricate moving geometry that look better with procedural rigs in active physics/math scenes
# while still exposing their SVG icon via load_contextual_icon().
PROCEDURAL_ARTICULATED_PREFERRED: set[str] = {
    "balance_scale",
    "pendulum",
    "circle",
    "square",
    "rectangle",
    "triangle",
}

# Hybrid SVG body + procedural moving overlay specs
HYBRID_OVERLAY_OBJECTS: set[str] = {
    "car",
    "bus",
    "bicycle",
    "train",
    "rocket",
    "clock",
    "thermometer",
    "bottle",
    "beaker",
    "bulb",
    "traffic_light",
}


def get_svg_path(obj_id: str, category: str | None = None) -> Path | None:
    """Locate bundled SVG for an object id (searching all categories if omitted)."""
    oid = obj_id.strip().lower()
    if category:
        candidate = ASSETS_ROOT / category.strip().lower() / f"{oid}.svg"
        if candidate.exists():
            return candidate
    for child in ASSETS_ROOT.glob(f"*/{oid}.svg"):
        if child.is_file():
            return child
    return None


def _fit_to_bbox(mob: Any, target_bbox: tuple[float, float], scale: float = 1.0) -> Any:
    """Fit a Manim mobject proportionally inside target_bbox * scale."""
    tw = max(0.25, target_bbox[0])
    th = max(0.25, target_bbox[1])
    w = float(getattr(mob, "width", 0.0) or 0.0)
    h = float(getattr(mob, "height", 0.0) or 0.0)
    if w > 1e-4 and h > 1e-4:
        factor = min(tw / w, th / h)
        mob.scale(factor)
    elif w > 1e-4:
        mob.scale_to_fit_width(tw)
    elif h > 1e-4:
        mob.scale_to_fit_height(th)
    if abs(scale - 1.0) > 1e-4:
        mob.scale(scale)
    mob.move_to(np.array([0.0, 0.0, 0.0]))
    return mob


def _attach_wheel_overlays(grp: Any, body: Any, positions_norm: list[tuple[float, float]], radius_norm: float) -> list[Any]:
    from manim import Circle, Line, VGroup

    w = body.width
    h = body.height
    cx, cy = body.get_center()[0], body.get_center()[1]
    r = max(0.08, radius_norm * min(w, h))
    wheels: list[Any] = []
    for nx, ny in positions_norm:
        pos = np.array([cx + nx * w, cy + ny * h, 0.0])
        ring = Circle(radius=r, color="#1E293B", stroke_width=2.0).set_stroke(opacity=0.65).move_to(pos)
        s1 = Line(pos + np.array([-r * 0.62, 0, 0]), pos + np.array([r * 0.62, 0, 0]), color="#CBD5E1", stroke_width=1.8)
        s2 = Line(pos + np.array([0, -r * 0.62, 0]), pos + np.array([0, r * 0.62, 0]), color="#CBD5E1", stroke_width=1.8)
        hub = Circle(radius=max(0.02, r * 0.22), color="#475569", stroke_width=1.0).set_fill("#E2E8F0", opacity=0.9).move_to(pos)
        wheel = VGroup(ring, s1, s2, hub)
        grp.add(wheel)
        wheels.append(wheel)
    return wheels


def attach_hybrid_overlays(obj_id: str, svg_mob: Any) -> Any:
    """Wrap an SVG mobject in a VGroup with lightweight procedural animated sub-parts."""
    from manim import Circle, Dot, Line, RoundedRectangle, VGroup

    oid = obj_id.strip().lower()
    grp = VGroup(svg_mob)
    w = float(svg_mob.width or 1.0)
    h = float(svg_mob.height or 1.0)
    cx, cy = svg_mob.get_center()[0], svg_mob.get_center()[1]

    if oid == "car":
        wheels = _attach_wheel_overlays(grp, svg_mob, [(-0.27, -0.25), (0.28, -0.25)], 0.11)
        grp.rear_wheel, grp.front_wheel = wheels[0], wheels[1]
    elif oid == "bus":
        wheels = _attach_wheel_overlays(grp, svg_mob, [(-0.28, -0.27), (0.29, -0.27)], 0.10)
        grp.rear_wheel, grp.front_wheel = wheels[0], wheels[1]
    elif oid == "bicycle":
        wheels = _attach_wheel_overlays(grp, svg_mob, [(-0.30, -0.18), (0.30, -0.18)], 0.17)
        grp.rear_wheel, grp.front_wheel = wheels[0], wheels[1]
    elif oid == "train":
        wheels = _attach_wheel_overlays(grp, svg_mob, [(-0.28, -0.32), (0.04, -0.32), (0.30, -0.32)], 0.09)
        grp.wheels = VGroup(*wheels)
        grp.rear_wheel, grp.front_wheel = wheels[0], wheels[-1]
    elif oid == "rocket":
        # Fluent's rocket SVG is diagonal (~45 deg) and already includes a crisp orange flame.
        # Attach a subtle glowing exhaust spark puff behind its bottom-left tail instead of a vertical cone.
        tail = np.array([cx - w * 0.34, cy - h * 0.34, 0.0])
        puff_outer = Circle(radius=min(w, h) * 0.11, color="#F97316", stroke_width=0).set_fill("#FB923C", opacity=0.55).move_to(tail)
        puff_inner = Circle(radius=min(w, h) * 0.06, color="#FEF08A", stroke_width=0).set_fill("#FEF08A", opacity=0.80).move_to(tail)
        flame = VGroup(puff_outer, puff_inner)
        grp = VGroup(flame, svg_mob)
        grp.flame = flame
    elif oid == "clock":
        face_c = np.array([cx, cy - h * 0.06, 0.0])
        r = min(w, h) * 0.28
        hour_hand = Line(face_c, face_c + np.array([r * 0.56, r * 0.42, 0]), color="#0F172A", stroke_width=4.2)
        minute_hand = Line(face_c, face_c + np.array([0.0, r * 0.85, 0]), color="#EF4444", stroke_width=2.8)
        pin = Dot(face_c, radius=max(0.028, r * 0.11), color="#0F172A")
        grp.add(hour_hand, minute_hand, pin)
        grp.hour_hand = hour_hand
        grp.minute_hand = minute_hand
    elif oid == "thermometer":
        # Fluent's thermometer is tilted diagonally; attach a subtle heat-glow dot on its red bulb
        bulb_c = np.array([cx + w * 0.19, cy - h * 0.19, 0.0])
        mercury = (
            Circle(radius=min(w, h) * 0.10, color="#EF4444", stroke_width=0)
            .set_fill("#EF4444", opacity=0.45)
            .move_to(bulb_c)
        )
        grp.add(mercury)
        grp.mercury = mercury
    elif oid in ("bottle", "beaker"):
        liq_w = max(0.14, w * 0.34)
        liq_h = max(0.18, h * 0.32)
        liq_col = "#38BDF8" if oid == "bottle" else "#22C55E"
        liquid = (
            RoundedRectangle(width=liq_w, height=liq_h, corner_radius=min(0.06, liq_w * 0.3), color=liq_col, stroke_width=0)
            .set_fill(liq_col, opacity=0.65)
            .move_to(np.array([cx, cy - h * 0.12, 0.0]))
        )
        grp.add(liquid)
        grp.liquid = liquid
    elif oid == "bulb":
        halo = (
            Circle(radius=max(w, h) * 0.46, color="#FACC15", stroke_width=0)
            .set_fill("#FEF08A", opacity=0.40)
            .move_to(np.array([cx, cy + h * 0.12, 0.0]))
        )
        grp = VGroup(halo, svg_mob)
        grp.glow_halo = halo
    elif oid == "traffic_light":
        r = max(0.045, min(w, h) * 0.08)
        red = Circle(radius=r, color="#EF4444", stroke_width=0).set_fill("#EF4444", opacity=0.9).move_to(np.array([cx, cy + h * 0.22, 0.0]))
        yel = Circle(radius=r, color="#FACC15", stroke_width=0).set_fill("#FACC15", opacity=0.9).move_to(np.array([cx, cy, 0.0]))
        grn = Circle(radius=r, color="#22C55E", stroke_width=0).set_fill("#22C55E", opacity=0.9).move_to(np.array([cx, cy - h * 0.22, 0.0]))
        grp.add(red, yel, grn)
        grp.red_light, grp.yellow_light, grp.green_light = red, yel, grn

    grp.svg_backed = True
    grp.object_id = oid
    return grp


def load_svg_mobject(
    obj_id: str,
    category: str | None = None,
    *,
    target_bbox: tuple[float, float] = (1.1, 1.1),
    scale: float = 1.0,
    with_overlays: bool = True,
    fallback_builder: Callable[[], Any] | None = None,
) -> Any | None:
    """Load and normalize a bundled SVG mobject, attaching hybrid overlays when applicable."""
    oid = obj_id.strip().lower()
    if oid in _BROKEN_SVGS:
        return fallback_builder() if fallback_builder else None

    svg_path = get_svg_path(oid, category)
    if svg_path is None:
        return fallback_builder() if fallback_builder else None

    try:
        from manim import SVGMobject

        mob = SVGMobject(str(svg_path))
        if len(mob.submobjects) == 0 and mob.width < 1e-4:
            raise ValueError(f"Empty SVGMobject from {svg_path}")
        _fit_to_bbox(mob, target_bbox, scale=scale)
        if with_overlays and oid in HYBRID_OVERLAY_OBJECTS:
            return attach_hybrid_overlays(oid, mob)
        mob.svg_backed = True
        mob.object_id = oid
        return mob
    except Exception as exc:
        logger.warning("Failed to load SVG %s (%s); falling back to procedural builder.", svg_path, exc)
        _BROKEN_SVGS.add(oid)
        return fallback_builder() if fallback_builder else None


def load_contextual_icon(obj_id: str, height: float = 0.56) -> Any | None:
    """Load a crisp standalone SVG icon sized to `height` (no moving overlays)."""
    mob = load_svg_mobject(obj_id, target_bbox=(height * 1.4, height), scale=1.0, with_overlays=False)
    if mob is None:
        return None
    if getattr(mob, "height", 0.0) > 1e-4:
        mob.scale_to_fit_height(height)
    return mob
