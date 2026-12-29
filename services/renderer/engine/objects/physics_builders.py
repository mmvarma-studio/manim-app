"""Reusable bright 2D procedural Physics builders (glass, ice, particles, thermometer, vectors, lens, pendulum)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def make_glass_container(
    width: float = 2.6,
    height: float = 2.7,
    fill_ratio: float = 0.0,
    liquid_color: str = "#7DD3FC",
    liquid_opacity: float = 0.55,
) -> tuple[Any, Any]:
    """Return (container_group, liquid_rect_or_none) drawn crisp for light canvas."""
    from manim import Line, Rectangle, VGroup

    glass_bg = (
        Rectangle(width=width, height=height, stroke_width=0)
        .set_fill("#E0F2FE", opacity=0.22)
    )
    liq = None
    items: list[Any] = [glass_bg]
    if fill_ratio > 0.0:
        clamped = min(0.88, max(0.05, fill_ratio))
        lh = height * clamped
        liq = (
            Rectangle(width=width - 0.1, height=lh, color=liquid_color, stroke_width=0)
            .set_fill(liquid_color, opacity=liquid_opacity)
            .move_to(np.array([0.0, -height / 2 + lh / 2 + 0.04, 0.0]))
        )
        meniscus = Line(
            np.array([-width / 2 + 0.05, -height / 2 + lh + 0.04, 0.0]),
            np.array([width / 2 - 0.05, -height / 2 + lh + 0.04, 0.0]),
            color="#0284C7",
            stroke_width=3,
        )
        items.extend([liq, meniscus])

    left = Line(np.array([-width / 2, height / 2, 0]), np.array([-width / 2, -height / 2, 0]), color="#334155", stroke_width=4.5)
    bottom = Line(np.array([-width / 2, -height / 2, 0]), np.array([width / 2, -height / 2, 0]), color="#334155", stroke_width=5)
    right = Line(np.array([width / 2, -height / 2, 0]), np.array([width / 2, height / 2, 0]), color="#334155", stroke_width=4.5)
    rim_l = Line(np.array([-width / 2 - 0.12, height / 2, 0]), np.array([-width / 2, height / 2, 0]), color="#334155", stroke_width=4.5)
    rim_r = Line(np.array([width / 2, height / 2, 0]), np.array([width / 2 + 0.12, height / 2, 0]), color="#334155", stroke_width=4.5)
    items.extend([left, bottom, right, rim_l, rim_r])
    return VGroup(*items), liq


def make_ice_cubes(count: int = 3, size: float = 0.62) -> Any:
    """Build crisp beveled cyan ice cubes with specular highlights."""
    from manim import Line, RoundedRectangle, VGroup

    cubes = VGroup()
    offsets = [
        (-size * 0.65, 0.0, 0.08),
        (size * 0.55, -0.04, -0.1),
        (-0.05, size * 0.72, 0.05),
        (size * 0.62, size * 0.74, -0.08),
    ]
    for i in range(max(1, min(count, len(offsets)))):
        ox, oy, rot = offsets[i]
        cube = (
            RoundedRectangle(corner_radius=0.09, width=size, height=size, color="#0284C7", stroke_width=3)
            .set_fill("#BAE6FD", opacity=0.88)
        )
        shine = Line(
            np.array([-size * 0.3, size * 0.25, 0]),
            np.array([size * 0.15, size * 0.25, 0]),
            color="#FFFFFF",
            stroke_width=4,
        )
        shine2 = Line(
            np.array([-size * 0.3, size * 0.25, 0]),
            np.array([-size * 0.3, -size * 0.08, 0]),
            color="#FFFFFF",
            stroke_width=3,
        )
        grp = VGroup(cube, shine, shine2).rotate(rot).move_to(np.array([ox, oy, 0.0]))
        cubes.add(grp)
    return cubes


def make_particle_cluster(
    state: str = "solid",
    box_w: float = 2.4,
    box_h: float = 2.0,
    dot_color: str | None = None,
) -> tuple[Any, list[tuple[Any, np.ndarray]]]:
    """Build deterministic water/matter particles for solid, liquid, or gas."""
    from manim import Circle, Line, VGroup

    color = dot_color or {"solid": "#0284C7", "liquid": "#0EA5E9", "gas": "#F97316"}.get(state, "#0284C7")
    stroke = {"solid": "#0C4A6E", "liquid": "#0369A1", "gas": "#9A3412"}.get(state, "#0F172A")
    dots: list[tuple[Any, np.ndarray]] = []
    grp = VGroup()

    if state == "solid":
        cols, rows = 4, 3
        xs = np.linspace(-box_w * 0.33, box_w * 0.33, cols)
        ys = np.linspace(-box_h * 0.3, box_h * 0.3, rows)
        positions = [np.array([float(x), float(y), 0.0]) for y in ys for x in xs]
        # Subtle crystal lattice bonds
        for r in range(rows):
            for c in range(cols):
                idx = r * cols + c
                if c + 1 < cols:
                    grp.add(Line(positions[idx], positions[idx + 1], color="#7DD3FC", stroke_width=2.0))
                if r + 1 < rows:
                    grp.add(Line(positions[idx], positions[idx + cols], color="#7DD3FC", stroke_width=2.0))
    elif state == "liquid":
        positions = [
            np.array([x, y, 0.0])
            for x, y in (
                (-0.82, -0.62), (-0.34, -0.68), (0.18, -0.58), (0.72, -0.64),
                (-0.62, -0.18), (-0.08, -0.22), (0.45, -0.14), (0.85, -0.20),
                (-0.78, 0.25), (-0.25, 0.18), (0.28, 0.24), (0.68, 0.20),
            )
        ]
    else:  # gas
        positions = [
            np.array([x, y, 0.0])
            for x, y in (
                (-0.88, 0.65), (-0.12, 0.72), (0.74, 0.56),
                (-0.55, 0.08), (0.26, 0.12), (0.84, -0.06),
                (-0.76, -0.58), (0.04, -0.64), (0.62, -0.52),
            )
        ]

    for p in positions:
        c_mob = Circle(radius=0.14, color=stroke, stroke_width=2.2).set_fill(color, opacity=0.95).move_to(p)
        dots.append((c_mob, p.copy()))
        grp.add(c_mob)
    return grp, dots


def make_thermometer(
    temp_c: float = 0.0,
    min_c: float = -20.0,
    max_c: float = 100.0,
    height: float = 3.2,
) -> tuple[Any, Any, Any]:
    """Build a crisp lab thermometer returning (group, mercury_rect, label_mob)."""
    from manim import Circle, Line, Rectangle, RoundedRectangle, Text, VGroup

    tube_w = 0.34
    bulb_r = 0.34
    outer = RoundedRectangle(
        corner_radius=tube_w / 2,
        width=tube_w,
        height=height,
        color="#334155",
        stroke_width=3.5,
    ).set_fill("#F1F5F9", opacity=1.0)
    bulb = Circle(radius=bulb_r, color="#334155", stroke_width=3.5).set_fill("#EF4444", opacity=1.0)
    bulb.move_to(np.array([0.0, -height / 2 - bulb_r * 0.45, 0.0]))

    frac = max(0.08, min(0.95, (temp_c - min_c) / max(1.0, max_c - min_c)))
    col_h = (height - 0.25) * frac
    mercury = (
        Rectangle(width=tube_w * 0.46, height=col_h, stroke_width=0)
        .set_fill("#EF4444", opacity=1.0)
        .move_to(np.array([0.0, -height / 2 + col_h / 2 + 0.06, 0.0]))
    )

    ticks = VGroup()
    for t_val in (0, 50, 100):
        tf = (t_val - min_c) / max(1.0, max_c - min_c)
        ty = -height / 2 + 0.06 + (height - 0.25) * tf
        ticks.add(Line(np.array([tube_w / 2, ty, 0]), np.array([tube_w / 2 + 0.14, ty, 0]), color="#334155", stroke_width=2.5))
        ticks.add(Text(f"{t_val}°C", font_size=15, color="#334155").move_to(np.array([tube_w / 2 + 0.56, ty, 0])))

    lbl = Text(f"{temp_c:.0f}°C", font_size=22, color="#DC2626", weight="BOLD").move_to(
        np.array([0.0, height / 2 + 0.36, 0.0])
    )
    return VGroup(outer, mercury, bulb, ticks, lbl), mercury, lbl


def make_heat_arrows(count: int = 3, color: str = "#EA580C") -> Any:
    """Build upward thermal energy arrows."""
    from manim import Arrow, VGroup

    grp = VGroup()
    xs = np.linspace(-0.7, 0.7, max(1, count))
    for x in xs:
        grp.add(
            Arrow(
                np.array([float(x), -0.55, 0]),
                np.array([float(x), 0.55, 0]),
                buff=0,
                color=color,
                stroke_width=5,
                max_tip_length_to_length_ratio=0.35,
            )
        )
    return grp


def make_force_arrow(
    start: tuple[float, float],
    end: tuple[float, float],
    label: str,
    color: str = "#2563EB",
) -> Any:
    """Thick labeled Physics vector arrow."""
    from manim import Arrow, Text, VGroup

    s = np.array([start[0], start[1], 0.0])
    e = np.array([end[0], end[1], 0.0])
    arr = Arrow(s, e, buff=0, color=color, stroke_width=6, max_tip_length_to_length_ratio=0.28)
    mid = (s + e) / 2.0
    direction = e - s
    perp = np.array([-direction[1], direction[0], 0.0])
    nrm = float(np.linalg.norm(perp)) or 1.0
    lbl = Text(label, font_size=19, color=color, weight="BOLD").move_to(mid + (perp / nrm) * 0.32)
    return VGroup(arr, lbl)


def make_pendulum(angle_rad: float, length: float = 2.6, pivot: tuple[float, float] = (-2.2, 1.8)) -> Any:
    """Build a crisp pendulum at a specified angle (radians from vertical)."""
    from manim import Circle, DashedLine, Dot, Line, VGroup

    p = np.array([pivot[0], pivot[1], 0.0])
    bob_pos = p + np.array([length * math.sin(angle_rad), -length * math.cos(angle_rad), 0.0])
    ref = DashedLine(p, p + np.array([0.0, -length - 0.3, 0.0]), color="#94A3B8", stroke_width=2.5)
    rod = Line(p, bob_pos, color="#334155", stroke_width=4.5)
    bob = Circle(radius=0.3, color="#1D4ED8", stroke_width=3.5).set_fill("#3B82F6", opacity=0.95).move_to(bob_pos)
    pin = Dot(p, radius=0.08, color="#0F172A")
    return VGroup(ref, rod, bob, pin)


def make_convex_lens(height: float = 3.0, width: float = 0.55) -> Any:
    """Build a clean biconvex glass lens shape."""
    from manim import ArcBetweenPoints, VGroup

    top = np.array([0.0, height / 2, 0.0])
    bot = np.array([0.0, -height / 2, 0.0])
    left_arc = ArcBetweenPoints(top, bot, angle=0.58, color="#0284C7", stroke_width=4)
    right_arc = ArcBetweenPoints(bot, top, angle=0.58, color="#0284C7", stroke_width=4)
    fill_l = ArcBetweenPoints(top, bot, angle=0.58, stroke_width=0).set_fill("#BAE6FD", opacity=0.35)
    fill_r = ArcBetweenPoints(bot, top, angle=0.58, stroke_width=0).set_fill("#BAE6FD", opacity=0.35)
    return VGroup(fill_l, fill_r, left_arc, right_arc)
