"""Procedural illustrated Manim VGroup builders expanding engine.objects.library.

Zero external AI dependencies. Reuses existing library builders without duplication
and provides crisp bright-illustrated vector drawings for characters, food, vehicles,
everyday, mathematics, engineering, nature, and science objects.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from engine.object_registry.extended_builders import EXTENDED_BUILDER_MAP
from engine.objects.library import (
    make_apple,
    make_ball,
    make_banana,
    make_book,
    make_box,
    make_car,
    make_cloud,
    make_house,
    make_human,
    make_mango,
    make_orange,
    make_sun,
)


def _build_car_mobject(color: str = "#2563EB", scale: float = 1.0) -> Any:
    car, rear_wheel, front_wheel = make_car(color=color, scale=scale)
    car.rear_wheel = rear_wheel
    car.front_wheel = front_wheel
    return car


def _build_human_mobject(color: str = "#1E293B", scale: float = 1.0) -> Any:
    parts = make_human(color=color, scale=scale)
    grp = parts["group"]
    grp.parts = parts
    return grp


def _make_person(shirt_color: str = "#2563EB", hair_color: str = "#451A03", skirt: bool = False, scale: float = 1.0) -> Any:
    from manim import Arc, Circle, Line, Polygon, RoundedRectangle, VGroup

    hair = Circle(radius=0.28, color=hair_color, stroke_width=0).set_fill(hair_color, opacity=1.0).move_to(np.array([0, 1.01, 0]))
    head = Circle(radius=0.26, color="#92400E", stroke_width=2.2).set_fill("#FDE68A", opacity=1.0).move_to(np.array([0, 0.92, 0]))
    eye_l = Circle(radius=0.03, color="#0F172A", stroke_width=0).set_fill("#0F172A", opacity=1.0).move_to(np.array([-0.08, 0.93, 0]))
    eye_r = Circle(radius=0.03, color="#0F172A", stroke_width=0).set_fill("#0F172A", opacity=1.0).move_to(np.array([0.08, 0.93, 0]))
    smile = Arc(radius=0.08, start_angle=-2.5, angle=1.8, color="#78350F", stroke_width=2.0).move_to(np.array([0, 0.83, 0]))
    if skirt:
        torso = Polygon(
            np.array([-0.22, 0.62, 0]),
            np.array([0.22, 0.62, 0]),
            np.array([0.38, -0.02, 0]),
            np.array([-0.38, -0.02, 0]),
            color="#9D174D",
            stroke_width=2.2,
        ).set_fill(shirt_color, opacity=1.0)
    else:
        torso = RoundedRectangle(width=0.48, height=0.64, corner_radius=0.11, color="#1E293B", stroke_width=2.0).set_fill(shirt_color, opacity=1.0).move_to(np.array([0, 0.30, 0]))
    arm_l = Line(np.array([-0.24, 0.56, 0]), np.array([-0.44, 0.12, 0]), color="#F59E0B", stroke_width=6)
    arm_r = Line(np.array([0.24, 0.56, 0]), np.array([0.44, 0.12, 0]), color="#F59E0B", stroke_width=6)
    leg_l = Line(np.array([-0.12, 0.0, 0]), np.array([-0.15, -0.52, 0]), color="#334155", stroke_width=7.5)
    leg_r = Line(np.array([0.12, 0.0, 0]), np.array([0.15, -0.52, 0]), color="#334155", stroke_width=7.5)
    return VGroup(leg_l, leg_r, arm_l, arm_r, torso, hair, head, eye_l, eye_r, smile).scale(scale)


def make_boy(color: str = "#2563EB", scale: float = 0.85) -> Any:
    return _make_person(shirt_color=color, hair_color="#1E293B", skirt=False, scale=scale)


def make_girl(color: str = "#EC4899", scale: float = 0.85) -> Any:
    return _make_person(shirt_color=color, hair_color="#78350F", skirt=True, scale=scale)


def make_child(color: str = "#16A34A", scale: float = 0.72) -> Any:
    return _make_person(shirt_color=color, hair_color="#451A03", skirt=False, scale=scale)


def make_teacher(color: str = "#7C3AED", scale: float = 1.05) -> Any:
    from manim import Line, VGroup

    person = _make_person(shirt_color=color, hair_color="#334155", skirt=False, scale=scale)
    pointer = Line(np.array([0.42 * scale, 0.14 * scale, 0]), np.array([0.98 * scale, 0.80 * scale, 0]), color="#D97706", stroke_width=4.5)
    return VGroup(person, pointer)


def make_student(color: str = "#0284C7", scale: float = 0.8) -> Any:
    return _make_person(shirt_color=color, hair_color="#451A03", skirt=False, scale=scale)


def make_pizza(color: str = "#FACC15", scale: float = 1.0) -> Any:
    from manim import Circle, Dot, Line, VGroup

    crust = Circle(radius=0.88, color="#B45309", stroke_width=14).set_fill(color, opacity=1.0)
    cut1 = Line(np.array([-0.82, 0, 0]), np.array([0.82, 0, 0]), color="#D97706", stroke_width=2.5)
    cut2 = Line(np.array([0, -0.82, 0]), np.array([0, 0.82, 0]), color="#D97706", stroke_width=2.5)
    peps = VGroup(
        Dot(np.array([-0.32, 0.30, 0]), radius=0.10, color="#DC2626"),
        Dot(np.array([0.34, 0.24, 0]), radius=0.10, color="#DC2626"),
        Dot(np.array([-0.24, -0.34, 0]), radius=0.10, color="#DC2626"),
        Dot(np.array([0.30, -0.28, 0]), radius=0.10, color="#DC2626"),
    )
    herbs = VGroup(
        Dot(np.array([-0.14, 0.48, 0]), radius=0.04, color="#16A34A"),
        Dot(np.array([0.46, -0.04, 0]), radius=0.04, color="#16A34A"),
        Dot(np.array([-0.46, -0.10, 0]), radius=0.04, color="#16A34A"),
    )
    return VGroup(crust, cut1, cut2, peps, herbs).scale(scale)


def make_cake(color: str = "#F472B6", scale: float = 1.0) -> Any:
    from manim import Circle, Line, Polygon, RoundedRectangle, VGroup

    plate = RoundedRectangle(width=1.42, height=0.14, corner_radius=0.05, color="#94A3B8", stroke_width=1.5).set_fill("#E2E8F0", opacity=1.0).move_to(np.array([0, -0.38, 0]))
    tier = RoundedRectangle(width=1.18, height=0.68, corner_radius=0.10, color="#BE185D", stroke_width=2.5).set_fill(color, opacity=1.0)
    icing = RoundedRectangle(width=1.22, height=0.22, corner_radius=0.10, color="#FBCFE8", stroke_width=0).set_fill("#FFF1F2", opacity=1.0).move_to(np.array([0, 0.24, 0]))
    cherry = Circle(radius=0.08, color="#991B1B", stroke_width=1).set_fill("#EF4444", opacity=1.0).move_to(np.array([-0.34, 0.36, 0]))
    cherry2 = Circle(radius=0.08, color="#991B1B", stroke_width=1).set_fill("#EF4444", opacity=1.0).move_to(np.array([0.34, 0.36, 0]))
    candle = Line(np.array([0, 0.34, 0]), np.array([0, 0.68, 0]), color="#38BDF8", stroke_width=6)
    flame = Polygon(np.array([-0.08, 0.72, 0]), np.array([0, 0.94, 0]), np.array([0.08, 0.72, 0]), color="#EA580C", stroke_width=0).set_fill("#FACC15", opacity=1.0)
    return VGroup(plate, tier, icing, cherry, cherry2, candle, flame).scale(scale)


def make_chocolate(color: str = "#78350F", scale: float = 0.85) -> Any:
    from manim import Line, RoundedRectangle, VGroup

    wrap = RoundedRectangle(width=0.68, height=0.44, corner_radius=0.06, color="#451A03", stroke_width=2.2).set_fill(color, opacity=1.0)
    h_line = Line(np.array([-0.31, 0, 0]), np.array([0.31, 0, 0]), color="#451A03", stroke_width=2.4)
    v_line = Line(np.array([0, -0.19, 0]), np.array([0, 0.19, 0]), color="#451A03", stroke_width=2.4)
    shine = Line(np.array([-0.24, 0.12, 0]), np.array([-0.06, 0.12, 0]), color="#B45309", stroke_width=3).set_opacity(0.7)
    foil = RoundedRectangle(width=0.22, height=0.44, corner_radius=0.03, color="#B91C1C", stroke_width=1).set_fill("#EF4444", opacity=0.95).move_to(np.array([0.23, 0, 0]))
    return VGroup(wrap, h_line, v_line, shine, foil).scale(scale)


def make_basket(color: str = "#B45309", scale: float = 1.0) -> Any:
    from manim import Arc, Line, Polygon, VGroup

    handle = Arc(radius=0.72, start_angle=0, angle=math.pi, color="#78350F", stroke_width=7).shift(np.array([0, 0.30, 0]))
    body = Polygon(
        np.array([-0.88, 0.36, 0]),
        np.array([0.88, 0.36, 0]),
        np.array([0.62, -0.36, 0]),
        np.array([-0.62, -0.36, 0]),
        color="#78350F",
        stroke_width=3,
    ).set_fill(color, opacity=1.0)
    rim = Line(np.array([-0.92, 0.36, 0]), np.array([0.92, 0.36, 0]), color="#451A03", stroke_width=8)
    weave1 = Line(np.array([-0.74, 0.08, 0]), np.array([0.74, 0.08, 0]), color="#D97706", stroke_width=3)
    weave2 = Line(np.array([-0.68, -0.14, 0]), np.array([0.68, -0.14, 0]), color="#D97706", stroke_width=3)
    return VGroup(handle, body, weave1, weave2, rim).scale(scale)


def make_bicycle(color: str = "#0284C7", scale: float = 1.0) -> Any:
    from manim import Circle, Line, VGroup

    def _bike_wheel(cx: float) -> Any:
        tire = Circle(radius=0.42, color="#0F172A", stroke_width=7).move_to(np.array([cx, -0.25, 0]))
        rim = Circle(radius=0.32, color="#CBD5E1", stroke_width=2.5).move_to(np.array([cx, -0.25, 0]))
        s1 = Line(np.array([cx - 0.30, -0.25, 0]), np.array([cx + 0.30, -0.25, 0]), color="#64748B", stroke_width=2)
        s2 = Line(np.array([cx, -0.55, 0]), np.array([cx, 0.05, 0]), color="#64748B", stroke_width=2)
        return VGroup(tire, rim, s1, s2)

    w_l = _bike_wheel(-0.85)
    w_r = _bike_wheel(0.85)
    f1 = Line(np.array([-0.85, -0.25, 0]), np.array([-0.15, 0.35, 0]), color=color, stroke_width=6)
    f2 = Line(np.array([-0.15, 0.35, 0]), np.array([0.65, 0.35, 0]), color=color, stroke_width=6)
    f3 = Line(np.array([0.65, 0.35, 0]), np.array([0.85, -0.25, 0]), color=color, stroke_width=6)
    f4 = Line(np.array([-0.15, 0.35, 0]), np.array([0.05, -0.25, 0]), color=color, stroke_width=6)
    f5 = Line(np.array([-0.85, -0.25, 0]), np.array([0.05, -0.25, 0]), color=color, stroke_width=6)
    f6 = Line(np.array([0.05, -0.25, 0]), np.array([0.65, 0.35, 0]), color=color, stroke_width=6)
    seat = Line(np.array([-0.34, 0.44, 0]), np.array([0.04, 0.44, 0]), color="#0F172A", stroke_width=7)
    handle = Line(np.array([0.52, 0.48, 0]), np.array([0.82, 0.48, 0]), color="#0F172A", stroke_width=7)
    grp = VGroup(w_l, w_r, f1, f2, f3, f4, f5, f6, seat, handle).scale(scale)
    grp.rear_wheel = w_l
    grp.front_wheel = w_r
    return grp


def make_bus(color: str = "#FACC15", scale: float = 1.0) -> Any:
    from manim import Circle, Line, Rectangle, RoundedRectangle, VGroup

    body = RoundedRectangle(width=3.68, height=1.40, corner_radius=0.16, color="#B45309", stroke_width=3).set_fill(color, opacity=1.0)
    stripe = Rectangle(width=3.64, height=0.16, color="#0F172A", stroke_width=0).set_fill("#1E293B", opacity=0.92).move_to(np.array([0, -0.18, 0]))
    windows = VGroup(*[
        RoundedRectangle(width=0.58, height=0.46, corner_radius=0.05, color="#0284C7", stroke_width=2).set_fill("#BAE6FD", opacity=1.0).move_to(np.array([-1.25 + i * 0.72, 0.24, 0]))
        for i in range(4)
    ])
    headlight = Circle(radius=0.09, color="#F59E0B", stroke_width=1.5).set_fill("#FEF08A", opacity=1.0).move_to(np.array([1.76, -0.36, 0]))
    w1_tire = Circle(radius=0.31, color="#0F172A", stroke_width=9).set_fill("#475569", opacity=1.0).move_to(np.array([-1.1, -0.70, 0]))
    w1_spoke = Line(np.array([-1.28, -0.70, 0]), np.array([-0.92, -0.70, 0]), color="#E2E8F0", stroke_width=2.5)
    w2_tire = Circle(radius=0.31, color="#0F172A", stroke_width=9).set_fill("#475569", opacity=1.0).move_to(np.array([1.1, -0.70, 0]))
    w2_spoke = Line(np.array([0.92, -0.70, 0]), np.array([1.28, -0.70, 0]), color="#E2E8F0", stroke_width=2.5)
    rw = VGroup(w1_tire, w1_spoke)
    fw = VGroup(w2_tire, w2_spoke)
    grp = VGroup(body, stripe, windows, headlight, rw, fw).scale(scale)
    grp.rear_wheel = rw
    grp.front_wheel = fw
    return grp


def make_tree(color: str = "#22C55E", scale: float = 1.0) -> Any:
    from manim import Circle, Rectangle, VGroup

    trunk = Rectangle(width=0.34, height=1.10, color="#78350F", stroke_width=2.2).set_fill("#92400E", opacity=1.0).move_to(np.array([0, -0.45, 0]))
    c1 = Circle(radius=0.54, color="#15803D", stroke_width=2).set_fill(color, opacity=1.0).move_to(np.array([-0.34, 0.34, 0]))
    c2 = Circle(radius=0.64, color="#15803D", stroke_width=2).set_fill("#16A34A", opacity=1.0).move_to(np.array([0, 0.56, 0]))
    c3 = Circle(radius=0.52, color="#15803D", stroke_width=2).set_fill(color, opacity=1.0).move_to(np.array([0.36, 0.30, 0]))
    hi = Circle(radius=0.20, color="#86EFAC", stroke_width=0).set_fill("#86EFAC", opacity=0.45).move_to(np.array([-0.14, 0.72, 0]))
    return VGroup(trunk, c1, c2, c3, hi).scale(scale)


def make_desk(color: str = "#D97706", scale: float = 1.0) -> Any:
    from manim import Line, Rectangle, VGroup

    top = Rectangle(width=1.45, height=0.18, color="#78350F", stroke_width=2.5).set_fill(color, opacity=1.0).move_to(np.array([0, 0.25, 0]))
    drawer = Rectangle(width=0.72, height=0.22, color="#78350F", stroke_width=2).set_fill("#F59E0B", opacity=1.0).move_to(np.array([0.28, 0.06, 0]))
    leg_l = Line(np.array([-0.58, 0.16, 0]), np.array([-0.58, -0.48, 0]), color="#475569", stroke_width=6)
    leg_r = Line(np.array([0.58, 0.16, 0]), np.array([0.58, -0.48, 0]), color="#475569", stroke_width=6)
    return VGroup(leg_l, leg_r, drawer, top).scale(scale)


def make_keyboard(color: str = "#334155", scale: float = 1.0) -> Any:
    from manim import RoundedRectangle, Square, VGroup

    base = RoundedRectangle(width=1.84, height=0.68, corner_radius=0.10, color="#1E293B", stroke_width=2.5).set_fill(color, opacity=1.0)
    keys = VGroup(*[
        Square(side_length=0.17, color="#1E293B", stroke_width=1).set_fill("#E2E8F0", opacity=0.95).move_to(np.array([-0.66 + (i % 6) * 0.26, 0.12 - (i // 6) * 0.24, 0]))
        for i in range(12)
    ])
    return VGroup(base, keys).scale(scale)


def make_cpu(color: str = "#4F46E5", scale: float = 1.0) -> Any:
    from manim import Line, RoundedRectangle, Text, VGroup

    pins = VGroup()
    for i in range(4):
        off = -0.36 + i * 0.24
        pins.add(Line(np.array([off, 0.66, 0]), np.array([off, 0.84, 0]), color="#F59E0B", stroke_width=5))
        pins.add(Line(np.array([off, -0.66, 0]), np.array([off, -0.84, 0]), color="#F59E0B", stroke_width=5))
        pins.add(Line(np.array([-0.66, off, 0]), np.array([-0.84, off, 0]), color="#F59E0B", stroke_width=5))
        pins.add(Line(np.array([0.66, off, 0]), np.array([0.84, off, 0]), color="#F59E0B", stroke_width=5))
    chip = RoundedRectangle(width=1.32, height=1.32, corner_radius=0.14, color="#312E81", stroke_width=3.5).set_fill(color, opacity=1.0)
    inner = RoundedRectangle(width=0.96, height=0.96, corner_radius=0.08, color="#A5B4FC", stroke_width=2).set_fill("#6366F1", opacity=1.0)
    lbl = Text("CPU", font_size=26, color="#FFFFFF", weight="BOLD").move_to(chip.get_center())
    return VGroup(pins, chip, inner, lbl).scale(scale)


def make_monitor(color: str = "#1E293B", scale: float = 1.0) -> Any:
    from manim import Line, Rectangle, RoundedRectangle, VGroup

    bezel = RoundedRectangle(width=1.96, height=1.30, corner_radius=0.12, color="#0F172A", stroke_width=3).set_fill(color, opacity=1.0)
    screen = RoundedRectangle(width=1.74, height=1.06, corner_radius=0.06, color="#0284C7", stroke_width=1.5).set_fill("#BAE6FD", opacity=0.95)
    stand = Line(np.array([0, -0.65, 0]), np.array([0, -0.96, 0]), color="#475569", stroke_width=8)
    foot = RoundedRectangle(width=0.82, height=0.12, corner_radius=0.04, color="#334155", stroke_width=1.5).set_fill("#64748B", opacity=1.0).move_to(np.array([0, -0.98, 0]))
    return VGroup(stand, foot, bezel, screen).scale(scale)


def make_die(value: int = 5, scale: float = 1.0) -> Any:
    from manim import Dot, RoundedRectangle, VGroup

    face = RoundedRectangle(width=0.96, height=0.96, corner_radius=0.16, color="#334155", stroke_width=3.2).set_fill("#FFFFFF", opacity=1.0)
    pip_coords = {
        1: [(0, 0)],
        2: [(-0.22, 0.22), (0.22, -0.22)],
        3: [(-0.22, 0.22), (0, 0), (0.22, -0.22)],
        4: [(-0.22, 0.22), (0.22, 0.22), (-0.22, -0.22), (0.22, -0.22)],
        5: [(-0.22, 0.22), (0.22, 0.22), (0, 0), (-0.22, -0.22), (0.22, -0.22)],
        6: [(-0.22, 0.24), (0.22, 0.24), (-0.22, 0), (0.22, 0), (-0.22, -0.24), (0.22, -0.24)],
    }
    pips = VGroup(*[Dot(np.array([x, y, 0]), radius=0.08, color="#0F172A") for x, y in pip_coords.get(value, pip_coords[5])])
    return VGroup(face, pips).scale(scale)


def make_planet(color: str = "#2563EB", radius: float = 0.38, scale: float = 1.0) -> Any:
    from manim import Arc, Circle, Ellipse, VGroup

    body = Circle(radius=radius, color="#0F172A", stroke_width=2).set_fill(color, opacity=1.0)
    ring = Ellipse(width=radius * 2.8, height=radius * 0.65, color="#FDE68A", stroke_width=3.5).rotate(-0.25)
    shine = Arc(radius=radius * 0.70, start_angle=1.4, angle=1.0, color="#FFFFFF", stroke_width=3.5).set_opacity(0.45)
    return VGroup(ring, body, shine).scale(scale)


def make_earth(scale: float = 1.0) -> Any:
    from manim import Circle, Ellipse, VGroup

    ocean = Circle(radius=0.46, color="#0369A1", stroke_width=2.5).set_fill("#0EA5E9", opacity=1.0)
    land1 = Ellipse(width=0.34, height=0.22, color="#16A34A", stroke_width=0).set_fill("#22C55E", opacity=1.0).move_to(np.array([-0.14, 0.14, 0]))
    land2 = Ellipse(width=0.28, height=0.26, color="#16A34A", stroke_width=0).set_fill("#22C55E", opacity=1.0).move_to(np.array([0.16, -0.10, 0]))
    return VGroup(ocean, land1, land2).scale(scale)


def make_moon(scale: float = 1.0) -> Any:
    from manim import Circle, VGroup

    body = Circle(radius=0.26, color="#94A3B8", stroke_width=2).set_fill("#E2E8F0", opacity=1.0)
    c1 = Circle(radius=0.06, color="#94A3B8", stroke_width=0).set_fill("#CBD5E1", opacity=1.0).move_to(np.array([-0.08, 0.06, 0]))
    c2 = Circle(radius=0.045, color="#94A3B8", stroke_width=0).set_fill("#CBD5E1", opacity=1.0).move_to(np.array([0.09, -0.05, 0]))
    return VGroup(body, c1, c2).scale(scale)


def make_atom(color: str = "#0284C7", scale: float = 1.0) -> Any:
    from manim import Circle, Dot, Ellipse, VGroup

    nucleus = Circle(radius=0.20, color="#991B1B", stroke_width=2).set_fill("#EF4444", opacity=1.0)
    o1 = Ellipse(width=1.48, height=0.52, color=color, stroke_width=2.8).rotate(0.5)
    o2 = Ellipse(width=1.48, height=0.52, color=color, stroke_width=2.8).rotate(-0.5)
    e1 = Dot(np.array([0.58, 0.30, 0]), radius=0.075, color="#F59E0B")
    e2 = Dot(np.array([-0.58, 0.30, 0]), radius=0.075, color="#F59E0B")
    return VGroup(o1, o2, nucleus, e1, e2).scale(scale)


def make_battery(color: str = "#16A34A", scale: float = 1.0) -> Any:
    from manim import Rectangle, RoundedRectangle, Text, VGroup

    body = RoundedRectangle(width=1.06, height=0.60, corner_radius=0.09, color="#14532D", stroke_width=2.8).set_fill(color, opacity=1.0)
    tip = Rectangle(width=0.14, height=0.28, color="#475569", stroke_width=1.5).set_fill("#94A3B8", opacity=1.0).move_to(np.array([0.58, 0, 0]))
    charge = RoundedRectangle(width=0.48, height=0.42, corner_radius=0.04, color="#86EFAC", stroke_width=0).set_fill("#4ADE80", opacity=0.95).move_to(np.array([-0.18, 0, 0]))
    sym = Text("+", font_size=26, color="#FFFFFF", weight="BOLD").move_to(np.array([0.28, 0, 0]))
    return VGroup(body, charge, tip, sym).scale(scale)


def make_bulb(color: str = "#FACC15", scale: float = 1.0) -> Any:
    from manim import Circle, Line, RoundedRectangle, VGroup

    glow = Circle(radius=0.54, color="#FEF08A", stroke_width=0).set_fill("#FEF08A", opacity=0.45)
    glass = Circle(radius=0.39, color="#D97706", stroke_width=2.8).set_fill(color, opacity=0.96)
    filament = Line(np.array([-0.10, -0.08, 0]), np.array([0.10, -0.08, 0]), color="#B45309", stroke_width=3)
    base = RoundedRectangle(width=0.34, height=0.28, corner_radius=0.05, color="#334155", stroke_width=2).set_fill("#64748B", opacity=1.0).move_to(np.array([0, -0.46, 0]))
    return VGroup(glow, glass, filament, base).scale(scale)


def make_shape(shape_kind: str, color: str = "#2563EB", scale: float = 1.0) -> Any:
    from manim import Circle, Rectangle, Square, Triangle

    if shape_kind == "square":
        return Square(side_length=1.42 * scale, color=color, stroke_width=4.5).set_fill(color, opacity=0.28)
    if shape_kind == "rectangle":
        return Rectangle(width=2.04 * scale, height=1.22 * scale, color=color, stroke_width=4.5).set_fill(color, opacity=0.28)
    if shape_kind == "triangle":
        return Triangle(color=color, stroke_width=4.5).set_fill(color, opacity=0.28).scale(1.12 * scale)
    return Circle(radius=0.82 * scale, color=color, stroke_width=4.5).set_fill(color, opacity=0.28)


BUILDER_MAP: dict[str, Any] = {
    "apple": make_apple,
    "banana": make_banana,
    "orange": make_orange,
    "mango": make_mango,
    "pizza": make_pizza,
    "cake": make_cake,
    "chocolate": make_chocolate,
    "basket": make_basket,
    "ball": make_ball,
    "box": make_box,
    "book": make_book,
    "car": _build_car_mobject,
    "bus": make_bus,
    "bicycle": make_bicycle,
    "boy": make_boy,
    "girl": make_girl,
    "child": make_child,
    "teacher": make_teacher,
    "student": make_student,
    "human": _build_human_mobject,
    "house": make_house,
    "tree": make_tree,
    "desk": make_desk,
    "keyboard": make_keyboard,
    "cpu": make_cpu,
    "monitor": make_monitor,
    "die": make_die,
    "sun": make_sun,
    "cloud": make_cloud,
    "planet": make_planet,
    "earth": make_earth,
    "moon": make_moon,
    "atom": make_atom,
    "battery": make_battery,
    "bulb": make_bulb,
    "circle": lambda **kw: make_shape("circle", **kw),
    "square": lambda **kw: make_shape("square", **kw),
    "rectangle": lambda **kw: make_shape("rectangle", **kw),
    "triangle": lambda **kw: make_shape("triangle", **kw),
    **EXTENDED_BUILDER_MAP,
}
