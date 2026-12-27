"""Reusable illustrated procedural Manim Object Library (zero external AI dependencies).

All builders use a unified bright-illustrated 2D flat style with layered fills,
specular highlights, crisp strokes, and animatable sub-parts.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np


def make_drop_shadow(width: float = 1.0, height: float = 0.22, opacity: float = 0.16) -> Any:
    from manim import Ellipse

    shadow = Ellipse(width=width, height=height, color="#0F172A", stroke_width=0)
    shadow.set_fill("#0F172A", opacity=opacity)
    return shadow


def make_apple(color: str = "#EF4444", scale: float = 1.0) -> Any:
    from manim import Arc, Circle, Ellipse, Line, VGroup

    base_l = Circle(radius=0.35, color="#B91C1C", stroke_width=2.5).set_fill(color, opacity=1.0).shift(np.array([-0.13, 0, 0]))
    base_r = Circle(radius=0.35, color="#B91C1C", stroke_width=2.5).set_fill(color, opacity=1.0).shift(np.array([0.13, 0, 0]))
    belly = Ellipse(width=0.72, height=0.58, color=color, stroke_width=0).set_fill(color, opacity=1.0).shift(np.array([0, -0.04, 0]))
    shade = Arc(radius=0.32, start_angle=-1.1, angle=1.4, color="#DC2626", stroke_width=7).shift(np.array([0.12, -0.02, 0])).set_opacity(0.45)
    shine = Arc(radius=0.20, start_angle=1.35, angle=0.95, color="#FEE2E2", stroke_width=5).shift(np.array([-0.16, 0.08, 0]))
    stem = Line(np.array([0, 0.28, 0]), np.array([0.06, 0.54, 0]), color="#78350F", stroke_width=5.5)
    leaf = Ellipse(width=0.30, height=0.14, color="#15803D", stroke_width=1.5).set_fill("#22C55E", opacity=1.0).rotate(0.45).move_to(np.array([0.19, 0.45, 0]))
    vein = Line(np.array([0.08, 0.40, 0]), np.array([0.29, 0.50, 0]), color="#86EFAC", stroke_width=1.5)
    return VGroup(base_l, base_r, belly, shade, shine, stem, leaf, vein).scale(scale)


def make_banana(color: str = "#FACC15", scale: float = 1.0) -> Any:
    from manim import Arc, Circle, Polygon, VGroup

    outer = Polygon(
        np.array([-0.46, 0.22, 0]),
        np.array([-0.34, -0.18, 0]),
        np.array([-0.05, -0.36, 0]),
        np.array([0.32, -0.24, 0]),
        np.array([0.48, 0.14, 0]),
        np.array([0.32, -0.02, 0]),
        np.array([0.02, -0.14, 0]),
        np.array([-0.24, -0.02, 0]),
        color="#CA8A04",
        stroke_width=2.5,
    ).set_fill(color, opacity=1.0)
    highlight = Arc(radius=0.42, start_angle=3.45, angle=1.55, color="#FEF9C3", stroke_width=4).shift(np.array([0.02, 0.24, 0]))
    stem = Circle(radius=0.06, color="#78350F", stroke_width=0).set_fill("#78350F", opacity=1.0).move_to(np.array([-0.46, 0.22, 0]))
    tip = Circle(radius=0.05, color="#451A03", stroke_width=0).set_fill("#451A03", opacity=1.0).move_to(np.array([0.48, 0.14, 0]))
    return VGroup(outer, highlight, stem, tip).scale(scale)


def make_orange(color: str = "#F97316", scale: float = 1.0) -> Any:
    from manim import Arc, Circle, Dot, Ellipse, VGroup

    body = Circle(radius=0.39, color="#C2410C", stroke_width=2.5).set_fill(color, opacity=1.0)
    shine = Arc(radius=0.25, start_angle=1.35, angle=1.0, color="#FFEDD5", stroke_width=5).shift(np.array([-0.04, 0.04, 0]))
    dimples = VGroup(
        Dot(np.array([-0.14, -0.10, 0]), radius=0.024, color="#EA580C"),
        Dot(np.array([0.12, -0.06, 0]), radius=0.024, color="#EA580C"),
        Dot(np.array([0.02, -0.20, 0]), radius=0.022, color="#EA580C"),
        Dot(np.array([0.18, 0.10, 0]), radius=0.022, color="#EA580C"),
    )
    stem = Circle(radius=0.05, color="#78350F", stroke_width=0).set_fill("#78350F", opacity=1.0).move_to(np.array([0, 0.39, 0]))
    leaf = Ellipse(width=0.26, height=0.12, color="#15803D", stroke_width=1.5).set_fill("#22C55E", opacity=1.0).rotate(0.35).move_to(np.array([0.14, 0.45, 0]))
    return VGroup(body, shine, dimples, stem, leaf).scale(scale)


def make_mango(color: str = "#F59E0B", scale: float = 1.0) -> Any:
    from manim import Arc, Ellipse, Line, VGroup

    body = Ellipse(width=0.62, height=0.80, color="#B45309", stroke_width=2.5).set_fill(color, opacity=1.0).rotate(-0.28)
    blush = Ellipse(width=0.30, height=0.40, color="#EF4444", stroke_width=0).set_fill("#FB7185", opacity=0.38).move_to(np.array([0.08, -0.08, 0]))
    shine = Arc(radius=0.22, start_angle=1.35, angle=0.95, color="#FEF08A", stroke_width=4).move_to(np.array([-0.14, 0.14, 0]))
    stem = Line(np.array([0.08, 0.36, 0]), np.array([0.15, 0.54, 0]), color="#78350F", stroke_width=4.5)
    leaf = Ellipse(width=0.28, height=0.12, color="#15803D", stroke_width=1.5).set_fill("#22C55E", opacity=1.0).rotate(0.4).move_to(np.array([0.26, 0.44, 0]))
    return VGroup(body, blush, shine, stem, leaf).scale(scale)


def make_ball(color: str = "#0EA5E9", radius: float = 0.42, scale: float = 1.0) -> Any:
    from manim import Arc, Circle, VGroup

    sphere = Circle(radius=radius, color="#0369A1", stroke_width=2.8).set_fill(color, opacity=1.0)
    band = Arc(radius=radius * 0.92, start_angle=-0.45, angle=2.1, color="#FFFFFF", stroke_width=5).set_opacity(0.65)
    stripe2 = Arc(radius=radius * 0.88, start_angle=2.7, angle=1.5, color="#BAE6FD", stroke_width=4).set_opacity(0.65)
    shine = Circle(radius=radius * 0.22, color="#FFFFFF", stroke_width=0).set_fill("#FFFFFF", opacity=0.55).move_to(np.array([-radius * 0.32, radius * 0.34, 0]))
    return VGroup(sphere, band, stripe2, shine).scale(scale)


def make_box(color: str = "#D97706", size: float = 0.92, scale: float = 1.0) -> Any:
    from manim import Line, Polygon, Rectangle, VGroup

    half = size / 2.0
    front = Rectangle(width=size, height=size * 0.82, color="#92400E", stroke_width=2.5).set_fill(color, opacity=1.0).move_to(np.array([0, -0.06 * size, 0]))
    top = Polygon(
        np.array([-half, 0.35 * size, 0]),
        np.array([-half * 0.72, 0.58 * size, 0]),
        np.array([half * 0.72, 0.58 * size, 0]),
        np.array([half, 0.35 * size, 0]),
        color="#92400E",
        stroke_width=2.2,
    ).set_fill("#F59E0B", opacity=1.0)
    tape_top = Polygon(
        np.array([-0.14 * size, 0.35 * size, 0]),
        np.array([-0.11 * size, 0.58 * size, 0]),
        np.array([0.11 * size, 0.58 * size, 0]),
        np.array([0.14 * size, 0.35 * size, 0]),
        color="#FDE68A",
        stroke_width=0,
    ).set_fill("#FEF3C7", opacity=0.95)
    tape_front = Rectangle(width=0.28 * size, height=0.28 * size, color="#FEF3C7", stroke_width=0).set_fill("#FEF3C7", opacity=0.92).move_to(np.array([0, 0.21 * size, 0]))
    edge = Line(np.array([-half, 0.35 * size, 0]), np.array([half, 0.35 * size, 0]), color="#78350F", stroke_width=2.5)
    return VGroup(front, top, tape_top, tape_front, edge).scale(scale)


def _make_wheel(radius: float = 0.32) -> Any:
    from manim import Circle, Dot, Line, VGroup

    tire = Circle(radius=radius, color="#0F172A", stroke_width=9).set_fill("#334155", opacity=1.0)
    rim = Circle(radius=radius * 0.56, color="#E2E8F0", stroke_width=3).set_fill("#94A3B8", opacity=0.55)
    spoke1 = Line(np.array([-radius * 0.54, 0, 0]), np.array([radius * 0.54, 0, 0]), color="#F8FAFC", stroke_width=2.8)
    spoke2 = Line(np.array([0, -radius * 0.54, 0]), np.array([0, radius * 0.54, 0]), color="#F8FAFC", stroke_width=2.8)
    hub = Dot(np.array([0, 0, 0]), radius=0.055, color="#0F172A")
    return VGroup(tire, rim, spoke1, spoke2, hub)


def make_car(color: str = "#2563EB", scale: float = 1.0) -> tuple[Any, Any, Any]:
    """Returns (car_group, rear_wheel, front_wheel) so wheels rotate independently."""
    from manim import Circle, Line, Polygon, RoundedRectangle, VGroup

    chassis = RoundedRectangle(width=2.88, height=0.72, corner_radius=0.18, color="#1E3A8A", stroke_width=2.8).set_fill(color, opacity=1.0)
    stripe = RoundedRectangle(width=2.5, height=0.12, corner_radius=0.04, color="#FFFFFF", stroke_width=0).set_fill("#FFFFFF", opacity=0.3).move_to(np.array([0, -0.05, 0]))
    cabin = Polygon(
        np.array([-0.92, 0.34, 0]),
        np.array([-0.48, 0.98, 0]),
        np.array([0.62, 0.98, 0]),
        np.array([1.08, 0.34, 0]),
        color="#1E3A8A",
        stroke_width=2.8,
    ).set_fill(color, opacity=1.0)
    window = Polygon(
        np.array([-0.74, 0.42, 0]),
        np.array([-0.40, 0.86, 0]),
        np.array([0.52, 0.86, 0]),
        np.array([0.86, 0.42, 0]),
        color="#0284C7",
        stroke_width=2,
    ).set_fill("#BAE6FD", opacity=0.95)
    pillar = Line(np.array([0.04, 0.42, 0]), np.array([0.04, 0.86, 0]), color="#1E3A8A", stroke_width=4)
    glare = Line(np.array([0.28, 0.48, 0]), np.array([0.46, 0.80, 0]), color="#FFFFFF", stroke_width=3.5).set_opacity(0.65)
    headlight = Circle(radius=0.095, color="#F59E0B", stroke_width=1.5).set_fill("#FEF08A", opacity=1.0).move_to(np.array([1.38, 0.06, 0]))
    taillight = RoundedRectangle(width=0.14, height=0.16, corner_radius=0.03, color="#991B1B", stroke_width=1).set_fill("#EF4444", opacity=1.0).move_to(np.array([-1.40, 0.08, 0]))
    bumper = RoundedRectangle(width=2.98, height=0.14, corner_radius=0.06, color="#0F172A", stroke_width=0).set_fill("#334155", opacity=1.0).move_to(np.array([0, -0.32, 0]))
    rear_wheel = _make_wheel(0.33).move_to(np.array([-0.82, -0.40, 0]))
    front_wheel = _make_wheel(0.33).move_to(np.array([0.82, -0.40, 0]))

    body = VGroup(chassis, stripe, cabin, window, pillar, glare, headlight, taillight, bumper)
    car = VGroup(body, rear_wheel, front_wheel)
    car.scale(scale)
    car.rear_wheel = rear_wheel
    car.front_wheel = front_wheel
    return car, rear_wheel, front_wheel


def make_human(color: str = "#1E293B", scale: float = 1.0) -> dict[str, Any]:
    """Articulated illustrated human with movable limbs (high-contrast on light canvas)."""
    from manim import Arc, Circle, Line, VGroup

    hair = Circle(radius=0.29, color="#451A03", stroke_width=0).set_fill("#451A03", opacity=1.0).move_to(np.array([0, 1.44, 0]))
    head = Circle(radius=0.27, color="#92400E", stroke_width=2.5).set_fill("#FDE68A", opacity=1.0).move_to(np.array([0, 1.35, 0]))
    eye_l = Circle(radius=0.03, color=color).set_fill(color, opacity=1.0).move_to(np.array([-0.08, 1.36, 0]))
    eye_r = Circle(radius=0.03, color=color).set_fill(color, opacity=1.0).move_to(np.array([0.08, 1.36, 0]))
    smile = Arc(radius=0.08, start_angle=-2.5, angle=1.8, color="#78350F", stroke_width=2.2).move_to(np.array([0, 1.25, 0]))
    torso = Line(np.array([0, 1.08, 0]), np.array([0, 0.14, 0]), color="#2563EB", stroke_width=14)
    left_arm = Line(np.array([0, 0.96, 0]), np.array([-0.42, 0.35, 0]), color="#F59E0B", stroke_width=6.5)
    right_arm = Line(np.array([0, 0.96, 0]), np.array([0.42, 0.35, 0]), color="#F59E0B", stroke_width=6.5)
    left_leg = Line(np.array([0, 0.14, 0]), np.array([-0.34, -0.78, 0]), color="#334155", stroke_width=7.5)
    right_leg = Line(np.array([0, 0.14, 0]), np.array([0.34, -0.78, 0]), color="#334155", stroke_width=7.5)

    group = VGroup(left_leg, right_leg, torso, left_arm, right_arm, hair, head, eye_l, eye_r, smile)
    group.scale(scale)
    parts = {
        "group": group,
        "head": head,
        "torso": torso,
        "left_arm": left_arm,
        "right_arm": right_arm,
        "left_leg": left_leg,
        "right_leg": right_leg,
    }
    group.parts = parts
    return parts


def make_house(color: str = "#FEF3C7", scale: float = 1.0) -> Any:
    from manim import Circle, Line, Polygon, Rectangle, Square, VGroup

    chimney = Rectangle(width=0.22, height=0.45, color="#7F1D1D", stroke_width=2).set_fill("#B91C1C", opacity=1.0).move_to(np.array([0.48, 1.15, 0]))
    base = Square(side_length=1.42, color="#B45309", stroke_width=2.8).set_fill(color, opacity=1.0)
    roof = Polygon(np.array([-0.92, 0.70, 0]), np.array([0, 1.48, 0]), np.array([0.92, 0.70, 0]), color="#991B1B", stroke_width=3).set_fill("#EF4444", opacity=1.0)
    door = Rectangle(width=0.34, height=0.60, color="#78350F", stroke_width=2.2).set_fill("#B45309", opacity=1.0).move_to(np.array([0, -0.41, 0]))
    knob = Circle(radius=0.032, color="#FACC15", stroke_width=0).set_fill("#FACC15", opacity=1.0).move_to(np.array([0.11, -0.42, 0]))
    win_l = Square(side_length=0.30, color="#0284C7", stroke_width=2).set_fill("#BAE6FD", opacity=1.0).move_to(np.array([-0.40, 0.14, 0]))
    win_r = Square(side_length=0.30, color="#0284C7", stroke_width=2).set_fill("#BAE6FD", opacity=1.0).move_to(np.array([0.40, 0.14, 0]))
    mull_l = Line(win_l.get_left(), win_l.get_right(), color="#0284C7", stroke_width=1.5)
    mull_r = Line(win_r.get_left(), win_r.get_right(), color="#0284C7", stroke_width=1.5)
    return VGroup(chimney, base, roof, door, knob, win_l, win_r, mull_l, mull_r).scale(scale)


def make_book(color: str = "#7C3AED", scale: float = 1.0) -> Any:
    from manim import Line, Rectangle, RoundedRectangle, VGroup

    cover = RoundedRectangle(width=0.70, height=0.88, corner_radius=0.05, color="#4C1D95", stroke_width=2.5).set_fill(color, opacity=1.0)
    pages = Rectangle(width=0.56, height=0.10, color="#CBD5E1", stroke_width=1).set_fill("#F8FAFC", opacity=1.0).move_to(np.array([0.04, -0.37, 0]))
    spine = Rectangle(width=0.13, height=0.88, color="#3B0764", stroke_width=1).set_fill("#4C1D95", opacity=1.0).move_to(np.array([-0.28, 0, 0]))
    ribbon = Rectangle(width=0.07, height=0.22, color="#EF4444", stroke_width=0).set_fill("#EF4444", opacity=1.0).move_to(np.array([0.14, -0.46, 0]))
    line1 = Line(np.array([-0.12, 0.22, 0]), np.array([0.24, 0.22, 0]), color="#EDE9FE", stroke_width=3)
    line2 = Line(np.array([-0.12, 0.06, 0]), np.array([0.18, 0.06, 0]), color="#DDD6FE", stroke_width=2.5)
    return VGroup(cover, pages, spine, ribbon, line1, line2).scale(scale)


def make_sun(scale: float = 1.0) -> Any:
    from manim import Circle, Line, VGroup

    glow = Circle(radius=0.68, color="#FEF08A", stroke_width=0).set_fill("#FEF08A", opacity=0.45)
    core = Circle(radius=0.50, color="#F59E0B", stroke_width=3).set_fill("#FACC15", opacity=1.0)
    shine = Circle(radius=0.22, color="#FEF9C3", stroke_width=0).set_fill("#FEF9C3", opacity=0.55).move_to(np.array([-0.14, 0.14, 0]))
    rays = VGroup()
    for i in range(12):
        ang = i * (2 * math.pi / 12)
        p1 = np.array([math.cos(ang) * 0.62, math.sin(ang) * 0.62, 0])
        p2 = np.array([math.cos(ang) * (0.94 if i % 2 == 0 else 0.80), math.sin(ang) * (0.94 if i % 2 == 0 else 0.80), 0])
        rays.add(Line(p1, p2, color="#F59E0B", stroke_width=5.5))
    grp = VGroup(glow, rays, core, shine).scale(scale)
    grp.rays = rays
    return grp


def make_cloud(color: str = "#FFFFFF", scale: float = 1.0) -> Any:
    from manim import Circle, RoundedRectangle, VGroup

    under = RoundedRectangle(width=1.62, height=0.48, corner_radius=0.22, color="#94A3B8", stroke_width=0).set_fill("#CBD5E1", opacity=0.95).shift(np.array([0, -0.22, 0]))
    c1 = Circle(radius=0.42, color="#94A3B8", stroke_width=2).set_fill(color, opacity=1.0).shift(np.array([-0.55, 0.02, 0]))
    c2 = Circle(radius=0.56, color="#94A3B8", stroke_width=2).set_fill(color, opacity=1.0).shift(np.array([0, 0.20, 0]))
    c3 = Circle(radius=0.43, color="#94A3B8", stroke_width=2).set_fill(color, opacity=1.0).shift(np.array([0.55, 0.02, 0]))
    fill_blend = RoundedRectangle(width=1.42, height=0.46, corner_radius=0.2, color=color, stroke_width=0).set_fill(color, opacity=1.0).shift(np.array([0, -0.14, 0]))
    return VGroup(under, c1, c2, c3, fill_blend).scale(scale)


ASSET_CATALOG: list[dict[str, str]] = [
    {"id": "apple", "name": "Apple", "category": "Fruits", "description": "Illustrated red apple with shine and leaf"},
    {"id": "banana", "name": "Banana", "category": "Fruits", "description": "Curved yellow banana with peel highlight"},
    {"id": "orange", "name": "Orange", "category": "Fruits", "description": "Citrus orange with leaf"},
    {"id": "mango", "name": "Mango", "category": "Fruits", "description": "Ripe mango with blush and leaf"},
    {"id": "ball", "name": "Ball", "category": "Everyday", "description": "Shaded bouncing ball"},
    {"id": "box", "name": "Box", "category": "Everyday", "description": "Isometric cardboard crate with tape"},
    {"id": "car", "name": "Car", "category": "Vehicles", "description": "Car with independent rotating wheels"},
    {"id": "bus", "name": "Bus", "category": "Vehicles", "description": "Yellow school bus with windows & wheels"},
    {"id": "bicycle", "name": "Bicycle", "category": "Vehicles", "description": "Bicycle with rotating spoke wheels"},
    {"id": "rocket", "name": "Rocket", "category": "Vehicles", "description": "Space rocket with fins & exhaust flame"},
    {"id": "airplane", "name": "Airplane", "category": "Vehicles", "description": "Passenger jet airplane"},
    {"id": "train", "name": "Train", "category": "Vehicles", "description": "Locomotive train with linked wheels"},
    {"id": "boat", "name": "Boat", "category": "Vehicles", "description": "Sailboat with hull & sails"},
    {"id": "clock", "name": "Clock", "category": "Everyday", "description": "Analog clock with ticking hands"},
    {"id": "balance_scale", "name": "Balance Scale", "category": "Mathematics", "description": "Tipping balance scale with two pans"},
    {"id": "ruler", "name": "Ruler", "category": "Mathematics", "description": "Graduated measuring ruler"},
    {"id": "thermometer", "name": "Thermometer", "category": "Science", "description": "Thermometer with mercury column"},
    {"id": "magnet", "name": "Magnet", "category": "Science", "description": "Horseshoe magnet with N/S poles"},
    {"id": "prism", "name": "Prism", "category": "Science", "description": "Optical glass prism"},
    {"id": "gear", "name": "Gear", "category": "Engineering", "description": "Mechanical toothed gear"},
    {"id": "pendulum", "name": "Pendulum", "category": "Science", "description": "Swinging pendulum with pivot & bob"},
    {"id": "beaker", "name": "Beaker", "category": "Science", "description": "Lab beaker with colored liquid"},
    {"id": "sun", "name": "Sun", "category": "Nature", "description": "Radiant sun with glow & rays"},
    {"id": "cloud", "name": "Cloud", "category": "Nature", "description": "Layered fluffy cloud"},
    {"id": "mountain", "name": "Mountain", "category": "Nature", "description": "Snow-capped mountain peak"},
    {"id": "water_drop", "name": "Water Drop", "category": "Nature", "description": "Water droplet with specular sheen"},
    {"id": "flower", "name": "Flower", "category": "Nature", "description": "Blooming flower with petals & leaves"},
    {"id": "leaf", "name": "Leaf", "category": "Nature", "description": "Botanical green leaf with veins"},
    {"id": "bird", "name": "Bird", "category": "Animals", "description": "Flying bird with animated wings"},
    {"id": "fish", "name": "Fish", "category": "Animals", "description": "Swimming fish with tail & fins"},
    {"id": "human", "name": "Human", "category": "Characters", "description": "Articulated character with movable limbs"},
    {"id": "house", "name": "House", "category": "Buildings", "description": "Illustrated house with roof, windows & chimney"},
    {"id": "school", "name": "School", "category": "Buildings", "description": "School building with flag & clock"},
    {"id": "traffic_light", "name": "Traffic Light", "category": "Everyday", "description": "Traffic signal with R/Y/G lamps"},
    {"id": "phone", "name": "Phone", "category": "Technology", "description": "Smartphone with bright display"},
    {"id": "laptop", "name": "Laptop", "category": "Technology", "description": "Open laptop computer"},
    {"id": "coin", "name": "Coin", "category": "Everyday", "description": "Shiny gold coin"},
    {"id": "bottle", "name": "Bottle", "category": "Everyday", "description": "Water bottle with liquid level"},
    {"id": "chair", "name": "Chair", "category": "Everyday", "description": "Wooden classroom chair"},
    {"id": "umbrella", "name": "Umbrella", "category": "Everyday", "description": "Bright rain umbrella"},
]
