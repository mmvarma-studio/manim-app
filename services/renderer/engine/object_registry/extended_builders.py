"""26 new illustrated real-world procedural Manim builders (zero external AI dependencies).

All builders use the unified bright-illustrated 2D flat style with layered fills,
specular highlights, crisp strokes, and animatable sub-parts attached as attributes.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def make_clock(color: str = "#2563EB", scale: float = 1.0) -> Any:
    from manim import Circle, Dot, Line, VGroup

    rim = Circle(radius=0.74, color=color, stroke_width=7).set_fill("#FFFFFF", opacity=1.0)
    ticks = VGroup()
    for i in range(12):
        ang = i * (2 * math.pi / 12)
        inner = 0.56 if i % 3 == 0 else 0.61
        p1 = np.array([math.cos(ang) * inner, math.sin(ang) * inner, 0])
        p2 = np.array([math.cos(ang) * 0.68, math.sin(ang) * 0.68, 0])
        ticks.add(Line(p1, p2, color="#334155", stroke_width=3.5 if i % 3 == 0 else 2.0))
    hour_hand = Line(np.array([0, 0, 0]), np.array([0.28, 0.20, 0]), color="#0F172A", stroke_width=6)
    minute_hand = Line(np.array([0, 0, 0]), np.array([0.0, 0.50, 0]), color="#EF4444", stroke_width=4)
    pin = Dot(np.array([0, 0, 0]), radius=0.06, color="#0F172A")
    grp = VGroup(rim, ticks, hour_hand, minute_hand, pin).scale(scale)
    grp.hour_hand = hour_hand
    grp.minute_hand = minute_hand
    return grp


def make_coin(color: str = "#FACC15", scale: float = 1.0) -> Any:
    from manim import Circle, Text, VGroup

    outer = Circle(radius=0.42, color="#B45309", stroke_width=4).set_fill(color, opacity=1.0)
    inner = Circle(radius=0.31, color="#D97706", stroke_width=2).set_fill("#FDE047", opacity=0.95)
    sym = Text("$", font_size=28, color="#92400E", weight="BOLD").move_to(np.array([0, 0, 0]))
    return VGroup(outer, inner, sym).scale(scale)


def make_bottle(color: str = "#38BDF8", scale: float = 1.0) -> Any:
    from manim import Line, Rectangle, RoundedRectangle, VGroup

    body = RoundedRectangle(width=0.58, height=1.18, corner_radius=0.14, color="#0284C7", stroke_width=2.8).set_fill("#E0F2FE", opacity=0.88)
    liquid = RoundedRectangle(width=0.50, height=0.68, corner_radius=0.10, color=color, stroke_width=0).set_fill(color, opacity=0.92).move_to(np.array([0, -0.20, 0]))
    neck = Rectangle(width=0.26, height=0.24, color="#0284C7", stroke_width=2.5).set_fill("#E0F2FE", opacity=0.9).move_to(np.array([0, 0.70, 0]))
    cap = RoundedRectangle(width=0.32, height=0.16, corner_radius=0.04, color="#1D4ED8", stroke_width=2).set_fill("#2563EB", opacity=1.0).move_to(np.array([0, 0.88, 0]))
    shine = Line(np.array([-0.16, 0.36, 0]), np.array([-0.16, -0.32, 0]), color="#FFFFFF", stroke_width=4).set_opacity(0.65)
    grp = VGroup(body, liquid, neck, cap, shine).scale(scale)
    grp.liquid = liquid
    return grp


def make_chair(color: str = "#D97706", scale: float = 1.0) -> Any:
    from manim import Line, RoundedRectangle, VGroup

    back = RoundedRectangle(width=0.68, height=0.58, corner_radius=0.06, color="#78350F", stroke_width=2.5).set_fill(color, opacity=1.0).move_to(np.array([-0.18, 0.45, 0]))
    seat = RoundedRectangle(width=0.78, height=0.16, corner_radius=0.04, color="#78350F", stroke_width=2.5).set_fill("#F59E0B", opacity=1.0).move_to(np.array([0, -0.02, 0]))
    leg_l = Line(np.array([-0.32, -0.08, 0]), np.array([-0.32, -0.68, 0]), color="#64748B", stroke_width=6)
    leg_r = Line(np.array([0.32, -0.08, 0]), np.array([0.32, -0.68, 0]), color="#64748B", stroke_width=6)
    return VGroup(back, leg_l, leg_r, seat).scale(scale)


def make_ruler(color: str = "#FACC15", scale: float = 1.0) -> Any:
    from manim import Line, RoundedRectangle, VGroup

    bar = RoundedRectangle(width=2.4, height=0.46, corner_radius=0.05, color="#B45309", stroke_width=2.5).set_fill(color, opacity=0.98)
    ticks = VGroup()
    for i in range(11):
        x = -1.0 + i * 0.20
        h = 0.20 if i % 5 == 0 else 0.12
        ticks.add(Line(np.array([x, 0.23, 0]), np.array([x, 0.23 - h, 0]), color="#78350F", stroke_width=2.5 if i % 5 == 0 else 1.8))
    return VGroup(bar, ticks).scale(scale)


def make_balance_scale(color: str = "#475569", scale: float = 1.0) -> Any:
    from manim import Arc, Circle, Line, Polygon, RoundedRectangle, VGroup

    base = RoundedRectangle(width=1.4, height=0.22, corner_radius=0.06, color="#1E293B", stroke_width=2).set_fill(color, opacity=1.0).move_to(np.array([0, -0.78, 0]))
    post = Line(np.array([0, -0.70, 0]), np.array([0, 0.62, 0]), color=color, stroke_width=8)
    pivot = Circle(radius=0.10, color="#F59E0B", stroke_width=2).set_fill("#FACC15", opacity=1.0).move_to(np.array([0, 0.62, 0]))
    beam = Line(np.array([-1.25, 0.62, 0]), np.array([1.25, 0.62, 0]), color="#334155", stroke_width=7)

    left_rope = VGroup(
        Line(np.array([-1.18, 0.62, 0]), np.array([-1.46, -0.04, 0]), color="#64748B", stroke_width=2.2),
        Line(np.array([-1.18, 0.62, 0]), np.array([-0.90, -0.04, 0]), color="#64748B", stroke_width=2.2),
    )
    left_pan = Arc(radius=0.34, start_angle=math.pi, angle=math.pi, color="#0284C7", stroke_width=4).set_fill("#BAE6FD", opacity=0.85).move_to(np.array([-1.18, -0.14, 0]))
    left_group = VGroup(left_rope, left_pan)

    right_rope = VGroup(
        Line(np.array([1.18, 0.62, 0]), np.array([0.90, -0.04, 0]), color="#64748B", stroke_width=2.2),
        Line(np.array([1.18, 0.62, 0]), np.array([1.46, -0.04, 0]), color="#64748B", stroke_width=2.2),
    )
    right_pan = Arc(radius=0.34, start_angle=math.pi, angle=math.pi, color="#EA580C", stroke_width=4).set_fill("#FED7AA", opacity=0.85).move_to(np.array([1.18, -0.14, 0]))
    right_group = VGroup(right_rope, right_pan)

    cap = Polygon(np.array([-0.14, 0.68, 0]), np.array([0, 0.88, 0]), np.array([0.14, 0.68, 0]), color="#D97706", stroke_width=0).set_fill("#F59E0B", opacity=1.0)
    grp = VGroup(base, post, beam, left_group, right_group, pivot, cap).scale(scale)
    grp.beam = beam
    grp.pivot = pivot
    grp.left_pan = left_group
    grp.right_pan = right_group
    return grp


def make_umbrella(color: str = "#EF4444", scale: float = 1.0) -> Any:
    from manim import Arc, Line, Sector, VGroup

    dome = Sector(radius=0.82, angle=math.pi, start_angle=0, color="#B91C1C", stroke_width=2.5).set_fill(color, opacity=1.0).move_to(np.array([0, 0.25, 0]))
    stripe = Sector(radius=0.82, angle=math.pi / 3, start_angle=math.pi / 3, color="#FEE2E2", stroke_width=0).set_fill("#FFFFFF", opacity=0.45).move_to(np.array([0, 0.25, 0]))
    shaft = Line(np.array([0, 0.25, 0]), np.array([0, -0.68, 0]), color="#475569", stroke_width=5)
    hook = Arc(radius=0.14, start_angle=math.pi, angle=math.pi, color="#475569", stroke_width=5).move_to(np.array([0.14, -0.68, 0]))
    return VGroup(shaft, hook, dome, stripe).scale(scale)


def make_school(color: str = "#FEF3C7", scale: float = 1.0) -> Any:
    from manim import Circle, Line, Polygon, Rectangle, Square, VGroup

    body = Rectangle(width=2.2, height=1.25, color="#B45309", stroke_width=2.8).set_fill(color, opacity=1.0).move_to(np.array([0, -0.15, 0]))
    roof = Polygon(np.array([-1.25, 0.48, 0]), np.array([0, 1.08, 0]), np.array([1.25, 0.48, 0]), color="#991B1B", stroke_width=2.8).set_fill("#DC2626", opacity=1.0)
    door = Rectangle(width=0.44, height=0.62, color="#78350F", stroke_width=2).set_fill("#92400E", opacity=1.0).move_to(np.array([0, -0.46, 0]))
    wins = VGroup(
        Square(side_length=0.28, color="#0284C7", stroke_width=2).set_fill("#BAE6FD", opacity=1.0).move_to(np.array([-0.68, 0.05, 0])),
        Square(side_length=0.28, color="#0284C7", stroke_width=2).set_fill("#BAE6FD", opacity=1.0).move_to(np.array([0.68, 0.05, 0])),
    )
    clock = Circle(radius=0.18, color="#0F172A", stroke_width=2).set_fill("#FFFFFF", opacity=1.0).move_to(np.array([0, 0.68, 0]))
    pole = Line(np.array([0, 1.08, 0]), np.array([0, 1.55, 0]), color="#475569", stroke_width=3.5)
    flag = Polygon(np.array([0, 1.55, 0]), np.array([0.38, 1.44, 0]), np.array([0, 1.33, 0]), color="#1D4ED8", stroke_width=0).set_fill("#2563EB", opacity=1.0)
    return VGroup(body, roof, door, wins, clock, pole, flag).scale(scale)


def make_phone(color: str = "#1E293B", scale: float = 1.0) -> Any:
    from manim import Circle, RoundedRectangle, VGroup

    frame = RoundedRectangle(width=0.72, height=1.28, corner_radius=0.12, color="#334155", stroke_width=3).set_fill(color, opacity=1.0)
    screen = RoundedRectangle(width=0.58, height=0.96, corner_radius=0.06, color="#0284C7", stroke_width=1.5).set_fill("#38BDF8", opacity=0.92).move_to(np.array([0, 0.04, 0]))
    home = Circle(radius=0.045, color="#94A3B8", stroke_width=1.5).move_to(np.array([0, -0.54, 0]))
    return VGroup(frame, screen, home).scale(scale)


def make_laptop(color: str = "#334155", scale: float = 1.0) -> Any:
    from manim import Polygon, RoundedRectangle, VGroup

    screen_frame = RoundedRectangle(width=1.75, height=1.10, corner_radius=0.08, color="#1E293B", stroke_width=3).set_fill(color, opacity=1.0).move_to(np.array([0, 0.18, 0]))
    display = RoundedRectangle(width=1.54, height=0.88, corner_radius=0.04, color="#0284C7", stroke_width=1.5).set_fill("#BAE6FD", opacity=0.95).move_to(np.array([0, 0.18, 0]))
    base = Polygon(
        np.array([-0.92, -0.37, 0]),
        np.array([0.92, -0.37, 0]),
        np.array([1.14, -0.60, 0]),
        np.array([-1.14, -0.60, 0]),
        color="#475569",
        stroke_width=2.5,
    ).set_fill("#94A3B8", opacity=1.0)
    return VGroup(screen_frame, display, base).scale(scale)


def make_rocket(color: str = "#F8FAFC", scale: float = 1.0) -> Any:
    from manim import Circle, Polygon, RoundedRectangle, VGroup

    body = RoundedRectangle(width=0.68, height=1.35, corner_radius=0.22, color="#334155", stroke_width=2.5).set_fill(color, opacity=1.0)
    nose = Polygon(np.array([-0.32, 0.56, 0]), np.array([0, 1.18, 0]), np.array([0.32, 0.56, 0]), color="#991B1B", stroke_width=2).set_fill("#EF4444", opacity=1.0)
    fin_l = Polygon(np.array([-0.34, -0.18, 0]), np.array([-0.68, -0.68, 0]), np.array([-0.34, -0.56, 0]), color="#991B1B", stroke_width=2).set_fill("#EF4444", opacity=1.0)
    fin_r = Polygon(np.array([0.34, -0.18, 0]), np.array([0.68, -0.68, 0]), np.array([0.34, -0.56, 0]), color="#991B1B", stroke_width=2).set_fill("#EF4444", opacity=1.0)
    window = Circle(radius=0.17, color="#0284C7", stroke_width=4).set_fill("#BAE6FD", opacity=1.0).move_to(np.array([0, 0.22, 0]))
    flame_outer = Polygon(np.array([-0.22, -0.68, 0]), np.array([0, -1.25, 0]), np.array([0.22, -0.68, 0]), color="#EA580C", stroke_width=0).set_fill("#F97316", opacity=0.95)
    flame_inner = Polygon(np.array([-0.12, -0.68, 0]), np.array([0, -1.04, 0]), np.array([0.12, -0.68, 0]), color="#FACC15", stroke_width=0).set_fill("#FEF08A", opacity=1.0)
    flame = VGroup(flame_outer, flame_inner)
    grp = VGroup(flame, fin_l, fin_r, body, nose, window).scale(scale)
    grp.flame = flame
    return grp


def make_airplane(color: str = "#FFFFFF", scale: float = 1.0) -> Any:
    from manim import Circle, Ellipse, Polygon, VGroup

    fuselage = Ellipse(width=2.35, height=0.52, color="#334155", stroke_width=2.5).set_fill(color, opacity=1.0)
    stripe = Ellipse(width=2.10, height=0.10, color="#2563EB", stroke_width=0).set_fill("#2563EB", opacity=0.85).move_to(np.array([0, -0.05, 0]))
    wing_top = Polygon(np.array([-0.18, 0.14, 0]), np.array([-0.68, 0.72, 0]), np.array([-0.38, 0.72, 0]), np.array([0.32, 0.14, 0]), color="#1E3A8A", stroke_width=2).set_fill("#3B82F6", opacity=1.0)
    wing_bot = Polygon(np.array([-0.18, -0.14, 0]), np.array([-0.68, -0.72, 0]), np.array([-0.38, -0.72, 0]), np.array([0.32, -0.14, 0]), color="#1E3A8A", stroke_width=2).set_fill("#2563EB", opacity=1.0)
    tail = Polygon(np.array([-0.82, 0.16, 0]), np.array([-1.18, 0.62, 0]), np.array([-1.02, 0.16, 0]), color="#991B1B", stroke_width=2).set_fill("#EF4444", opacity=1.0)
    windows = VGroup(*[Circle(radius=0.055, color="#0284C7", stroke_width=1).set_fill("#BAE6FD", opacity=1.0).move_to(np.array([0.65 - i * 0.25, 0.08, 0])) for i in range(4)])
    return VGroup(wing_top, wing_bot, tail, fuselage, stripe, windows).scale(scale)


def make_train(color: str = "#EF4444", scale: float = 1.0) -> Any:
    from manim import Circle, Line, Rectangle, RoundedRectangle, VGroup

    boiler = RoundedRectangle(width=1.85, height=0.72, corner_radius=0.14, color="#991B1B", stroke_width=2.5).set_fill(color, opacity=1.0).move_to(np.array([0.22, -0.05, 0]))
    cab = RoundedRectangle(width=0.92, height=1.18, corner_radius=0.08, color="#991B1B", stroke_width=2.5).set_fill("#DC2626", opacity=1.0).move_to(np.array([-0.68, 0.18, 0]))
    roof = RoundedRectangle(width=1.08, height=0.16, corner_radius=0.05, color="#1E293B", stroke_width=0).set_fill("#334155", opacity=1.0).move_to(np.array([-0.68, 0.80, 0]))
    win = Rectangle(width=0.52, height=0.42, color="#0284C7", stroke_width=2).set_fill("#BAE6FD", opacity=1.0).move_to(np.array([-0.68, 0.36, 0]))
    stack = Rectangle(width=0.26, height=0.42, color="#1E293B", stroke_width=2).set_fill("#334155", opacity=1.0).move_to(np.array([0.78, 0.48, 0]))
    wheels = VGroup()
    for x in (-0.72, 0.05, 0.72):
        tire = Circle(radius=0.26, color="#0F172A", stroke_width=7).set_fill("#FACC15", opacity=0.95).move_to(np.array([x, -0.52, 0]))
        spoke = Line(np.array([x - 0.14, -0.52, 0]), np.array([x + 0.14, -0.52, 0]), color="#0F172A", stroke_width=2.5)
        wheels.add(VGroup(tire, spoke))
    rod = Line(np.array([-0.72, -0.52, 0]), np.array([0.72, -0.52, 0]), color="#E2E8F0", stroke_width=4)
    grp = VGroup(boiler, cab, roof, win, stack, wheels, rod).scale(scale)
    grp.wheels = wheels
    return grp


def make_boat(color: str = "#B45309", scale: float = 1.0) -> Any:
    from manim import Line, Polygon, VGroup

    hull = Polygon(
        np.array([-1.05, 0.0, 0]),
        np.array([1.05, 0.0, 0]),
        np.array([0.72, -0.48, 0]),
        np.array([-0.78, -0.48, 0]),
        color="#78350F",
        stroke_width=2.8,
    ).set_fill(color, opacity=1.0)
    mast = Line(np.array([-0.05, 0.0, 0]), np.array([-0.05, 1.32, 0]), color="#78350F", stroke_width=6)
    sail_main = Polygon(np.array([-0.02, 1.28, 0]), np.array([0.85, 0.12, 0]), np.array([-0.02, 0.12, 0]), color="#CBD5E1", stroke_width=2).set_fill("#FFFFFF", opacity=1.0)
    sail_jib = Polygon(np.array([-0.08, 1.12, 0]), np.array([-0.72, 0.14, 0]), np.array([-0.08, 0.14, 0]), color="#EF4444", stroke_width=2).set_fill("#FCA5A5", opacity=1.0)
    return VGroup(mast, sail_main, sail_jib, hull).scale(scale)


def make_traffic_light(color: str = "#1E293B", scale: float = 1.0) -> Any:
    from manim import Circle, Line, RoundedRectangle, VGroup

    pole = Line(np.array([0, -0.68, 0]), np.array([0, -1.25, 0]), color="#64748B", stroke_width=8)
    box = RoundedRectangle(width=0.66, height=1.50, corner_radius=0.14, color="#0F172A", stroke_width=3).set_fill(color, opacity=1.0)
    red = Circle(radius=0.18, color="#7F1D1D", stroke_width=2).set_fill("#EF4444", opacity=1.0).move_to(np.array([0, 0.44, 0]))
    yellow = Circle(radius=0.18, color="#78350F", stroke_width=2).set_fill("#FACC15", opacity=1.0).move_to(np.array([0, 0.0, 0]))
    green = Circle(radius=0.18, color="#14532D", stroke_width=2).set_fill("#22C55E", opacity=1.0).move_to(np.array([0, -0.44, 0]))
    grp = VGroup(pole, box, red, yellow, green).scale(scale)
    grp.red = red
    grp.yellow = yellow
    grp.green = green
    return grp


def make_mountain(color: str = "#64748B", scale: float = 1.0) -> Any:
    from manim import Polygon, VGroup

    peak = Polygon(np.array([-1.25, -0.70, 0]), np.array([0, 1.05, 0]), np.array([1.25, -0.70, 0]), color="#334155", stroke_width=2.5).set_fill(color, opacity=1.0)
    shade = Polygon(np.array([0, 1.05, 0]), np.array([1.25, -0.70, 0]), np.array([0.12, -0.70, 0]), color="#475569", stroke_width=0).set_fill("#475569", opacity=0.45)
    snow = Polygon(np.array([-0.40, 0.48, 0]), np.array([0, 1.05, 0]), np.array([0.40, 0.48, 0]), np.array([0.16, 0.34, 0]), np.array([0, 0.46, 0]), np.array([-0.18, 0.34, 0]), color="#E2E8F0", stroke_width=1.5).set_fill("#FFFFFF", opacity=1.0)
    return VGroup(peak, shade, snow).scale(scale)


def make_water_drop(color: str = "#0EA5E9", scale: float = 1.0) -> Any:
    from manim import Arc, Circle, Polygon, VGroup

    bottom = Circle(radius=0.34, color="#0284C7", stroke_width=2.5).set_fill(color, opacity=1.0).shift(np.array([0, -0.14, 0]))
    tip = Polygon(np.array([-0.32, -0.02, 0]), np.array([0, 0.56, 0]), np.array([0.32, -0.02, 0]), color=color, stroke_width=0).set_fill(color, opacity=1.0)
    shine = Arc(radius=0.18, start_angle=1.8, angle=1.1, color="#E0F2FE", stroke_width=4).shift(np.array([-0.08, -0.14, 0]))
    return VGroup(bottom, tip, shine).scale(scale)


def make_flower(color: str = "#EC4899", scale: float = 1.0) -> Any:
    from manim import Circle, Ellipse, Line, VGroup

    stem = Line(np.array([0, 0.05, 0]), np.array([0, -0.95, 0]), color="#15803D", stroke_width=6)
    leaf_l = Ellipse(width=0.42, height=0.18, color="#15803D", stroke_width=1.5).set_fill("#22C55E", opacity=1.0).rotate(0.55).move_to(np.array([-0.24, -0.48, 0]))
    leaf_r = Ellipse(width=0.42, height=0.18, color="#15803D", stroke_width=1.5).set_fill("#22C55E", opacity=1.0).rotate(-0.55).move_to(np.array([0.24, -0.60, 0]))
    petals = VGroup()
    for i in range(6):
        ang = i * (2 * math.pi / 6)
        px, py = math.cos(ang) * 0.30, 0.28 + math.sin(ang) * 0.30
        petals.add(Circle(radius=0.22, color="#BE185D", stroke_width=1.5).set_fill(color, opacity=1.0).move_to(np.array([px, py, 0])))
    center = Circle(radius=0.18, color="#B45309", stroke_width=2).set_fill("#FACC15", opacity=1.0).move_to(np.array([0, 0.28, 0]))
    return VGroup(stem, leaf_l, leaf_r, petals, center).scale(scale)


def make_leaf(color: str = "#22C55E", scale: float = 1.0) -> Any:
    from manim import Ellipse, Line, VGroup

    blade = Ellipse(width=0.92, height=0.48, color="#15803D", stroke_width=2.5).set_fill(color, opacity=1.0).rotate(0.45)
    midrib = Line(np.array([-0.42, -0.22, 0]), np.array([0.38, 0.20, 0]), color="#14532D", stroke_width=2.5)
    v1 = Line(np.array([-0.08, -0.04, 0]), np.array([-0.14, 0.16, 0]), color="#86EFAC", stroke_width=2)
    v2 = Line(np.array([0.08, 0.04, 0]), np.array([0.14, -0.14, 0]), color="#86EFAC", stroke_width=2)
    return VGroup(blade, midrib, v1, v2).scale(scale)


def make_bird(color: str = "#38BDF8", scale: float = 1.0) -> Any:
    from manim import Circle, Dot, Ellipse, Polygon, VGroup

    body = Ellipse(width=0.92, height=0.52, color="#0284C7", stroke_width=2.2).set_fill(color, opacity=1.0)
    head = Circle(radius=0.22, color="#0284C7", stroke_width=2).set_fill(color, opacity=1.0).move_to(np.array([0.42, 0.18, 0]))
    beak = Polygon(np.array([0.60, 0.22, 0]), np.array([0.82, 0.16, 0]), np.array([0.60, 0.10, 0]), color="#B45309", stroke_width=0).set_fill("#F59E0B", opacity=1.0)
    eye = Dot(np.array([0.48, 0.24, 0]), radius=0.04, color="#0F172A")
    tail = Polygon(np.array([-0.42, 0.04, 0]), np.array([-0.78, 0.22, 0]), np.array([-0.70, -0.12, 0]), color="#0369A1", stroke_width=0).set_fill("#0284C7", opacity=1.0)
    wing = Polygon(np.array([-0.10, 0.08, 0]), np.array([0.14, 0.56, 0]), np.array([-0.34, 0.42, 0]), color="#0369A1", stroke_width=2).set_fill("#7DD3FC", opacity=1.0)
    grp = VGroup(tail, body, wing, head, beak, eye).scale(scale)
    grp.wing = wing
    return grp


def make_fish(color: str = "#F97316", scale: float = 1.0) -> Any:
    from manim import Dot, Ellipse, Polygon, VGroup

    body = Ellipse(width=1.05, height=0.60, color="#C2410C", stroke_width=2.5).set_fill(color, opacity=1.0)
    tail = Polygon(np.array([-0.48, 0, 0]), np.array([-0.92, 0.34, 0]), np.array([-0.92, -0.34, 0]), color="#C2410C", stroke_width=2).set_fill("#FB923C", opacity=1.0)
    fin = Polygon(np.array([-0.10, 0.26, 0]), np.array([0.16, 0.48, 0]), np.array([0.22, 0.22, 0]), color="#C2410C", stroke_width=0).set_fill("#FDBA74", opacity=0.95)
    stripe = Polygon(np.array([-0.08, 0.28, 0]), np.array([0.08, 0.28, 0]), np.array([0.02, -0.28, 0]), np.array([-0.14, -0.28, 0]), color="#FFFFFF", stroke_width=0).set_fill("#FFFFFF", opacity=0.55)
    eye = Dot(np.array([0.32, 0.08, 0]), radius=0.055, color="#0F172A")
    return VGroup(tail, fin, body, stripe, eye).scale(scale)


def make_thermometer(color: str = "#EF4444", scale: float = 1.0) -> Any:
    from manim import Circle, Line, Rectangle, RoundedRectangle, VGroup

    tube = RoundedRectangle(width=0.34, height=1.45, corner_radius=0.17, color="#334155", stroke_width=3).set_fill("#F8FAFC", opacity=0.95).move_to(np.array([0, 0.22, 0]))
    bulb = Circle(radius=0.28, color="#334155", stroke_width=3).set_fill(color, opacity=1.0).move_to(np.array([0, -0.58, 0]))
    mercury = Rectangle(width=0.12, height=0.88, color=color, stroke_width=0).set_fill(color, opacity=1.0).move_to(np.array([0, -0.02, 0]))
    ticks = VGroup(*[Line(np.array([0.17, -0.18 + i * 0.22, 0]), np.array([0.29, -0.18 + i * 0.22, 0]), color="#475569", stroke_width=2.5) for i in range(5)])
    grp = VGroup(tube, mercury, bulb, ticks).scale(scale)
    grp.mercury = mercury
    grp.bulb = bulb
    return grp


def make_magnet(color: str = "#EF4444", scale: float = 1.0) -> Any:
    from manim import Arc, Rectangle, Text, VGroup

    arch = Arc(radius=0.48, start_angle=0, angle=math.pi, color=color, stroke_width=18)
    leg_l = Rectangle(width=0.24, height=0.52, color="#991B1B", stroke_width=0).set_fill(color, opacity=1.0).move_to(np.array([-0.48, -0.26, 0]))
    leg_r = Rectangle(width=0.24, height=0.52, color="#1E3A8A", stroke_width=0).set_fill("#2563EB", opacity=1.0).move_to(np.array([0.48, -0.26, 0]))
    tip_l = Rectangle(width=0.24, height=0.18, color="#64748B", stroke_width=0).set_fill("#CBD5E1", opacity=1.0).move_to(np.array([-0.48, -0.58, 0]))
    tip_r = Rectangle(width=0.24, height=0.18, color="#64748B", stroke_width=0).set_fill("#CBD5E1", opacity=1.0).move_to(np.array([0.48, -0.58, 0]))
    lbl_n = Text("N", font_size=18, color="#FFFFFF", weight="BOLD").move_to(np.array([-0.48, -0.22, 0]))
    lbl_s = Text("S", font_size=18, color="#FFFFFF", weight="BOLD").move_to(np.array([0.48, -0.22, 0]))
    return VGroup(arch, leg_l, leg_r, tip_l, tip_r, lbl_n, lbl_s).scale(scale)


def make_prism(color: str = "#38BDF8", scale: float = 1.0) -> Any:
    from manim import Line, Polygon, VGroup

    tri = Polygon(np.array([-0.78, -0.58, 0]), np.array([0, 0.78, 0]), np.array([0.78, -0.58, 0]), color="#0284C7", stroke_width=4).set_fill("#BAE6FD", opacity=0.45)
    glint = Line(np.array([-0.40, -0.18, 0]), np.array([-0.08, 0.42, 0]), color="#FFFFFF", stroke_width=4).set_opacity(0.75)
    beam_in = Line(np.array([-1.35, -0.05, 0]), np.array([-0.34, 0.14, 0]), color="#94A3B8", stroke_width=4)
    rainbow_colors = ["#EF4444", "#F97316", "#FACC15", "#22C55E", "#3B82F6", "#8B5CF6"]
    beams = VGroup(*[Line(np.array([0.34, 0.12 - i * 0.04, 0]), np.array([1.35, 0.34 - i * 0.16, 0]), color=c, stroke_width=3.5) for i, c in enumerate(rainbow_colors)])
    grp = VGroup(beam_in, tri, glint, beams).scale(scale)
    grp.beams = beams
    return grp


def make_gear(color: str = "#64748B", scale: float = 1.0) -> Any:
    from manim import Circle, RoundedRectangle, VGroup

    teeth = VGroup()
    for i in range(8):
        ang = i * (2 * math.pi / 8)
        t = RoundedRectangle(width=0.24, height=0.28, corner_radius=0.04, color="#334155", stroke_width=1.5).set_fill(color, opacity=1.0)
        t.move_to(np.array([math.cos(ang) * 0.56, math.sin(ang) * 0.56, 0])).rotate(ang)
        teeth.add(t)
    ring = Circle(radius=0.48, color="#334155", stroke_width=3).set_fill(color, opacity=1.0)
    hole = Circle(radius=0.18, color="#334155", stroke_width=3).set_fill("#F8FAFC", opacity=1.0)
    return VGroup(teeth, ring, hole).scale(scale)


def make_pendulum(color: str = "#2563EB", scale: float = 1.0) -> Any:
    from manim import Circle, Dot, Line, Rectangle, VGroup

    pivot_bar = Rectangle(width=0.95, height=0.14, color="#334155", stroke_width=0).set_fill("#475569", opacity=1.0).move_to(np.array([0, 0.85, 0]))
    rod = Line(np.array([0, 0.78, 0]), np.array([0, -0.52, 0]), color="#334155", stroke_width=4.5)
    bob = Circle(radius=0.24, color="#1E3A8A", stroke_width=3).set_fill(color, opacity=1.0).move_to(np.array([0, -0.58, 0]))
    shine = Circle(radius=0.07, color="#DBEAFE", stroke_width=0).set_fill("#DBEAFE", opacity=0.75).move_to(np.array([-0.08, -0.50, 0]))
    pin = Dot(np.array([0, 0.78, 0]), radius=0.06, color="#F59E0B")
    arm = VGroup(rod, bob, shine)
    grp = VGroup(pivot_bar, arm, pin).scale(scale)
    grp.arm = arm
    grp.pivot_point = pin.get_center()
    return grp


def make_beaker(color: str = "#22C55E", scale: float = 1.0) -> Any:
    from manim import Circle, Line, Polygon, RoundedRectangle, VGroup

    glass = Polygon(
        np.array([-0.46, 0.62, 0]),
        np.array([-0.46, -0.56, 0]),
        np.array([0.46, -0.56, 0]),
        np.array([0.46, 0.62, 0]),
        color="#0284C7",
        stroke_width=3.5,
    ).set_fill("#E0F2FE", opacity=0.45)
    liquid = RoundedRectangle(width=0.84, height=0.60, corner_radius=0.05, color=color, stroke_width=0).set_fill(color, opacity=0.82).move_to(np.array([0, -0.22, 0]))
    rim = Line(np.array([-0.54, 0.62, 0]), np.array([0.54, 0.62, 0]), color="#0284C7", stroke_width=5)
    bubbles = VGroup(
        Circle(radius=0.06, color="#FFFFFF", stroke_width=1.5).set_fill("#FFFFFF", opacity=0.5).move_to(np.array([-0.14, 0.02, 0])),
        Circle(radius=0.045, color="#FFFFFF", stroke_width=1.5).set_fill("#FFFFFF", opacity=0.5).move_to(np.array([0.16, -0.08, 0])),
    )
    ticks = VGroup(*[Line(np.array([-0.42, -0.24 + i * 0.22, 0]), np.array([-0.24, -0.24 + i * 0.22, 0]), color="#475569", stroke_width=2) for i in range(4)])
    return VGroup(glass, liquid, bubbles, rim, ticks).scale(scale)


EXTENDED_BUILDER_MAP: dict[str, Any] = {
    "clock": make_clock,
    "coin": make_coin,
    "bottle": make_bottle,
    "chair": make_chair,
    "ruler": make_ruler,
    "balance_scale": make_balance_scale,
    "umbrella": make_umbrella,
    "school": make_school,
    "phone": make_phone,
    "laptop": make_laptop,
    "rocket": make_rocket,
    "airplane": make_airplane,
    "train": make_train,
    "boat": make_boat,
    "traffic_light": make_traffic_light,
    "mountain": make_mountain,
    "water_drop": make_water_drop,
    "flower": make_flower,
    "leaf": make_leaf,
    "bird": make_bird,
    "fish": make_fish,
    "thermometer": make_thermometer,
    "magnet": make_magnet,
    "prism": make_prism,
    "gear": make_gear,
    "pendulum": make_pendulum,
    "beaker": make_beaker,
}
