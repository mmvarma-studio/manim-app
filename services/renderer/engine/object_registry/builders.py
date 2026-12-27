"""Procedural Manim VGroup builders expanding engine.objects.library.

Zero external AI dependencies. Reuses existing library builders without duplication
and provides crisp vector drawings for characters, food, vehicles, everyday,
mathematics, and science objects.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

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


def _make_person(shirt_color: str = "#3B82F6", hair_color: str = "#451A03", skirt: bool = False, scale: float = 1.0) -> Any:
    from manim import Circle, Line, Polygon, RoundedRectangle, VGroup

    head = Circle(radius=0.26, color="#FDE68A", stroke_width=2).set_fill("#FDE68A", opacity=1.0).move_to(np.array([0, 0.92, 0]))
    hair = Circle(radius=0.27, color=hair_color, stroke_width=0).set_fill(hair_color, opacity=0.95).move_to(np.array([0, 1.0, 0]))
    eye_l = Circle(radius=0.03, color="#0F172A").set_fill("#0F172A", opacity=1.0).move_to(np.array([-0.08, 0.92, 0]))
    eye_r = Circle(radius=0.03, color="#0F172A").set_fill("#0F172A", opacity=1.0).move_to(np.array([0.08, 0.92, 0]))
    if skirt:
        torso = Polygon(
            np.array([-0.22, 0.62, 0]),
            np.array([0.22, 0.62, 0]),
            np.array([0.34, 0.0, 0]),
            np.array([-0.34, 0.0, 0]),
            color=shirt_color,
            stroke_width=2,
        ).set_fill(shirt_color, opacity=0.95)
    else:
        torso = RoundedRectangle(width=0.46, height=0.62, corner_radius=0.1, color=shirt_color, stroke_width=2).set_fill(shirt_color, opacity=0.95).move_to(np.array([0, 0.31, 0]))
    arm_l = Line(np.array([-0.23, 0.56, 0]), np.array([-0.42, 0.14, 0]), color="#FDE68A", stroke_width=6)
    arm_r = Line(np.array([0.23, 0.56, 0]), np.array([0.42, 0.14, 0]), color="#FDE68A", stroke_width=6)
    leg_l = Line(np.array([-0.12, 0.0, 0]), np.array([-0.15, -0.52, 0]), color="#334155", stroke_width=7)
    leg_r = Line(np.array([0.12, 0.0, 0]), np.array([0.15, -0.52, 0]), color="#334155", stroke_width=7)
    return VGroup(hair, head, eye_l, eye_r, torso, arm_l, arm_r, leg_l, leg_r).scale(scale)


def make_boy(color: str = "#3B82F6", scale: float = 0.85) -> Any:
    return _make_person(shirt_color=color, hair_color="#1E293B", skirt=False, scale=scale)


def make_girl(color: str = "#EC4899", scale: float = 0.85) -> Any:
    return _make_person(shirt_color=color, hair_color="#78350F", skirt=True, scale=scale)


def make_child(color: str = "#22C55E", scale: float = 0.72) -> Any:
    return _make_person(shirt_color=color, hair_color="#451A03", skirt=False, scale=scale)


def make_teacher(color: str = "#7C3AED", scale: float = 1.05) -> Any:
    from manim import Line, VGroup

    person = _make_person(shirt_color=color, hair_color="#334155", skirt=False, scale=scale)
    pointer = Line(np.array([0.42 * scale, 0.14 * scale, 0]), np.array([0.95 * scale, 0.78 * scale, 0]), color="#EAB308", stroke_width=4)
    return VGroup(person, pointer)


def make_student(color: str = "#38BDF8", scale: float = 0.8) -> Any:
    return _make_person(shirt_color=color, hair_color="#451A03", skirt=False, scale=scale)


def make_pizza(color: str = "#F59E0B", scale: float = 1.0) -> Any:
    from manim import Circle, Dot, VGroup

    crust = Circle(radius=0.85, color="#D97706", stroke_width=10).set_fill(color, opacity=0.92)
    pep1 = Dot(np.array([-0.28, 0.25, 0]), radius=0.09, color="#DC2626")
    pep2 = Dot(np.array([0.3, 0.2, 0]), radius=0.09, color="#DC2626")
    pep3 = Dot(np.array([-0.2, -0.32, 0]), radius=0.09, color="#DC2626")
    pep4 = Dot(np.array([0.28, -0.25, 0]), radius=0.09, color="#DC2626")
    return VGroup(crust, pep1, pep2, pep3, pep4).scale(scale)


def make_cake(color: str = "#F472B6", scale: float = 1.0) -> Any:
    from manim import Line, RoundedRectangle, Triangle, VGroup

    tier = RoundedRectangle(width=1.1, height=0.65, corner_radius=0.08, color="#FBCFE8", stroke_width=3).set_fill(color, opacity=0.92)
    candle = Line(np.array([0, 0.32, 0]), np.array([0, 0.62, 0]), color="#F8FAFC", stroke_width=5)
    flame = Triangle(color="#FACC15").set_fill("#FACC15", opacity=1.0).scale(0.1).move_to(np.array([0, 0.72, 0]))
    return VGroup(tier, candle, flame).scale(scale)


def make_chocolate(color: str = "#78350F", scale: float = 0.85) -> Any:
    from manim import Line, RoundedRectangle, VGroup

    bar = RoundedRectangle(width=0.62, height=0.4, corner_radius=0.05, color="#92400E", stroke_width=2).set_fill(color, opacity=0.95)
    h_line = Line(np.array([-0.29, 0, 0]), np.array([0.29, 0, 0]), color="#451A03", stroke_width=2)
    v_line = Line(np.array([0, -0.18, 0]), np.array([0, 0.18, 0]), color="#451A03", stroke_width=2)
    return VGroup(bar, h_line, v_line).scale(scale)


def make_basket(color: str = "#B45309", scale: float = 1.0) -> Any:
    from manim import Arc, Polygon, VGroup

    body = Polygon(
        np.array([-0.85, 0.35, 0]),
        np.array([0.85, 0.35, 0]),
        np.array([0.62, -0.35, 0]),
        np.array([-0.62, -0.35, 0]),
        color="#78350F",
        stroke_width=3,
    ).set_fill(color, opacity=0.88)
    handle = Arc(radius=0.72, start_angle=0, angle=math.pi, color="#92400E", stroke_width=5).shift(np.array([0, 0.3, 0]))
    return VGroup(handle, body).scale(scale)


def make_bicycle(color: str = "#06B6D4", scale: float = 1.0) -> Any:
    from manim import Circle, Line, VGroup

    w_l = Circle(radius=0.42, color="#CBD5E1", stroke_width=6).move_to(np.array([-0.85, -0.25, 0]))
    w_r = Circle(radius=0.42, color="#CBD5E1", stroke_width=6).move_to(np.array([0.85, -0.25, 0]))
    f1 = Line(np.array([-0.85, -0.25, 0]), np.array([-0.15, 0.35, 0]), color=color, stroke_width=5)
    f2 = Line(np.array([-0.15, 0.35, 0]), np.array([0.65, 0.35, 0]), color=color, stroke_width=5)
    f3 = Line(np.array([0.65, 0.35, 0]), np.array([0.85, -0.25, 0]), color=color, stroke_width=5)
    f4 = Line(np.array([-0.15, 0.35, 0]), np.array([0.05, -0.25, 0]), color=color, stroke_width=5)
    f5 = Line(np.array([-0.85, -0.25, 0]), np.array([0.05, -0.25, 0]), color=color, stroke_width=5)
    f6 = Line(np.array([0.05, -0.25, 0]), np.array([0.65, 0.35, 0]), color=color, stroke_width=5)
    seat = Line(np.array([-0.32, 0.42, 0]), np.array([0.02, 0.42, 0]), color="#F8FAFC", stroke_width=6)
    handle = Line(np.array([0.52, 0.48, 0]), np.array([0.82, 0.48, 0]), color="#F8FAFC", stroke_width=6)
    return VGroup(w_l, w_r, f1, f2, f3, f4, f5, f6, seat, handle).scale(scale)


def make_bus(color: str = "#EAB308", scale: float = 1.0) -> Any:
    from manim import Circle, Rectangle, RoundedRectangle, VGroup

    body = RoundedRectangle(width=3.6, height=1.35, corner_radius=0.14, color="#CA8A04", stroke_width=3).set_fill(color, opacity=0.95)
    windows = VGroup(*[
        Rectangle(width=0.58, height=0.45, color="#BAE6FD", stroke_width=2).set_fill("#BAE6FD", opacity=0.85).move_to(np.array([-1.25 + i * 0.72, 0.22, 0]))
        for i in range(4)
    ])
    w1 = Circle(radius=0.3, color="#0F172A", stroke_width=8).set_fill("#334155", opacity=1.0).move_to(np.array([-1.1, -0.68, 0]))
    w2 = Circle(radius=0.3, color="#0F172A", stroke_width=8).set_fill("#334155", opacity=1.0).move_to(np.array([1.1, -0.68, 0]))
    return VGroup(body, windows, w1, w2).scale(scale)


def make_tree(color: str = "#22C55E", scale: float = 1.0) -> Any:
    from manim import Circle, Rectangle, VGroup

    trunk = Rectangle(width=0.32, height=1.05, color="#78350F", stroke_width=2).set_fill("#92400E", opacity=0.95).move_to(np.array([0, -0.42, 0]))
    c1 = Circle(radius=0.52, color=color, stroke_width=0).set_fill(color, opacity=0.92).move_to(np.array([-0.32, 0.35, 0]))
    c2 = Circle(radius=0.62, color=color, stroke_width=0).set_fill("#16A34A", opacity=0.95).move_to(np.array([0, 0.55, 0]))
    c3 = Circle(radius=0.5, color=color, stroke_width=0).set_fill(color, opacity=0.92).move_to(np.array([0.34, 0.32, 0]))
    return VGroup(trunk, c1, c2, c3).scale(scale)


def make_desk(color: str = "#B45309", scale: float = 1.0) -> Any:
    from manim import Line, Rectangle, VGroup

    top = Rectangle(width=1.4, height=0.16, color="#78350F", stroke_width=2).set_fill(color, opacity=0.95).move_to(np.array([0, 0.25, 0]))
    leg_l = Line(np.array([-0.55, 0.17, 0]), np.array([-0.55, -0.45, 0]), color="#64748B", stroke_width=5)
    leg_r = Line(np.array([0.55, 0.17, 0]), np.array([0.55, -0.45, 0]), color="#64748B", stroke_width=5)
    return VGroup(top, leg_l, leg_r).scale(scale)


def make_keyboard(color: str = "#334155", scale: float = 1.0) -> Any:
    from manim import RoundedRectangle, Square, VGroup

    base = RoundedRectangle(width=1.8, height=0.65, corner_radius=0.08, color="#64748B", stroke_width=2).set_fill(color, opacity=0.95)
    keys = VGroup(*[
        Square(side_length=0.16, color="#475569", stroke_width=1).set_fill("#94A3B8", opacity=0.9).move_to(np.array([-0.65 + (i % 6) * 0.26, 0.12 - (i // 6) * 0.24, 0]))
        for i in range(12)
    ])
    return VGroup(base, keys).scale(scale)


def make_cpu(color: str = "#6366F1", scale: float = 1.0) -> Any:
    from manim import RoundedRectangle, Text, VGroup

    chip = RoundedRectangle(width=1.3, height=1.3, corner_radius=0.12, color="#A5B4FC", stroke_width=3).set_fill(color, opacity=0.9)
    lbl = Text("CPU", font_size=28, color="#FFFFFF").move_to(chip.get_center())
    return VGroup(chip, lbl).scale(scale)


def make_monitor(color: str = "#1E293B", scale: float = 1.0) -> Any:
    from manim import Line, Rectangle, RoundedRectangle, VGroup

    screen = RoundedRectangle(width=1.9, height=1.25, corner_radius=0.1, color="#38BDF8", stroke_width=3).set_fill(color, opacity=0.95)
    stand = Line(np.array([0, -0.62, 0]), np.array([0, -0.92, 0]), color="#64748B", stroke_width=6)
    foot = Rectangle(width=0.75, height=0.1, color="#64748B", stroke_width=0).set_fill("#64748B", opacity=1.0).move_to(np.array([0, -0.95, 0]))
    return VGroup(screen, stand, foot).scale(scale)


def make_die(value: int = 5, scale: float = 1.0) -> Any:
    from manim import Dot, RoundedRectangle, VGroup

    face = RoundedRectangle(width=0.95, height=0.95, corner_radius=0.14, color="#E2E8F0", stroke_width=3).set_fill("#F8FAFC", opacity=0.96)
    pip_coords = {
        1: [(0, 0)],
        2: [(-0.22, 0.22), (0.22, -0.22)],
        3: [(-0.22, 0.22), (0, 0), (0.22, -0.22)],
        4: [(-0.22, 0.22), (0.22, 0.22), (-0.22, -0.22), (0.22, -0.22)],
        5: [(-0.22, 0.22), (0.22, 0.22), (0, 0), (-0.22, -0.22), (0.22, -0.22)],
        6: [(-0.22, 0.24), (0.22, 0.24), (-0.22, 0), (0.22, 0), (-0.22, -0.24), (0.22, -0.24)],
    }
    pips = VGroup(*[Dot(np.array([x, y, 0]), radius=0.075, color="#0F172A") for x, y in pip_coords.get(value, pip_coords[5])])
    return VGroup(face, pips).scale(scale)


def make_planet(color: str = "#3B82F6", radius: float = 0.36) -> Any:
    from manim import Circle

    return Circle(radius=radius, color=color, stroke_width=2).set_fill(color, opacity=0.95)


def make_atom(color: str = "#38BDF8", scale: float = 1.0) -> Any:
    from manim import Circle, Dot, Ellipse, VGroup

    nucleus = Circle(radius=0.18, color="#EF4444").set_fill("#EF4444", opacity=1.0)
    o1 = Ellipse(width=1.4, height=0.5, color=color, stroke_width=2).rotate(0.5)
    o2 = Ellipse(width=1.4, height=0.5, color=color, stroke_width=2).rotate(-0.5)
    e1 = Dot(np.array([0.56, 0.3, 0]), radius=0.06, color="#EAB308")
    e2 = Dot(np.array([-0.56, 0.3, 0]), radius=0.06, color="#EAB308")
    return VGroup(o1, o2, nucleus, e1, e2).scale(scale)


def make_battery(color: str = "#22C55E", scale: float = 1.0) -> Any:
    from manim import Rectangle, RoundedRectangle, Text, VGroup

    body = RoundedRectangle(width=1.0, height=0.58, corner_radius=0.08, color="#16A34A", stroke_width=3).set_fill(color, opacity=0.9)
    tip = Rectangle(width=0.12, height=0.26, color="#94A3B8", stroke_width=0).set_fill("#94A3B8", opacity=1.0).move_to(np.array([0.56, 0, 0]))
    sym = Text("+", font_size=26, color="#FFFFFF").move_to(np.array([0.22, 0, 0]))
    return VGroup(body, tip, sym).scale(scale)


def make_bulb(color: str = "#FACC15", scale: float = 1.0) -> Any:
    from manim import Circle, Rectangle, VGroup

    glass = Circle(radius=0.38, color="#FDE047", stroke_width=3).set_fill(color, opacity=0.88)
    base = Rectangle(width=0.32, height=0.24, color="#64748B", stroke_width=0).set_fill("#64748B", opacity=1.0).move_to(np.array([0, -0.45, 0]))
    return VGroup(glass, base).scale(scale)


def make_shape(shape_kind: str, color: str = "#3B82F6", scale: float = 1.0) -> Any:
    from manim import Circle, Rectangle, Square, Triangle

    if shape_kind == "square":
        return Square(side_length=1.4 * scale, color=color, stroke_width=4).set_fill(color, opacity=0.35)
    if shape_kind == "rectangle":
        return Rectangle(width=2.0 * scale, height=1.2 * scale, color=color, stroke_width=4).set_fill(color, opacity=0.35)
    if shape_kind == "triangle":
        return Triangle(color=color, stroke_width=4).set_fill(color, opacity=0.35).scale(1.1 * scale)
    return Circle(radius=0.8 * scale, color=color, stroke_width=4).set_fill(color, opacity=0.35)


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
    "car": make_car,
    "bus": make_bus,
    "bicycle": make_bicycle,
    "boy": make_boy,
    "girl": make_girl,
    "child": make_child,
    "teacher": make_teacher,
    "student": make_student,
    "human": make_human,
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
    "earth": lambda **kw: make_planet(color="#0284C7", radius=0.42),
    "moon": lambda **kw: make_planet(color="#CBD5E1", radius=0.22),
    "atom": make_atom,
    "battery": make_battery,
    "bulb": make_bulb,
    "circle": lambda **kw: make_shape("circle", **kw),
    "square": lambda **kw: make_shape("square", **kw),
    "rectangle": lambda **kw: make_shape("rectangle", **kw),
    "triangle": lambda **kw: make_shape("triangle", **kw),
}
