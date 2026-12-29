"""Bright 2D educational light-theme visual mathematics animations (Zero AI).

Uses Manim CE + procedural ObjectRegistry builders to render large, colorful,
full-frame (1280×720-calibrated) animated demonstrations where real-world
objects teach every concept visually.
"""

from __future__ import annotations

import math
import re
from typing import Any

import numpy as np

from engine.analyzer.script_parser import DataPoint, ParsedScene
from engine.object_registry.registry import default_registry


def make_apple(scale: float = 1.0, **kw: Any) -> Any:
    return default_registry.build("apple", scale=scale, with_overlays=False)


def make_ball(color: str = "#38BDF8", radius: float = 0.42, **kw: Any) -> Any:
    return default_registry.build("ball", scale=max(0.45, radius / 0.42), with_overlays=False)


def make_banana(scale: float = 1.0, **kw: Any) -> Any:
    return default_registry.build("banana", scale=scale, with_overlays=False)


def make_basket(scale: float = 1.0, **kw: Any) -> Any:
    return default_registry.build("basket", scale=scale, with_overlays=False)


def make_boy(color: str = "#2563EB", scale: float = 0.85, **kw: Any) -> Any:
    return default_registry.build("boy", scale=scale, with_overlays=False)


def make_car(color: str = "#2563EB", scale: float = 1.0, **kw: Any) -> tuple[Any, Any, Any]:
    car = default_registry.build("car", scale=scale, with_overlays=True)
    return car, getattr(car, "rear_wheel", car), getattr(car, "front_wheel", car)


def make_child(color: str = "#16A34A", scale: float = 0.72, **kw: Any) -> Any:
    return default_registry.build("child", scale=scale, with_overlays=False)


def make_chocolate(scale: float = 0.85, **kw: Any) -> Any:
    return default_registry.build("chocolate", scale=scale, with_overlays=False)


def make_girl(color: str = "#EC4899", scale: float = 0.85, **kw: Any) -> Any:
    return default_registry.build("girl", scale=scale, with_overlays=False)


def make_mango(scale: float = 1.0, **kw: Any) -> Any:
    return default_registry.build("mango", scale=scale, with_overlays=False)


def make_orange(scale: float = 1.0, **kw: Any) -> Any:
    return default_registry.build("orange", scale=scale, with_overlays=False)


def make_pizza(scale: float = 1.0, **kw: Any) -> Any:
    return default_registry.build("pizza", scale=scale, with_overlays=False)


def make_tree(scale: float = 1.0, **kw: Any) -> Any:
    return default_registry.build("tree", scale=scale, with_overlays=False)

# Unified bright 2D educational light theme palette
LIGHT_BG = "#F8FAFC"
LIGHT_GRID = "#E2E8F0"
LIGHT_CARD = "#FFFFFF"
LIGHT_BORDER = "#CBD5E1"
INK = "#0F172A"
MUTED = "#475569"

C_BLUE = "#2563EB"
C_SKY = "#0284C7"
C_GREEN = "#16A34A"
C_RED = "#DC2626"
C_AMBER = "#D97706"
C_VIOLET = "#7C3AED"
C_PINK = "#DB2777"
C_TEAL = "#0D9488"


def _add_light_grid(scene: Any) -> None:
    from manim import NumberPlane

    scene.camera.background_color = LIGHT_BG
    grid = NumberPlane(
        x_range=[-7, 7, 1],
        y_range=[-4, 4, 1],
        background_line_style={
            "stroke_color": LIGHT_GRID,
            "stroke_width": 1.2,
            "stroke_opacity": 0.65,
        },
        axis_config={"stroke_opacity": 0.0},
    )
    scene.add(grid)


def _light_header(scene: Any, badge_text: str, title_text: str, accent: str = C_BLUE) -> Any:
    from manim import Create, FadeIn, Line, RoundedRectangle, Text, VGroup, Write

    badge_lbl = Text(badge_text.upper(), font_size=15, color="#FFFFFF", weight="BOLD")
    badge_bg = RoundedRectangle(
        width=badge_lbl.width + 0.36,
        height=badge_lbl.height + 0.16,
        corner_radius=0.14,
        color=accent,
        stroke_width=0,
    ).set_fill(accent, opacity=1.0)
    badge = VGroup(badge_bg, badge_lbl).to_edge(np.array([0, 1, 0]), buff=0.22)

    title = Text(title_text, font_size=33, color=INK, weight="BOLD")
    if title.width > 12.2:
        title.scale_to_fit_width(12.2)
    title.next_to(badge, np.array([0, -1, 0]), buff=0.12)

    underline = Line(np.array([-2.8, 0, 0]), np.array([2.8, 0, 0]), color=accent, stroke_width=3.5)
    underline.next_to(title, np.array([0, -1, 0]), buff=0.09)

    grp = VGroup(badge, title, underline)
    scene.play(FadeIn(badge), Write(title), Create(underline), run_time=0.75)
    return grp


def _pill(text_str: str, accent: str = C_BLUE, *, bg: str = "#FFFFFF", font_size: int = 28, pad_x: float = 0.5, pad_y: float = 0.22) -> Any:
    from manim import RoundedRectangle, Text, VGroup

    txt = Text(text_str, font_size=font_size, color=INK, weight="BOLD")
    box = RoundedRectangle(
        width=txt.width + pad_x,
        height=txt.height + pad_y,
        corner_radius=0.18,
        color=accent,
        stroke_width=3,
    ).set_fill(bg, opacity=0.98)
    return VGroup(box, txt)


def _count_badge(num: int, color: str) -> Any:
    from manim import Circle, Text, VGroup

    ring = Circle(radius=0.26, color="#FFFFFF", stroke_width=2.5).set_fill(color, opacity=1.0)
    lbl = Text(str(num), font_size=22, color="#FFFFFF", weight="BOLD").move_to(ring.get_center())
    return VGroup(ring, lbl)


def _parse_int_pair(text: str, op_pattern: str, default: tuple[int, int]) -> tuple[int, int]:
    m = re.search(rf"\b(\d+)\s*(?:{op_pattern})\s*(\d+)\b", text, re.IGNORECASE)
    if m and m.group(1) and m.group(2):
        return max(1, int(m.group(1))), max(1, int(m.group(2)))
    return default


def _scene_obj_addition(scene: Any, ps: ParsedScene) -> None:
    from manim import Circle, FadeIn, GrowFromCenter, Text, VGroup

    a, b = _parse_int_pair(ps.raw_text, r"[+]|plus", (2, 2))
    a, b = min(a, 5), min(b, 5)
    total = a + b

    _light_header(scene, "Addition · Apples", f"Adding Objects: {a} + {b} = {total}", C_RED)

    left_group = VGroup(*[make_apple(scale=1.22) for _ in range(a)]).arrange(np.array([1, 0, 0]), buff=0.45)
    right_group = VGroup(*[make_apple(scale=1.22) for _ in range(b)]).arrange(np.array([1, 0, 0]), buff=0.45)
    left_group.move_to(np.array([-3.2, 0.35, 0]))
    right_group.move_to(np.array([3.2, 0.35, 0]))

    plus_sign = Text("+", font_size=56, color=C_BLUE, weight="BOLD").move_to(np.array([0.0, 0.35, 0]))
    lbl_a = _pill(f"{a} apples", C_RED, bg="#FEF2F2", font_size=22).next_to(left_group, np.array([0, -1, 0]), buff=0.38)
    lbl_b = _pill(f"{b} apples", C_RED, bg="#FEF2F2", font_size=22).next_to(right_group, np.array([0, -1, 0]), buff=0.38)

    scene.play(FadeIn(left_group, shift=np.array([0.8, 0, 0]), lag_ratio=0.15), FadeIn(lbl_a), run_time=0.8)
    scene.play(FadeIn(plus_sign), run_time=0.35)
    scene.play(FadeIn(right_group, shift=np.array([-0.8, 0, 0]), lag_ratio=0.15), FadeIn(lbl_b), run_time=0.8)
    scene.wait(0.35)

    # Slide both groups together into a single organized row
    all_apples = [*left_group.submobjects, *right_group.submobjects]
    spacing = min(1.55, 10.6 / max(1, total))
    start_x = -spacing * (total - 1) / 2.0
    targets = [np.array([start_x + i * spacing, 0.4, 0]) for i in range(total)]

    scene.remove(plus_sign, lbl_a, lbl_b)
    scene.play(
        *[mob.animate.move_to(tgt) for mob, tgt in zip(all_apples, targets)],
        run_time=1.0,
    )

    # Count every apple one by one with a green highlight ring + badge
    badges = VGroup()
    for i, mob in enumerate(all_apples, start=1):
        ring = Circle(radius=0.72, color=C_GREEN, stroke_width=4).move_to(mob.get_center())
        badge = _count_badge(i, C_GREEN).next_to(mob, np.array([0, 1, 0]), buff=0.16)
        badges.add(badge)
        scene.play(GrowFromCenter(ring), GrowFromCenter(badge), mob.animate.scale(1.12), run_time=0.28)
        scene.play(mob.animate.scale(1.0 / 1.12), run_time=0.14)
        scene.remove(ring)

    eq_pill = _pill(f"{a} + {b} = {total} apples", C_GREEN, bg="#DCFCE7", font_size=34, pad_x=0.75, pad_y=0.3)
    eq_pill.move_to(np.array([0, -1.95, 0]))
    scene.play(GrowFromCenter(eq_pill), run_time=0.65)
    scene.wait(1.1)


def _scene_obj_subtraction(scene: Any, ps: ParsedScene) -> None:
    from manim import Circle, FadeIn, FadeOut, GrowFromCenter, VGroup

    start_n, take_n = _parse_int_pair(ps.raw_text, r"[-−]|minus|take away|remove", (5, 2))
    start_n = min(max(start_n, 2), 7)
    take_n = min(max(take_n, 1), start_n - 1)
    rem_n = start_n - take_n

    _light_header(scene, "Subtraction · Balls", f"Taking Away: {start_n} − {take_n} = {rem_n}", C_SKY)

    balls = [make_ball(color=C_SKY, radius=0.52) for _ in range(start_n)]
    row = VGroup(*balls).arrange(np.array([1, 0, 0]), buff=0.62).move_to(np.array([0, 0.35, 0]))
    start_pill = _pill(f"Start with {start_n} balls", C_SKY, bg="#E0F2FE", font_size=24).move_to(np.array([0, -1.15, 0]))
    scene.play(FadeIn(row, lag_ratio=0.12, shift=np.array([0, 0.4, 0])), FadeIn(start_pill), run_time=0.9)
    scene.wait(0.4)

    # Highlight & exit the last `take_n` balls smoothly to the right
    removed = balls[-take_n:]
    remaining = balls[:rem_n]
    hl_rings = VGroup(*[Circle(radius=0.7, color=C_RED, stroke_width=4).move_to(b.get_center()) for b in removed])
    scene.play(FadeIn(hl_rings), FadeOut(start_pill), run_time=0.4)
    take_pill = _pill(f"Remove {take_n} balls →", C_RED, bg="#FEE2E2", font_size=24).move_to(np.array([2.4, -1.15, 0]))
    scene.play(
        FadeIn(take_pill),
        *[b.animate.shift(np.array([5.5, 0.4, 0])).rotate(-2.5) for b in removed],
        FadeOut(hl_rings),
        run_time=1.05,
    )
    scene.remove(*removed)
    scene.play(FadeOut(take_pill), run_time=0.25)

    # Re-center remaining balls and count them
    spacing = 1.65
    start_x = -spacing * (rem_n - 1) / 2.0
    scene.play(
        *[b.animate.move_to(np.array([start_x + i * spacing, 0.4, 0])) for i, b in enumerate(remaining)],
        run_time=0.7,
    )
    for i, b in enumerate(remaining, start=1):
        badge = _count_badge(i, C_GREEN).next_to(b, np.array([0, 1, 0]), buff=0.18)
        scene.play(GrowFromCenter(badge), run_time=0.28)

    eq_pill = _pill(f"{start_n} − {take_n} = {rem_n} balls left", C_GREEN, bg="#DCFCE7", font_size=34, pad_x=0.75, pad_y=0.3)
    eq_pill.move_to(np.array([0, -1.95, 0]))
    scene.play(GrowFromCenter(eq_pill), run_time=0.65)
    scene.wait(1.1)


def _scene_obj_multiplication(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, GrowFromCenter, Text, VGroup

    groups, per_group = _parse_int_pair(ps.raw_text, r"[×x*]|groups of|times", (3, 4))
    groups = min(max(groups, 2), 4)
    per_group = min(max(per_group, 2), 6)
    total = groups * per_group

    _light_header(scene, "Multiplication · Groups", f"Equal Groups: {groups} × {per_group} = {total}", C_AMBER)

    baskets = VGroup(*[make_basket(scale=1.18) for _ in range(groups)])
    baskets.arrange(np.array([1, 0, 0]), buff=1.15).move_to(np.array([0, -0.05, 0]))
    scene.play(FadeIn(baskets, lag_ratio=0.15, shift=np.array([0, -0.4, 0])), run_time=0.85)

    for idx, basket in enumerate(baskets):
        cx, cy, _ = basket.get_center()
        cols = 2
        apples = VGroup()
        for k in range(per_group):
            r = k // cols
            c = k % cols
            ax = cx + (c - 0.5) * 0.58
            ay = cy + 0.5 + r * 0.5
            ap = make_apple(scale=0.62).move_to(np.array([ax, ay, 0]))
            apples.add(ap)
        scene.play(FadeIn(apples, shift=np.array([0, -0.5, 0]), lag_ratio=0.12), run_time=0.6)
        lbl = _pill(f"{per_group}", C_AMBER, bg="#FEF3C7", font_size=22, pad_x=0.35, pad_y=0.14).next_to(basket, np.array([0, -1, 0]), buff=0.16)
        scene.play(GrowFromCenter(lbl), run_time=0.25)

    repeated = " + ".join([str(per_group)] * groups)
    eq_top = Text(f"{repeated} = {total}", font_size=26, color=MUTED, weight="BOLD").move_to(np.array([0, -1.95, 0]))
    eq_pill = _pill(f"{groups} × {per_group} = {total} apples", C_AMBER, bg="#FEF3C7", font_size=34, pad_x=0.75, pad_y=0.28)
    eq_pill.move_to(np.array([0, -2.75, 0]))
    scene.play(FadeIn(eq_top), GrowFromCenter(eq_pill), run_time=0.75)
    scene.wait(1.1)


def _scene_obj_division(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, GrowFromCenter, VGroup

    total, people = _parse_int_pair(ps.raw_text, r"[÷/]|divided by|among|shared", (12, 3))
    people = min(max(people, 2), 4)
    total = min(max(total, people), 16)
    each = total // people

    _light_header(scene, "Division · Fair Sharing", f"Sharing Equally: {total} ÷ {people} = {each} each", C_VIOLET)

    # Top pool of chocolates
    chocs = [make_chocolate(scale=0.82) for _ in range(total)]
    pool = VGroup(*chocs).arrange_in_grid(rows=2 if total > 6 else 1, cols=math.ceil(total / (2 if total > 6 else 1)), buff=0.28)
    pool.move_to(np.array([0, 1.55, 0]))

    # Bottom row of colorful cartoon children
    child_colors = [C_BLUE, C_GREEN, C_VIOLET, C_PINK]
    kids = VGroup(*[make_child(color=child_colors[i % len(child_colors)], scale=0.95) for i in range(people)])
    kids.arrange(np.array([1, 0, 0]), buff=2.5 if people <= 3 else 1.8).move_to(np.array([0, -1.45, 0]))

    scene.play(FadeIn(pool, lag_ratio=0.05), FadeIn(kids, lag_ratio=0.15, shift=np.array([0, 0.3, 0])), run_time=0.9)
    scene.wait(0.3)

    # Distribute chocolates round-robin to each child
    anims = []
    for idx, ch in enumerate(chocs):
        owner_idx = idx % people
        slot = idx // people
        kx, ky, _ = kids[owner_idx].get_center()
        tx = kx + ((slot % 2) - 0.5) * 0.68
        ty = ky + 1.15 + (slot // 2) * 0.48
        anims.append(ch.animate.move_to(np.array([tx, ty, 0])).scale(0.88))

    # Animate in two crisp waves so viewers clearly follow equal sharing
    mid = max(1, len(anims) // 2)
    scene.play(*anims[:mid], run_time=0.95)
    scene.play(*anims[mid:], run_time=0.95)

    for kid in kids:
        b = _pill(f"{each} each", C_VIOLET, bg="#EDE9FE", font_size=20, pad_x=0.35, pad_y=0.14).next_to(kid, np.array([0, -1, 0]), buff=0.14)
        scene.play(GrowFromCenter(b), run_time=0.22)

    eq_pill = _pill(f"{total} ÷ {people} = {each} chocolates each", C_VIOLET, bg="#EDE9FE", font_size=30, pad_x=0.65, pad_y=0.24)
    eq_pill.move_to(np.array([0, 1.85, 0]))
    scene.play(GrowFromCenter(eq_pill), run_time=0.6)
    scene.wait(1.1)


def _scene_obj_boys_girls_bar(scene: Any, ps: ParsedScene) -> None:
    from manim import Axes, FadeIn, GrowFromCenter, Line, Rectangle, Text, VGroup

    m_boys = re.search(r"(\d+)\s*boys?", ps.raw_text, re.IGNORECASE)
    m_girls = re.search(r"(\d+)\s*girls?", ps.raw_text, re.IGNORECASE)
    n_boys = min(max(int(m_boys.group(1)), 1), 15) if m_boys else 10
    n_girls = min(max(int(m_girls.group(1)), 1), 15) if m_girls else 6
    diff = abs(n_boys - n_girls)

    _light_header(scene, "Bar Graph · Comparison", f"Boys ({n_boys}) vs Girls ({n_girls})", C_BLUE)

    # Left half: actual cartoon boys & girls groups
    boys_grp = VGroup(*[make_boy(color=C_BLUE, scale=0.48) for _ in range(n_boys)])
    boys_grp.arrange_in_grid(rows=2, cols=math.ceil(n_boys / 2), buff=(0.18, 0.22))
    boys_lbl = _pill(f"Boys: {n_boys}", C_BLUE, bg="#DBEAFE", font_size=20, pad_x=0.35, pad_y=0.14)
    boys_block = VGroup(boys_grp, boys_lbl).arrange(np.array([0, -1, 0]), buff=0.2)

    girls_grp = VGroup(*[make_girl(color=C_PINK, scale=0.48) for _ in range(n_girls)])
    girls_grp.arrange_in_grid(rows=2, cols=math.ceil(n_girls / 2), buff=(0.18, 0.22))
    girls_lbl = _pill(f"Girls: {n_girls}", C_PINK, bg="#FCE7F3", font_size=20, pad_x=0.35, pad_y=0.14)
    girls_block = VGroup(girls_grp, girls_lbl).arrange(np.array([0, -1, 0]), buff=0.2)

    left_col = VGroup(boys_block, girls_block).arrange(np.array([0, -1, 0]), buff=0.48)
    left_col.move_to(np.array([-3.3, -0.35, 0]))
    if left_col.width > 5.8:
        left_col.scale_to_fit_width(5.8)

    scene.play(FadeIn(boys_block, lag_ratio=0.05), FadeIn(girls_block, lag_ratio=0.05), run_time=1.0)

    # Right half: crisp light-theme Bar Graph growing from 0
    y_max = max(n_boys, n_girls, 10) + 2
    axes = Axes(
        x_range=[0, 3, 1],
        y_range=[0, y_max, 2],
        x_length=4.8,
        y_length=3.7,
        axis_config={"color": INK, "stroke_width": 3, "include_tip": True},
        y_axis_config={"include_numbers": True, "font_size": 18, "color": INK},
    ).move_to(np.array([3.3, -0.35, 0]))
    for num in axes.y_axis.numbers:
        num.set_color(INK)

    scene.play(FadeIn(axes), run_time=0.6)

    bar_w = 1.15
    bar_boys_h = axes.c2p(0, n_boys)[1] - axes.c2p(0, 0)[1]
    bar_girls_h = axes.c2p(0, n_girls)[1] - axes.c2p(0, 0)[1]

    bar_b = Rectangle(width=bar_w, height=0.04, color=C_BLUE, stroke_width=2.5).set_fill(C_BLUE, opacity=0.92)
    bar_b.move_to(np.array([axes.c2p(1, 0)[0], axes.c2p(0, 0)[1] + 0.02, 0]))
    bar_g = Rectangle(width=bar_w, height=0.04, color=C_PINK, stroke_width=2.5).set_fill(C_PINK, opacity=0.92)
    bar_g.move_to(np.array([axes.c2p(2, 0)[0], axes.c2p(0, 0)[1] + 0.02, 0]))

    target_b = Rectangle(width=bar_w, height=bar_boys_h, color=C_BLUE, stroke_width=2.5).set_fill(C_BLUE, opacity=0.92)
    target_b.move_to(np.array([axes.c2p(1, 0)[0], axes.c2p(0, 0)[1] + bar_boys_h / 2.0, 0]))
    target_g = Rectangle(width=bar_w, height=bar_girls_h, color=C_PINK, stroke_width=2.5).set_fill(C_PINK, opacity=0.92)
    target_g.move_to(np.array([axes.c2p(2, 0)[0], axes.c2p(0, 0)[1] + bar_girls_h / 2.0, 0]))

    val_b = Text(str(n_boys), font_size=24, color=C_BLUE, weight="BOLD").next_to(target_b, np.array([0, 1, 0]), buff=0.1)
    val_g = Text(str(n_girls), font_size=24, color=C_PINK, weight="BOLD").next_to(target_g, np.array([0, 1, 0]), buff=0.1)
    xl_b = Text("Boys", font_size=20, color=INK, weight="BOLD").next_to(axes.c2p(1, 0), np.array([0, -1, 0]), buff=0.18)
    xl_g = Text("Girls", font_size=20, color=INK, weight="BOLD").next_to(axes.c2p(2, 0), np.array([0, -1, 0]), buff=0.18)

    scene.play(
        bar_b.animate.become(target_b),
        bar_g.animate.become(target_g),
        FadeIn(val_b), FadeIn(val_g), FadeIn(xl_b), FadeIn(xl_g),
        run_time=1.0,
    )

    # Difference highlight bracket
    higher = max(n_boys, n_girls)
    lower = min(n_boys, n_girls)
    y_hi = axes.c2p(0, higher)[1]
    y_lo = axes.c2p(0, lower)[1]
    dash_line = Line(np.array([axes.c2p(1, 0)[0], y_lo, 0]), np.array([axes.c2p(2, 0)[0], y_lo, 0]), color=C_AMBER, stroke_width=3)
    diff_pill = _pill(f"Diff: {higher} − {lower} = {diff}", C_AMBER, bg="#FEF3C7", font_size=24, pad_x=0.5, pad_y=0.18)
    diff_pill.move_to(np.array([3.3, -2.85, 0]))
    scene.play(FadeIn(dash_line), GrowFromCenter(diff_pill), run_time=0.6)
    scene.wait(1.1)


def _scene_obj_car_speed_line(scene: Any, ps: ParsedScene) -> None:
    from manim import Axes, Create, DashedLine, Dot, FadeIn, Line, Rectangle, Text, UpdateFromAlphaFunc, VGroup

    points: list[DataPoint] = ps.data_points[:6] if len(ps.data_points) >= 3 else [
        DataPoint("8 AM", 20, "km/h"),
        DataPoint("9 AM", 30, "km/h"),
        DataPoint("10 AM", 50, "km/h"),
        DataPoint("11 AM", 40, "km/h"),
        DataPoint("12 PM", 60, "km/h"),
    ]
    n = len(points)
    max_v = max(p.value for p in points)
    y_max = int(math.ceil((max_v + 10) / 10.0) * 10)

    _light_header(scene, "Line Graph · Car Speed", "Speed Over Time (km/h)", C_TEAL)

    # Top main area: crisp Line Graph
    axes = Axes(
        x_range=[0, n + 0.5, 1],
        y_range=[0, y_max, 20],
        x_length=9.6,
        y_length=2.85,
        axis_config={"color": INK, "stroke_width": 3, "include_tip": True},
        y_axis_config={"include_numbers": True, "font_size": 17, "color": INK},
    ).move_to(np.array([0.0, 0.55, 0]))
    for num in axes.y_axis.numbers:
        num.set_color(INK)
    y_lbl = Text("km/h", font_size=18, color=MUTED, weight="BOLD").next_to(axes.y_axis, np.array([0, 1, 0]), buff=0.1)
    scene.play(Create(axes), FadeIn(y_lbl), run_time=0.65)

    coords = [axes.c2p(i + 1, p.value) for i, p in enumerate(points)]
    dots = VGroup()
    val_labels = VGroup()
    x_labels = VGroup()
    for i, (pt, c) in enumerate(zip(points, coords)):
        d = Dot(c, radius=0.1, color=C_RED)
        vl = Text(f"{int(pt.value)}", font_size=17, color=C_RED, weight="BOLD").next_to(d, np.array([0, 1, 0]), buff=0.12)
        xl = Text(pt.label, font_size=16, color=INK).next_to(axes.c2p(i + 1, 0), np.array([0, -1, 0]), buff=0.15)
        dots.add(d)
        val_labels.add(vl)
        x_labels.add(xl)

    # Bottom road strip with a real moving car (coupled wheel rotation!)
    road = Rectangle(width=12.6, height=0.85, color="#334155", stroke_width=0).set_fill("#334155", opacity=1.0).move_to(np.array([0, -2.55, 0]))
    lane = DashedLine(np.array([-6.0, -2.55, 0]), np.array([6.0, -2.55, 0]), color="#FACC15", stroke_width=4, dash_length=0.45)
    car, rear_wheel, front_wheel = make_car(color=C_BLUE, scale=0.66)
    start_x = -4.6
    end_x = 4.6
    car.move_to(np.array([start_x, -1.96, 0]))

    scene.play(FadeIn(road), Create(lane), FadeIn(car), FadeIn(x_labels), run_time=0.6)

    def _drive_to(seg_idx: int, alpha: float) -> None:
        seg_a = seg_idx / max(1, n - 1)
        seg_b = (seg_idx + 1) / max(1, n - 1)
        t = seg_a + (seg_b - seg_a) * alpha
        target_x = start_x + (end_x - start_x) * t
        prev_x = car.get_center()[0]
        dx = target_x - prev_x
        car.shift(np.array([dx, 0, 0]))
        rear_wheel.rotate(-dx * 2.6, about_point=rear_wheel.get_center())
        front_wheel.rotate(-dx * 2.6, about_point=front_wheel.get_center())

    scene.play(FadeIn(dots[0]), FadeIn(val_labels[0]), run_time=0.3)
    for i in range(n - 1):
        seg = Line(coords[i], coords[i + 1], color=C_TEAL, stroke_width=4.5)
        scene.play(
            Create(seg),
            FadeIn(dots[i + 1]),
            FadeIn(val_labels[i + 1]),
            UpdateFromAlphaFunc(car, lambda m, a, idx=i: _drive_to(idx, a)),
            run_time=0.65,
        )
    scene.wait(1.0)


def _scene_obj_fruit_pie(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, GrowFromCenter, Sector, Square, Text, VGroup

    data: list[DataPoint] = ps.data_points[:6] if len(ps.data_points) >= 3 else [
        DataPoint("Apple", 8),
        DataPoint("Banana", 5),
        DataPoint("Orange", 6),
        DataPoint("Mango", 10),
    ]
    total = float(sum(d.value for d in data))
    palette = [C_RED, "#EAB308", "#F97316", C_GREEN, C_VIOLET, C_BLUE]
    icon_builders = {
        "apple": lambda: make_apple(scale=0.36),
        "banana": lambda: make_banana(scale=0.36),
        "orange": lambda: make_orange(scale=0.36),
        "mango": lambda: make_mango(scale=0.36),
    }

    _light_header(scene, "Pie Chart · Parts of a Whole", f"Favorite Fruits (Total = {int(total)})", C_AMBER)

    # Large proportional pie chart on left
    radius = 2.05
    center = np.array([-2.4, -0.42, 0])
    angle_cursor = math.pi / 2.0
    sectors = VGroup()
    legend = VGroup()

    for idx, dp in enumerate(data):
        frac = dp.value / total
        pct = frac * 100.0
        sweep = frac * 2.0 * math.pi
        col = palette[idx % len(palette)]
        sec = Sector(
            radius=radius,
            start_angle=angle_cursor,
            angle=sweep,
            color="#FFFFFF",
            stroke_width=3,
        ).set_fill(col, opacity=0.95).shift(center)
        sectors.add(sec)

        mid_ang = angle_cursor + sweep / 2.0
        lbl_pos = center + np.array([math.cos(mid_ang) * radius * 0.62, math.sin(mid_ang) * radius * 0.62, 0])
        sec_txt = Text(f"{pct:.1f}%", font_size=17, color="#FFFFFF", weight="BOLD").move_to(lbl_pos)
        sec.add(sec_txt)

        # Legend row with fruit icon when available
        swatch = Square(side_length=0.28, color=col, stroke_width=0).set_fill(col, opacity=1.0)
        icon_fn = icon_builders.get(dp.label.lower())
        row_items = [swatch]
        if icon_fn:
            row_items.append(icon_fn())
        row_items.append(Text(f"{dp.label}: {int(dp.value)} ({pct:.2f}%)", font_size=22, color=INK, weight="BOLD"))
        legend.add(VGroup(*row_items).arrange(np.array([1, 0, 0]), buff=0.22))

        angle_cursor += sweep

    legend.arrange(np.array([0, -1, 0]), aligned_edge=np.array([-1, 0, 0]), buff=0.38).move_to(np.array([2.65, -0.35, 0]))
    total_pill = _pill(f"Total = {int(total)} · Sum = 100%", C_BLUE, bg="#DBEAFE", font_size=22).next_to(legend, np.array([0, -1, 0]), buff=0.45)

    for sec, row in zip(sectors, legend):
        scene.play(GrowFromCenter(sec), FadeIn(row, shift=np.array([0.3, 0, 0])), run_time=0.55)
    scene.play(FadeIn(total_pill), run_time=0.45)
    scene.wait(1.1)


def _scene_obj_pizza_fractions(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, GrowFromCenter, Line, Sector, Text, VGroup

    _light_header(scene, "Fractions · Pizza", "Understanding Equal Parts: 1/2 = 2/4 = 50%", C_AMBER)

    pizza_center = np.array([-2.8, -0.38, 0])
    pizza = make_pizza(scale=2.25).move_to(pizza_center)
    scene.play(GrowFromCenter(pizza), run_time=0.85)

    # First slice into 2 halves
    cut_v = Line(pizza_center + np.array([0, -2.05, 0]), pizza_center + np.array([0, 2.05, 0]), color=INK, stroke_width=5)
    scene.play(Create(cut_v), run_time=0.6)

    # Highlight left half
    half_sec = Sector(
        radius=1.95,
        start_angle=math.pi / 2.0,
        angle=math.pi,
        color=C_RED,
        stroke_width=5,
    ).set_fill(C_RED, opacity=0.32).shift(pizza_center)
    scene.play(FadeIn(half_sec), half_sec.animate.shift(np.array([-0.25, 0, 0])), run_time=0.8)

    # Right explanation card
    frac_card = _pill("1 / 2  =  50%", C_RED, bg="#FEF2F2", font_size=44, pad_x=0.8, pad_y=0.38).move_to(np.array([2.85, 0.75, 0]))
    desc1 = Text("Numerator (1) → shaded part", font_size=24, color=INK, weight="BOLD").move_to(np.array([2.85, -0.35, 0]))
    desc2 = Text("Denominator (2) → equal parts", font_size=24, color=MUTED, weight="BOLD").move_to(np.array([2.85, -0.95, 0]))
    scene.play(GrowFromCenter(frac_card), FadeIn(desc1), FadeIn(desc2), run_time=0.8)
    scene.wait(0.45)

    # Second cut into 4 quarters to show equivalence 1/2 = 2/4
    cut_h = Line(pizza_center + np.array([-2.05, 0, 0]), pizza_center + np.array([2.05, 0, 0]), color=INK, stroke_width=4)
    equiv_pill = _pill("1/2 = 2/4 = 0.5 = 50%", C_GREEN, bg="#DCFCE7", font_size=28, pad_x=0.65, pad_y=0.26).move_to(np.array([2.85, -1.95, 0]))
    scene.play(Create(cut_h), GrowFromCenter(equiv_pill), run_time=0.75)
    scene.wait(1.1)


def _scene_obj_garden_geometry(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, GrowFromCenter, Line, Rectangle, Text, VGroup

    m = re.search(r"(\d+)\s*m?\s*[×x*]\s*(\d+)\s*m?", ps.raw_text, re.IGNORECASE)
    length_m = int(m.group(1)) if m else 8
    width_m = int(m.group(2)) if m else 5
    length_m = min(max(length_m, 2), 12)
    width_m = min(max(width_m, 2), 8)
    area = length_m * width_m
    perimeter = 2 * (length_m + width_m)

    _light_header(scene, "Geometry · Garden", f"Area & Perimeter ({length_m} m × {width_m} m)", C_GREEN)

    # Large rectangular garden filling left/center
    gw, gh = 6.2, 3.85
    cx, cy = -1.6, -0.45
    garden = Rectangle(width=gw, height=gh, color="#15803D", stroke_width=5).set_fill("#86EFAC", opacity=0.82).move_to(np.array([cx, cy, 0]))

    # Decorative corner trees
    t_l = make_tree(scale=0.58).move_to(np.array([cx - gw / 2 - 0.55, cy + gh / 2 - 0.3, 0]))
    t_r = make_tree(scale=0.58).move_to(np.array([cx - gw / 2 - 0.55, cy - gh / 2 + 0.55, 0]))

    l_top = Text(f"Length = {length_m} m", font_size=24, color=INK, weight="BOLD").next_to(garden, np.array([0, 1, 0]), buff=0.16)
    w_right = Text(f"{width_m} m", font_size=24, color=INK, weight="BOLD").next_to(garden, np.array([1, 0, 0]), buff=0.16)
    scene.play(FadeIn(garden), FadeIn(t_l), FadeIn(t_r), FadeIn(l_top), FadeIn(w_right), run_time=0.85)

    # Trace Perimeter in bright orange
    perim_box = Rectangle(width=gw, height=gh, color=C_AMBER, stroke_width=9).move_to(np.array([cx, cy, 0]))
    p_card = _pill(f"Perimeter = {perimeter} m", C_AMBER, bg="#FEF3C7", font_size=24, pad_x=0.5, pad_y=0.22).move_to(np.array([4.05, 0.75, 0]))
    p_form = Text(f"2 × ({length_m} + {width_m}) = {perimeter}", font_size=20, color=MUTED, weight="BOLD").next_to(p_card, np.array([0, -1, 0]), buff=0.15)
    scene.play(Create(perim_box), GrowFromCenter(p_card), FadeIn(p_form), run_time=1.0)
    scene.wait(0.35)

    # Inner unit-square grid for Area
    grid_lines = VGroup()
    for i in range(1, length_m):
        x = cx - gw / 2 + (gw / length_m) * i
        grid_lines.add(Line(np.array([x, cy - gh / 2, 0]), np.array([x, cy + gh / 2, 0]), color="#15803D", stroke_width=1.4, stroke_opacity=0.6))
    for j in range(1, width_m):
        y = cy - gh / 2 + (gh / width_m) * j
        grid_lines.add(Line(np.array([cx - gw / 2, y, 0]), np.array([cx + gw / 2, y, 0]), color="#15803D", stroke_width=1.4, stroke_opacity=0.6))

    area_lbl = Text(f"{area} m²", font_size=48, color="#14532D", weight="BOLD").move_to(np.array([cx, cy, 0]))
    a_card = _pill(f"Area = {area} m²", C_GREEN, bg="#DCFCE7", font_size=24, pad_x=0.5, pad_y=0.22).move_to(np.array([4.05, -0.85, 0]))
    a_form = Text(f"{length_m} × {width_m} = {area}", font_size=20, color=MUTED, weight="BOLD").next_to(a_card, np.array([0, -1, 0]), buff=0.15)

    scene.play(Create(grid_lines), GrowFromCenter(area_lbl), GrowFromCenter(a_card), FadeIn(a_form), run_time=1.0)
    scene.wait(1.1)


def _scene_obj_student_stats(scene: Any, ps: ParsedScene) -> None:
    from manim import Axes, FadeIn, GrowFromCenter, Rectangle, Text, VGroup

    data: list[DataPoint] = ps.data_points[:6] if len(ps.data_points) >= 3 else [
        DataPoint("Amit", 75),
        DataPoint("Priya", 90),
        DataPoint("Raj", 65),
        DataPoint("Neha", 85),
        DataPoint("Sam", 80),
    ]
    vals = np.array([d.value for d in data], dtype=float)
    highest = float(np.max(vals))
    lowest = float(np.min(vals))
    total = float(np.sum(vals))
    mean = float(np.mean(vals))

    _light_header(scene, "Statistics · Student Marks", "Class Marks & Summary Stats", C_VIOLET)

    # Bar chart on left
    axes = Axes(
        x_range=[0, len(data) + 1, 1],
        y_range=[0, 105, 25],
        x_length=6.6,
        y_length=3.6,
        axis_config={"color": INK, "stroke_width": 3, "include_tip": True},
        y_axis_config={"include_numbers": True, "font_size": 17, "color": INK},
    ).move_to(np.array([-2.3, -0.45, 0]))
    for num in axes.y_axis.numbers:
        num.set_color(INK)
    scene.play(FadeIn(axes), run_time=0.6)

    bar_colors = [C_BLUE, C_GREEN, C_AMBER, C_VIOLET, C_PINK, C_TEAL]
    bars = VGroup()
    labels = VGroup()
    for i, dp in enumerate(data):
        bh = max(0.05, axes.c2p(0, dp.value)[1] - axes.c2p(0, 0)[1])
        col = C_GREEN if dp.value == highest else (C_RED if dp.value == lowest else bar_colors[i % len(bar_colors)])
        b = Rectangle(width=0.72, height=bh, color=col, stroke_width=2).set_fill(col, opacity=0.92)
        b.move_to(np.array([axes.c2p(i + 1, 0)[0], axes.c2p(0, 0)[1] + bh / 2.0, 0]))
        vt = Text(f"{int(dp.value)}", font_size=18, color=INK, weight="BOLD").next_to(b, np.array([0, 1, 0]), buff=0.08)
        xt = Text(dp.label[:8], font_size=16, color=INK).next_to(axes.c2p(i + 1, 0), np.array([0, -1, 0]), buff=0.16)
        bars.add(b)
        labels.add(VGroup(vt, xt))
    scene.play(FadeIn(bars, shift=np.array([0, 0.3, 0]), lag_ratio=0.12), FadeIn(labels), run_time=1.0)

    # Stats summary cards on right (NumPy-verified)
    cards = VGroup(
        _pill(f"Highest: {int(highest)}", C_GREEN, bg="#DCFCE7", font_size=22, pad_x=0.45, pad_y=0.2),
        _pill(f"Lowest: {int(lowest)}", C_RED, bg="#FEE2E2", font_size=22, pad_x=0.45, pad_y=0.2),
        _pill(f"Total: {int(total)}", C_BLUE, bg="#DBEAFE", font_size=22, pad_x=0.45, pad_y=0.2),
        _pill(f"Average: {mean:.1f}", C_VIOLET, bg="#EDE9FE", font_size=22, pad_x=0.45, pad_y=0.2),
    ).arrange(np.array([0, -1, 0]), buff=0.28).move_to(np.array([3.95, -0.4, 0]))
    scene.play(GrowFromCenter(cards[0]), run_time=0.3)
    scene.play(FadeIn(cards[1:], lag_ratio=0.18, shift=np.array([0.25, 0, 0])), run_time=0.8)
    scene.wait(1.1)


VISUAL_MATH_DISPATCH = {
    "obj_addition": _scene_obj_addition,
    "obj_subtraction": _scene_obj_subtraction,
    "obj_multiplication": _scene_obj_multiplication,
    "obj_division": _scene_obj_division,
    "obj_boys_girls_bar": _scene_obj_boys_girls_bar,
    "obj_car_speed_line": _scene_obj_car_speed_line,
    "obj_fruit_pie": _scene_obj_fruit_pie,
    "obj_pizza_fractions": _scene_obj_pizza_fractions,
    "obj_garden_geometry": _scene_obj_garden_geometry,
    "obj_student_stats": _scene_obj_student_stats,
}


def play_visual_math_scene(scene: Any, ps: ParsedScene) -> bool:
    """Render any bright 2D object-based educational scene. Returns True if handled."""
    fn = VISUAL_MATH_DISPATCH.get(ps.kind)
    if fn is None:
        return False
    _add_light_grid(scene)
    fn(scene, ps)
    return True
