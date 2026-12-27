"""Reusable procedural Manim Object Library (zero external AI dependencies).

All builders return Manim VGroups/Mobjects with support for positioning,
scaling, rotation, color overrides, grouping, and independent animated sub-parts.
"""

from __future__ import annotations

from typing import Any

import numpy as np


def make_apple(color: str = "#EF4444", scale: float = 1.0) -> Any:
    from manim import Arc, Circle, Ellipse, Line, VGroup

    body_l = Circle(radius=0.34, color=color, stroke_width=2).set_fill(color, opacity=0.92).shift(np.array([-0.12, 0, 0]))
    body_r = Circle(radius=0.34, color=color, stroke_width=2).set_fill(color, opacity=0.92).shift(np.array([0.12, 0, 0]))
    shine = Arc(radius=0.18, start_angle=1.2, angle=1.1, color="#FCA5A5", stroke_width=4).shift(np.array([-0.16, 0.08, 0]))
    stem = Line(np.array([0, 0.28, 0]), np.array([0.05, 0.5, 0]), color="#78350F", stroke_width=5)
    leaf = Ellipse(width=0.28, height=0.13, color="#22C55E", stroke_width=1).set_fill("#22C55E", opacity=0.95).rotate(0.45).move_to(np.array([0.16, 0.42, 0]))
    group = VGroup(body_l, body_r, shine, stem, leaf)
    group.scale(scale)
    return group


def make_banana(color: str = "#FACC15", scale: float = 1.0) -> Any:
    from manim import Arc, VGroup

    arc = Arc(radius=0.55, start_angle=2.2, angle=2.1, color=color, stroke_width=16)
    tip = Arc(radius=0.55, start_angle=4.22, angle=0.12, color="#78350F", stroke_width=16)
    return VGroup(arc, tip).scale(scale)


def make_orange(color: str = "#F97316", scale: float = 1.0) -> Any:
    from manim import Circle, Dot, Ellipse, VGroup

    body = Circle(radius=0.38, color=color, stroke_width=2).set_fill(color, opacity=0.94)
    dimple1 = Dot(np.array([-0.12, 0.1, 0]), radius=0.025, color="#FDBA74")
    dimple2 = Dot(np.array([0.1, -0.08, 0]), radius=0.025, color="#FDBA74")
    leaf = Ellipse(width=0.22, height=0.1, color="#22C55E").set_fill("#22C55E", opacity=0.95).rotate(0.35).move_to(np.array([0.1, 0.42, 0]))
    return VGroup(body, dimple1, dimple2, leaf).scale(scale)


def make_ball(color: str = "#38BDF8", radius: float = 0.42) -> Any:
    from manim import Arc, Circle, VGroup

    sphere = Circle(radius=radius, color="#E0F2FE", stroke_width=3).set_fill(color, opacity=0.95)
    stripe = Arc(radius=radius * 0.72, start_angle=0.8, angle=1.4, color="#FFFFFF", stroke_width=4).set_opacity(0.65)
    return VGroup(sphere, stripe)


def make_box(color: str = "#D97706", size: float = 0.9) -> Any:
    from manim import Line, Square, VGroup

    body = Square(side_length=size, color="#92400E", stroke_width=4).set_fill(color, opacity=0.85)
    tape = Line(np.array([-size / 2, 0, 0]), np.array([size / 2, 0, 0]), color="#FDE68A", stroke_width=6)
    return VGroup(body, tape)


def _make_wheel(radius: float = 0.32) -> Any:
    from manim import Circle, Dot, Line, VGroup

    tire = Circle(radius=radius, color="#0F172A", stroke_width=10).set_fill("#334155", opacity=1.0)
    rim = Circle(radius=radius * 0.56, color="#CBD5E1", stroke_width=3)
    spoke1 = Line(np.array([-radius * 0.55, 0, 0]), np.array([radius * 0.55, 0, 0]), color="#E2E8F0", stroke_width=3)
    spoke2 = Line(np.array([0, -radius * 0.55, 0]), np.array([0, radius * 0.55, 0]), color="#E2E8F0", stroke_width=3)
    hub = Dot(np.array([0, 0, 0]), radius=0.06, color="#F8FAFC")
    return VGroup(tire, rim, spoke1, spoke2, hub)


def make_car(color: str = "#3B82F6", scale: float = 1.0) -> tuple[Any, Any, Any]:
    """Returns (car_group, rear_wheel, front_wheel) so wheels rotate independently."""
    from manim import Circle, Polygon, RoundedRectangle, VGroup

    chassis = RoundedRectangle(width=2.8, height=0.72, corner_radius=0.14, color=color, stroke_width=3).set_fill(color, opacity=0.95)
    cabin = Polygon(
        np.array([-0.9, 0.36, 0]),
        np.array([-0.45, 0.96, 0]),
        np.array([0.65, 0.96, 0]),
        np.array([1.05, 0.36, 0]),
        color=color,
        stroke_width=3,
    ).set_fill(color, opacity=0.92)
    window = Polygon(
        np.array([-0.72, 0.42, 0]),
        np.array([-0.38, 0.84, 0]),
        np.array([0.55, 0.84, 0]),
        np.array([0.84, 0.42, 0]),
        color="#BAE6FD",
        stroke_width=2,
    ).set_fill("#BAE6FD", opacity=0.85)
    headlight = Circle(radius=0.09, color="#FEF08A").set_fill("#FEF08A", opacity=1.0).move_to(np.array([1.36, 0.05, 0]))
    rear_wheel = _make_wheel(0.32).move_to(np.array([-0.82, -0.38, 0]))
    front_wheel = _make_wheel(0.32).move_to(np.array([0.82, -0.38, 0]))

    body = VGroup(chassis, cabin, window, headlight)
    car = VGroup(body, rear_wheel, front_wheel)
    car.scale(scale)
    return car, rear_wheel, front_wheel


def make_human(color: str = "#F8FAFC", scale: float = 1.0) -> dict[str, Any]:
    """Articulated human with independently movable limbs for walking/running/jumping."""
    from manim import Circle, Line, VGroup

    head = Circle(radius=0.28, color=color, stroke_width=5).set_fill("#FDE68A", opacity=0.95).move_to(np.array([0, 1.35, 0]))
    torso = Line(np.array([0, 1.07, 0]), np.array([0, 0.15, 0]), color="#38BDF8", stroke_width=10)
    left_arm = Line(np.array([0, 0.95, 0]), np.array([-0.42, 0.35, 0]), color=color, stroke_width=6)
    right_arm = Line(np.array([0, 0.95, 0]), np.array([0.42, 0.35, 0]), color=color, stroke_width=6)
    left_leg = Line(np.array([0, 0.15, 0]), np.array([-0.36, -0.78, 0]), color="#E2E8F0", stroke_width=7)
    right_leg = Line(np.array([0, 0.15, 0]), np.array([0.36, -0.78, 0]), color="#E2E8F0", stroke_width=7)

    group = VGroup(left_leg, right_leg, torso, left_arm, right_arm, head)
    group.scale(scale)
    return {
        "group": group,
        "head": head,
        "torso": torso,
        "left_arm": left_arm,
        "right_arm": right_arm,
        "left_leg": left_leg,
        "right_leg": right_leg,
    }


def make_house(color: str = "#60A5FA", scale: float = 1.0) -> Any:
    from manim import Polygon, Rectangle, Square, VGroup

    base = Square(side_length=1.4, color=color, stroke_width=4).set_fill("#1E293B", opacity=0.9)
    roof = Polygon(np.array([-0.88, 0.7, 0]), np.array([0, 1.45, 0]), np.array([0.88, 0.7, 0]), color="#EF4444", stroke_width=4).set_fill("#DC2626", opacity=0.9)
    door = Rectangle(width=0.34, height=0.58, color="#F59E0B", stroke_width=3).set_fill("#B45309", opacity=0.95).move_to(np.array([0, -0.41, 0]))
    return VGroup(base, roof, door).scale(scale)


def make_mango(color: str = "#F59E0B", scale: float = 1.0) -> Any:
    from manim import Ellipse, Line, VGroup

    body = Ellipse(width=0.62, height=0.78, color="#D97706", stroke_width=2).set_fill(color, opacity=0.95).rotate(-0.28)
    blush = Ellipse(width=0.28, height=0.36, color="#FDE047", stroke_width=0).set_fill("#FDE047", opacity=0.35).move_to(np.array([-0.1, 0.1, 0]))
    stem = Line(np.array([0.08, 0.34, 0]), np.array([0.14, 0.5, 0]), color="#78350F", stroke_width=4)
    leaf = Ellipse(width=0.26, height=0.11, color="#22C55E", stroke_width=1).set_fill("#22C55E", opacity=0.95).rotate(0.4).move_to(np.array([0.24, 0.42, 0]))
    return VGroup(body, blush, stem, leaf).scale(scale)


def make_book(color: str = "#8B5CF6", scale: float = 1.0) -> Any:
    from manim import Line, Rectangle, VGroup

    cover = Rectangle(width=0.62, height=0.78, color="#E2E8F0", stroke_width=2).set_fill(color, opacity=0.92)
    spine = Rectangle(width=0.12, height=0.78, color="#1E293B", stroke_width=1).set_fill("#4C1D95", opacity=0.95).move_to(np.array([-0.25, 0, 0]))
    line1 = Line(np.array([-0.1, 0.14, 0]), np.array([0.22, 0.14, 0]), color="#F8FAFC", stroke_width=2)
    line2 = Line(np.array([-0.1, 0.0, 0]), np.array([0.22, 0.0, 0]), color="#F8FAFC", stroke_width=2)
    return VGroup(cover, spine, line1, line2).scale(scale)


def make_sun(scale: float = 1.0) -> Any:
    import math
    from manim import Circle, Line, VGroup

    core = Circle(radius=0.52, color="#FACC15", stroke_width=3).set_fill("#FDE047", opacity=0.95)
    rays = VGroup()
    for i in range(12):
        ang = i * (2 * math.pi / 12)
        p1 = np.array([math.cos(ang) * 0.65, math.sin(ang) * 0.65, 0])
        p2 = np.array([math.cos(ang) * 0.92, math.sin(ang) * 0.92, 0])
        rays.add(Line(p1, p2, color="#FACC15", stroke_width=5))
    return VGroup(core, rays).scale(scale)


def make_cloud(color: str = "#E2E8F0", scale: float = 1.0) -> Any:
    from manim import Circle, RoundedRectangle, VGroup

    c1 = Circle(radius=0.4, color=color, stroke_width=0).set_fill(color, opacity=0.95).shift(np.array([-0.55, 0, 0]))
    c2 = Circle(radius=0.55, color=color, stroke_width=0).set_fill(color, opacity=0.95).shift(np.array([0, 0.18, 0]))
    c3 = Circle(radius=0.42, color=color, stroke_width=0).set_fill(color, opacity=0.95).shift(np.array([0.55, 0, 0]))
    base = RoundedRectangle(width=1.4, height=0.46, corner_radius=0.2, color=color, stroke_width=0).set_fill(color, opacity=0.95).shift(np.array([0, -0.2, 0]))
    return VGroup(base, c1, c2, c3).scale(scale)


ASSET_CATALOG: list[dict[str, str]] = [
    {"id": "apple", "name": "Apple", "category": "Fruits", "description": "Red apple with stem and leaf (counting/arithmetic)"},
    {"id": "banana", "name": "Banana", "category": "Fruits", "description": "Curved yellow banana"},
    {"id": "orange", "name": "Orange", "category": "Fruits", "description": "Citrus orange with leaf"},
    {"id": "ball", "name": "Ball", "category": "Science & Physics", "description": "Bouncing physics ball"},
    {"id": "box", "name": "Box", "category": "Objects", "description": "Container box / crate"},
    {"id": "car", "name": "Car", "category": "Vehicles", "description": "Car with independent rotating wheels"},
    {"id": "human", "name": "Human", "category": "Humans", "description": "Articulated character with movable arms & legs"},
    {"id": "stickman", "name": "Stickman", "category": "Humans", "description": "Simple animated stick figure"},
    {"id": "house", "name": "House", "category": "Buildings", "description": "House with roof and door"},
    {"id": "sun", "name": "Sun", "category": "Science & Nature", "description": "Sun with rays for water cycle & astronomy"},
    {"id": "cloud", "name": "Cloud", "category": "Science & Nature", "description": "Weather cloud for water cycle"},
    {"id": "circle", "name": "Circle", "category": "Geometry", "description": "Parametric circle"},
    {"id": "square", "name": "Square", "category": "Geometry", "description": "Parametric square"},
    {"id": "triangle", "name": "Triangle", "category": "Geometry", "description": "Regular or right triangle with labeled sides"},
]
