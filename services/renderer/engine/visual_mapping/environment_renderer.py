"""Procedural bright-illustrated Manim backdrop renderer for all 9 environments."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

import numpy as np

from engine.visual_mapping.environments import ENVIRONMENTS, EnvironmentSpec


@dataclass
class EnvironmentRig:
    spec: EnvironmentSpec
    backdrop: Any
    ground_y: float
    is_dark: bool
    anchors: dict[str, tuple[float, float]]


def _soft_hill(width: float, height: float, color: str, center_x: float, base_y: float, z: int = -8) -> Any:
    from manim import Ellipse

    hill = Ellipse(width=width, height=height, color=color, stroke_width=0)
    hill.set_fill(color, opacity=1.0)
    hill.move_to(np.array([center_x, base_y, 0]))
    hill.set_z_index(z)
    return hill


def _build_clean_math(spec: EnvironmentSpec) -> Any:
    from manim import NumberPlane, VGroup

    grid = NumberPlane(
        x_range=[-7.5, 7.5, 1],
        y_range=[-4.2, 4.2, 1],
        background_line_style={
            "stroke_color": "#E2E8F0",
            "stroke_width": 1.15,
            "stroke_opacity": 0.72,
        },
        axis_config={"stroke_opacity": 0.0},
    )
    grid.set_z_index(-10)
    return VGroup(grid)


def _build_road(spec: EnvironmentSpec) -> Any:
    from manim import DashedLine, Line, Rectangle, VGroup

    sky_low = Rectangle(width=15.0, height=3.2, color="#E0F2FE", stroke_width=0).set_fill("#E0F2FE", opacity=1.0).move_to(np.array([0, 0.1, 0]))
    sky_low.set_z_index(-10)
    hills = VGroup(
        _soft_hill(7.5, 2.6, "#BBF7D0", -4.2, -1.25, z=-9),
        _soft_hill(8.0, 3.0, "#86EFAC", 3.6, -1.35, z=-9),
        _soft_hill(5.2, 1.8, "#4ADE80", -0.4, -1.45, z=-8),
    )
    grass_strip = Rectangle(width=15.0, height=0.45, color="#22C55E", stroke_width=0).set_fill("#22C55E", opacity=1.0).move_to(np.array([0, -0.50, 0]))
    grass_strip.set_z_index(-7)
    asphalt = Rectangle(width=15.0, height=2.55, color="#334155", stroke_width=0).set_fill("#334155", opacity=1.0).move_to(np.array([0, -1.98, 0]))
    asphalt.set_z_index(-6)
    curb = Line(np.array([-7.5, -0.70, 0]), np.array([7.5, -0.70, 0]), color="#CBD5E1", stroke_width=6)
    curb.set_z_index(-5)
    lane = DashedLine(np.array([-7.4, -1.95, 0]), np.array([7.4, -1.95, 0]), dash_length=0.55, color="#FACC15", stroke_width=4)
    lane.set_z_index(-5)
    return VGroup(sky_low, hills, grass_strip, asphalt, curb, lane)


def _build_nature(spec: EnvironmentSpec) -> Any:
    from manim import Polygon, Rectangle, VGroup

    sky_band = Rectangle(width=15.0, height=3.8, color="#BAE6FD", stroke_width=0).set_fill("#BAE6FD", opacity=0.45).move_to(np.array([0, 2.2, 0]))
    sky_band.set_z_index(-10)
    mtn_back = Polygon(
        np.array([-7.5, -1.6, 0]),
        np.array([-4.4, 0.9, 0]),
        np.array([-1.2, -1.6, 0]),
        color="#93C5FD",
        stroke_width=0,
    ).set_fill("#93C5FD", opacity=0.55)
    mtn_back.set_z_index(-9)
    mtn_right = Polygon(
        np.array([1.2, -1.6, 0]),
        np.array([4.6, 1.15, 0]),
        np.array([7.6, -1.6, 0]),
        color="#60A5FA",
        stroke_width=0,
    ).set_fill("#60A5FA", opacity=0.45)
    mtn_right.set_z_index(-9)
    hills = VGroup(
        _soft_hill(9.0, 2.1, "#86EFAC", -3.4, -2.05, z=-8),
        _soft_hill(9.2, 2.2, "#4ADE80", 3.4, -2.05, z=-8),
    )
    water = Rectangle(width=15.0, height=1.85, color="#0EA5E9", stroke_width=0).set_fill("#38BDF8", opacity=0.85).move_to(np.array([0, -3.15, 0]))
    water.set_z_index(-6)
    shore = Rectangle(width=15.0, height=0.22, color="#FEF08A", stroke_width=0).set_fill("#FDE68A", opacity=0.95).move_to(np.array([0, -2.22, 0]))
    shore.set_z_index(-5)
    return VGroup(sky_band, mtn_back, mtn_right, hills, shore, water)


def _build_garden(spec: EnvironmentSpec) -> Any:
    from manim import Rectangle, VGroup

    sky_band = Rectangle(width=15.0, height=3.6, color="#E0F2FE", stroke_width=0).set_fill("#E0F2FE", opacity=0.55).move_to(np.array([0, 2.2, 0]))
    sky_band.set_z_index(-10)
    hills = VGroup(
        _soft_hill(8.5, 2.6, "#BBF7D0", -4.0, -1.8, z=-9),
        _soft_hill(8.8, 2.8, "#86EFAC", 4.1, -1.8, z=-9),
    )
    lawn = Rectangle(width=15.0, height=2.25, color="#22C55E", stroke_width=0).set_fill("#4ADE80", opacity=0.88).move_to(np.array([0, -2.95, 0]))
    lawn.set_z_index(-7)
    path = Rectangle(width=15.0, height=0.14, color="#16A34A", stroke_width=0).set_fill("#16A34A", opacity=0.55).move_to(np.array([0, -1.85, 0]))
    path.set_z_index(-6)
    return VGroup(sky_band, hills, lawn, path)


def _build_classroom(spec: EnvironmentSpec) -> Any:
    from manim import Line, Rectangle, RoundedRectangle, VGroup

    wall = Rectangle(width=15.0, height=6.2, color="#FEFCE8", stroke_width=0).set_fill("#FEFCE8", opacity=0.75).move_to(np.array([0, 1.0, 0]))
    wall.set_z_index(-10)
    board_frame = RoundedRectangle(width=8.6, height=3.2, corner_radius=0.16, color="#92400E", stroke_width=8).set_fill("#15803D", opacity=0.22).move_to(np.array([0, 0.55, 0]))
    board_frame.set_z_index(-8)
    tray = Rectangle(width=8.4, height=0.18, color="#78350F", stroke_width=0).set_fill("#B45309", opacity=0.88).move_to(np.array([0, -1.08, 0]))
    tray.set_z_index(-7)
    floor = Rectangle(width=15.0, height=2.1, color="#D6B58A", stroke_width=0).set_fill("#E6CCB2", opacity=1.0).move_to(np.array([0, -3.0, 0]))
    floor.set_z_index(-9)
    baseboard = Line(np.array([-7.5, -1.95, 0]), np.array([7.5, -1.95, 0]), color="#B08968", stroke_width=5)
    baseboard.set_z_index(-8)
    return VGroup(wall, board_frame, tray, floor, baseboard)


def _build_space(spec: EnvironmentSpec) -> Any:
    from manim import Circle, Dot, VGroup

    rng = random.Random(42)
    stars = VGroup()
    for _ in range(55):
        x = rng.uniform(-6.9, 6.9)
        y = rng.uniform(-3.6, 3.6)
        r = rng.choice([0.018, 0.024, 0.032])
        op = rng.uniform(0.35, 0.95)
        col = rng.choice(["#F8FAFC", "#BAE6FD", "#FEF08A"])
        d = Dot(np.array([x, y, 0]), radius=r, color=col).set_opacity(op)
        d.set_z_index(-9)
        stars.add(d)
    nebula_l = Circle(radius=3.2, color="#1D4ED8", stroke_width=0).set_fill("#1E3A8A", opacity=0.08).move_to(np.array([-4.6, 1.8, 0]))
    nebula_l.set_z_index(-10)
    nebula_r = Circle(radius=3.0, color="#6D28D9", stroke_width=0).set_fill("#4C1D95", opacity=0.07).move_to(np.array([4.8, -1.4, 0]))
    nebula_r.set_z_index(-10)
    return VGroup(nebula_l, nebula_r, stars)


def _build_computer_lab(spec: EnvironmentSpec) -> Any:
    from manim import Line, Rectangle, VGroup

    wall = Rectangle(width=15.0, height=5.8, color="#F1F5F9", stroke_width=0).set_fill("#F1F5F9", opacity=1.0).move_to(np.array([0, 1.0, 0]))
    wall.set_z_index(-10)
    accent_bar = Rectangle(width=15.0, height=0.18, color="#4F46E5", stroke_width=0).set_fill("#6366F1", opacity=0.22).move_to(np.array([0, -1.65, 0]))
    accent_bar.set_z_index(-9)
    desk = Rectangle(width=15.0, height=2.25, color="#CBD5E1", stroke_width=0).set_fill("#E2E8F0", opacity=1.0).move_to(np.array([0, -2.95, 0]))
    desk.set_z_index(-8)
    edge = Line(np.array([-7.5, -1.85, 0]), np.array([7.5, -1.85, 0]), color="#94A3B8", stroke_width=4)
    edge.set_z_index(-7)
    # Subtle circuit trace lines
    traces = VGroup(
        Line(np.array([-6.6, 1.8, 0]), np.array([-4.4, 1.8, 0]), color="#CBD5E1", stroke_width=2),
        Line(np.array([4.4, 1.6, 0]), np.array([6.6, 1.6, 0]), color="#CBD5E1", stroke_width=2),
        Line(np.array([-6.6, 1.3, 0]), np.array([-5.2, 1.3, 0]), color="#CBD5E1", stroke_width=2),
    ).set_z_index(-9)
    return VGroup(wall, traces, accent_bar, desk, edge)


def _build_shop(spec: EnvironmentSpec) -> Any:
    from manim import Line, Rectangle, VGroup

    wall = Rectangle(width=15.0, height=5.8, color="#FFFBEB", stroke_width=0).set_fill("#FFFBEB", opacity=1.0).move_to(np.array([0, 1.0, 0]))
    wall.set_z_index(-10)
    awning = VGroup()
    stripe_w = 1.25
    for i in range(12):
        col = "#F97316" if i % 2 == 0 else "#FFFFFF"
        r = Rectangle(width=stripe_w, height=0.45, color=col, stroke_width=0).set_fill(col, opacity=0.92)
        r.move_to(np.array([-6.875 + i * stripe_w, 3.78, 0]))
        r.set_z_index(-8)
        awning.add(r)
    counter = Rectangle(width=15.0, height=2.2, color="#D97706", stroke_width=0).set_fill("#FDE68A", opacity=0.82).move_to(np.array([0, -2.95, 0]))
    counter.set_z_index(-8)
    edge = Line(np.array([-7.5, -1.85, 0]), np.array([7.5, -1.85, 0]), color="#B45309", stroke_width=5)
    edge.set_z_index(-7)
    return VGroup(wall, awning, counter, edge)


def _build_lab(spec: EnvironmentSpec) -> Any:
    from manim import Line, NumberPlane, Rectangle, VGroup

    grid = NumberPlane(
        x_range=[-7.5, 7.5, 1],
        y_range=[-2, 4.2, 1],
        background_line_style={
            "stroke_color": "#BAE6FD",
            "stroke_width": 1.0,
            "stroke_opacity": 0.45,
        },
        axis_config={"stroke_opacity": 0.0},
    )
    grid.set_z_index(-10)
    bench = Rectangle(width=15.0, height=2.3, color="#64748B", stroke_width=0).set_fill("#CBD5E1", opacity=0.95).move_to(np.array([0, -2.9, 0]))
    bench.set_z_index(-8)
    bench_top = Rectangle(width=15.0, height=0.22, color="#0284C7", stroke_width=0).set_fill("#475569", opacity=0.85).move_to(np.array([0, -1.78, 0]))
    bench_top.set_z_index(-7)
    edge = Line(np.array([-7.5, -1.67, 0]), np.array([7.5, -1.67, 0]), color="#38BDF8", stroke_width=3)
    edge.set_z_index(-6)
    return VGroup(grid, bench, bench_top, edge)


_ENV_BUILDERS = {
    "clean_math": _build_clean_math,
    "road": _build_road,
    "nature": _build_nature,
    "garden": _build_garden,
    "classroom": _build_classroom,
    "space": _build_space,
    "computer_lab": _build_computer_lab,
    "shop": _build_shop,
    "lab": _build_lab,
}


def draw_environment(scene: Any, env_id: str = "clean_math") -> EnvironmentRig:
    """Apply background color and add crisp procedural backdrop layers for `env_id`."""
    spec = ENVIRONMENTS.get(env_id, ENVIRONMENTS["clean_math"])
    scene.camera.background_color = spec.background_color
    builder = _ENV_BUILDERS.get(spec.id, _build_clean_math)
    backdrop = builder(spec)
    scene.add(backdrop)
    return EnvironmentRig(
        spec=spec,
        backdrop=backdrop,
        ground_y=spec.ground_y,
        is_dark=spec.is_dark,
        anchors=dict(spec.placement_zones),
    )
