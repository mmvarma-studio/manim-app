"""Reusable Manim Data Visualization & Charts Engine (zero AI / zero LLMs).

Renders real animated Bar Graphs, Horizontal Bar Graphs, Line Graphs,
proportional Pie Charts (Sectors with verified percentages), Pictographs,
Data Tables, Visual Practice props, and auto-visualized fallback scenes.
"""

from __future__ import annotations

import math
import random
from typing import Any

import numpy as np

from engine.analyzer.script_parser import DataPoint, ParsedScene
from engine.objects.library import (
    make_apple,
    make_ball,
    make_banana,
    make_book,
    make_car,
    make_cloud,
    make_house,
    make_human,
    make_mango,
    make_orange,
    make_sun,
)

BG_COLOR = "#0F172A"
TEXT_COLOR = "#F8FAFC"
MUTED = "#94A3B8"
GOLD = "#EAB308"
PALETTE = ["#EF4444", "#FACC15", "#F97316", "#22C55E", "#38BDF8", "#A855F7", "#EC4899"]

DEFAULT_FRUITS = [
    DataPoint("Apple", 8, "students"),
    DataPoint("Banana", 5, "students"),
    DataPoint("Orange", 6, "students"),
    DataPoint("Mango", 10, "students"),
]

DEFAULT_TEMPS = [
    DataPoint("8 AM", 20, "°C"),
    DataPoint("10 AM", 24, "°C"),
    DataPoint("12 PM", 30, "°C"),
    DataPoint("2 PM", 32, "°C"),
    DataPoint("4 PM", 28, "°C"),
    DataPoint("6 PM", 23, "°C"),
]


def _add_grid(scene: Any) -> None:
    from manim import NumberPlane

    grid = NumberPlane(
        x_range=[-7, 7, 1],
        y_range=[-4, 4, 1],
        background_line_style={"stroke_color": "#1E293B", "stroke_width": 1, "stroke_opacity": 0.4},
        axis_config={"stroke_opacity": 0.0},
    )
    scene.add(grid)


def _header(scene: Any, label: str, title_text: str, accent: str = "#38BDF8") -> None:
    from manim import Create, FadeIn, Line, Text, Write

    badge = Text(label.upper(), font_size=17, color=accent).to_edge(np.array([0, 1, 0]), buff=0.2)
    title = Text(title_text, font_size=34, color=TEXT_COLOR)
    if title.width > 12.2:
        title.scale_to_fit_width(12.2)
    title.next_to(badge, np.array([0, -1, 0]), buff=0.1)
    line = Line(np.array([-3.0, 0, 0]), np.array([3.0, 0, 0]), color=accent, stroke_width=3).next_to(title, np.array([0, -1, 0]), buff=0.09)
    scene.play(FadeIn(badge), Write(title), Create(line), run_time=0.8)


def _fruit_icon(name: str, scale: float = 0.7) -> Any:
    from engine.object_registry.svg_loader import load_contextual_icon

    low = name.lower()
    keyword_map = (
        ("apple", "apple"),
        ("banana", "banana"),
        ("orange", "orange"),
        ("mango", "mango"),
        ("pizza", "pizza"),
        ("cake", "cake"),
        ("chocolat", "chocolate"),
        ("book", "book"),
        ("ball", "ball"),
        ("car", "car"),
        ("bus", "bus"),
        ("bike", "bicycle"),
        ("bicycle", "bicycle"),
        ("train", "train"),
        ("plane", "airplane"),
        ("rocket", "rocket"),
        ("boat", "boat"),
        ("house", "house"),
        ("school", "school"),
        ("sun", "sun"),
        ("cloud", "cloud"),
        ("tree", "tree"),
        ("flower", "flower"),
        ("leaf", "leaf"),
        ("bird", "bird"),
        ("fish", "fish"),
        ("boy", "boy"),
        ("girl", "girl"),
        ("child", "child"),
        ("human", "human"),
        ("person", "human"),
        ("coin", "coin"),
        ("phone", "phone"),
        ("laptop", "laptop"),
        ("clock", "clock"),
    )
    for kw, oid in keyword_map:
        if kw in low:
            svg = load_contextual_icon(oid, height=max(0.32, 0.78 * scale))
            if svg is not None:
                return svg
    if "apple" in low:
        return make_apple(scale=scale)
    if "banana" in low:
        return make_banana(scale=scale)
    if "orange" in low:
        return make_orange(scale=scale)
    if "mango" in low:
        return make_mango(scale=scale)
    if "book" in low:
        return make_book(scale=scale)
    if "ball" in low:
        return make_ball(radius=0.32 * scale)
    if "car" in low:
        car, _, _ = make_car(scale=0.4 * scale)
        return car
    if "house" in low:
        return make_house(scale=0.45 * scale)
    if "sun" in low:
        return make_sun(scale=0.45 * scale)
    if "cloud" in low:
        return make_cloud(scale=0.45 * scale)
    if "human" in low or "person" in low:
        return make_human(scale=0.45 * scale)["group"]
    return make_ball(color=random.Random(hash(low) & 0xFFFF).choice(PALETTE), radius=0.28 * scale)


def _fruit_color(name: str, idx: int) -> str:
    low = name.lower()
    if "apple" in low:
        return "#EF4444"
    if "banana" in low:
        return "#FACC15"
    if "orange" in low:
        return "#F97316"
    if "mango" in low:
        return "#22C55E"
    if "red" in low:
        return "#EF4444"
    if "blue" in low:
        return "#3B82F6"
    if "green" in low:
        return "#22C55E"
    return PALETTE[idx % len(PALETTE)]


def _get_points(ps: ParsedScene, fallback: list[DataPoint]) -> list[DataPoint]:
    return ps.data_points if len(ps.data_points) >= 2 else fallback


def _mini_bar_group(points: list[DataPoint], w: float = 2.6, h: float = 1.65) -> Any:
    from manim import Line, Rectangle, VGroup

    max_v = max(p.value for p in points) or 1.0
    x_ax = Line(np.array([-w / 2, -h / 2, 0]), np.array([w / 2, -h / 2, 0]), color=MUTED, stroke_width=2)
    y_ax = Line(np.array([-w / 2, -h / 2, 0]), np.array([-w / 2, h / 2, 0]), color=MUTED, stroke_width=2)
    bars = VGroup()
    slot = w / (len(points) + 0.6)
    for i, p in enumerate(points):
        bh = max(0.12, (p.value / max_v) * (h * 0.85))
        bw = slot * 0.62
        bar = Rectangle(width=bw, height=bh, stroke_width=0).set_fill(_fruit_color(p.label, i), opacity=0.92)
        bar.move_to(np.array([-w / 2 + (i + 0.8) * slot, -h / 2 + bh / 2, 0]))
        bars.add(bar)
    return VGroup(x_ax, y_ax, bars)


def _mini_line_group(points: list[DataPoint], w: float = 2.6, h: float = 1.65) -> Any:
    from manim import Dot, Line, VMobject, VGroup

    min_v = min(p.value for p in points) - 2
    max_v = max(p.value for p in points) + 2
    span = max(1.0, max_v - min_v)
    x_ax = Line(np.array([-w / 2, -h / 2, 0]), np.array([w / 2, -h / 2, 0]), color=MUTED, stroke_width=2)
    y_ax = Line(np.array([-w / 2, -h / 2, 0]), np.array([-w / 2, h / 2, 0]), color=MUTED, stroke_width=2)
    coords = [
        np.array([-w / 2 + 0.25 + (i / max(1, len(points) - 1)) * (w - 0.5), -h / 2 + ((p.value - min_v) / span) * (h * 0.88), 0])
        for i, p in enumerate(points)
    ]
    poly = VMobject(color="#38BDF8", stroke_width=3).set_points_as_corners(coords)
    dots = VGroup(*[Dot(c, radius=0.06, color=GOLD) for c in coords])
    return VGroup(x_ax, y_ax, poly, dots)


def _mini_pie_group(points: list[DataPoint], radius: float = 0.82) -> Any:
    from manim import Sector, VGroup

    total = sum(p.value for p in points) or 1.0
    angle = math.pi / 2.0
    slices = VGroup()
    for i, p in enumerate(points):
        sweep = (p.value / total) * (2 * math.pi)
        sec = Sector(radius=radius, start_angle=angle, angle=-sweep, color=_fruit_color(p.label, i), fill_opacity=0.92, stroke_width=2, stroke_color=BG_COLOR)
        slices.add(sec)
        angle -= sweep
    return slices


def _mini_picto_group() -> Any:
    from manim import VGroup

    rows = VGroup()
    for i, (name, cnt) in enumerate([("apple", 4), ("banana", 2), ("orange", 3)]):
        row = VGroup(*[_fruit_icon(name, 0.36) for _ in range(cnt)]).arrange(np.array([1, 0, 0]), buff=0.14)
        rows.add(row)
    return rows.arrange(np.array([0, -1, 0]), aligned_edge=np.array([-1, 0, 0]), buff=0.18)


def _scene_chart_intro(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, Text, VGroup, Write

    _header(scene, "Scene 1 · Introduction", "Understanding Graphs & Charts", "#38BDF8")
    rng = random.Random(7)
    icons = [
        _fruit_icon("apple", 0.72),
        _fruit_icon("banana", 0.72),
        _fruit_icon("orange", 0.72),
        _fruit_icon("mango", 0.72),
        _fruit_icon("book", 0.78),
        _fruit_icon("book", 0.78),
        _fruit_icon("ball", 0.82),
        _fruit_icon("ball", 0.82),
        _fruit_icon("apple", 0.72),
    ]
    grp = VGroup(*icons)
    for mob in grp:
        mob.move_to(np.array([rng.uniform(-4.8, 4.8), rng.uniform(-1.1, 1.35), 0]))
    scene.play(FadeIn(grp, lag_ratio=0.1), run_time=1.0)
    scene.wait(0.35)

    # Organize scattered objects into 3 neat category rows
    fruits = VGroup(icons[0], icons[1], icons[2], icons[3], icons[8]).copy().arrange(np.array([1, 0, 0]), buff=0.35).move_to(np.array([0, 0.85, 0]))
    books = VGroup(icons[4], icons[5]).copy().arrange(np.array([1, 0, 0]), buff=0.45).move_to(np.array([-2.2, -0.55, 0]))
    balls = VGroup(icons[6], icons[7]).copy().arrange(np.array([1, 0, 0]), buff=0.45).move_to(np.array([2.2, -0.55, 0]))
    targets = [fruits[0], fruits[1], fruits[2], fruits[3], books[0], books[1], balls[0], balls[1], fruits[4]]
    scene.play(*[m.animate.move_to(t.get_center()) for m, t in zip(icons, targets)], run_time=1.3)

    cap = Text("Graphs organize raw objects & numbers into clear visual information.", font_size=24, color=GOLD).move_to(np.array([0, -2.35, 0]))
    scene.play(Write(cap), run_time=0.85)
    scene.wait(1.0)


def _scene_chart_data(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, RoundedRectangle, Text, VGroup, Write

    _header(scene, "Scene 2 · Data Table", "Understanding Data", "#22C55E")
    points = _get_points(ps, DEFAULT_FRUITS)

    table_bg = RoundedRectangle(width=7.8, height=3.8, corner_radius=0.22, color="#38BDF8", stroke_width=3).set_fill("#0F172A", opacity=0.72).move_to(np.array([0, -0.15, 0]))
    hdr = VGroup(
        Text("Category", font_size=24, color=GOLD).move_to(np.array([-1.6, 1.35, 0])),
        Text("Students", font_size=24, color=GOLD).move_to(np.array([2.0, 1.35, 0])),
    )
    scene.play(Create(table_bg), Write(hdr), run_time=0.8)

    for i, pt in enumerate(points[:5]):
        y = 0.65 - i * 0.72
        icon = _fruit_icon(pt.label, 0.48).move_to(np.array([-2.9, y, 0]))
        lbl = Text(pt.label, font_size=26, color=TEXT_COLOR).move_to(np.array([-1.3, y, 0]))
        val = Text(f"{int(pt.value)} {pt.unit or 'students'}", font_size=26, color=_fruit_color(pt.label, i)).move_to(np.array([2.0, y, 0]))
        scene.play(FadeIn(icon), Write(lbl), Write(val), run_time=0.58)

    note = Text(f"Total = {int(sum(p.value for p in points[:5]))} students surveyed", font_size=24, color=GOLD).move_to(np.array([0, -2.6, 0]))
    scene.play(Write(note), run_time=0.7)
    scene.wait(1.0)


def _scene_bar_graph(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, Indicate, Line, Rectangle, Text, VGroup, Write

    _header(scene, "Scene 3 · Bar Graph", "Vertical Bar Graph", "#3B82F6")
    points = _get_points(ps, DEFAULT_FRUITS)
    max_v = max(p.value for p in points) or 1.0
    min_v = min(p.value for p in points)

    origin = np.array([-4.0, -1.7, 0])
    x_len, y_len = 8.4, 3.6
    x_ax = Line(origin, origin + np.array([x_len, 0, 0]), color=TEXT_COLOR, stroke_width=3)
    y_ax = Line(origin, origin + np.array([0, y_len, 0]), color=TEXT_COLOR, stroke_width=3)
    y_lbl = Text("Number of Students", font_size=20, color=MUTED).rotate(math.pi / 2).next_to(y_ax, np.array([-1, 0, 0]), buff=0.28)
    x_lbl = Text("Fruits", font_size=20, color=MUTED).move_to(np.array([0.2, -2.65, 0]))
    scene.play(Create(x_ax), Create(y_ax), FadeIn(y_lbl), FadeIn(x_lbl), run_time=0.8)

    bars = []
    slot = (x_len - 0.8) / len(points)
    for i, pt in enumerate(points):
        bh = (pt.value / max_v) * (y_len - 0.55)
        bw = slot * 0.58
        x = origin[0] + 0.65 + (i + 0.5) * slot
        bar = Rectangle(width=bw, height=max(0.05, bh), color=_fruit_color(pt.label, i), stroke_width=2).set_fill(_fruit_color(pt.label, i), opacity=0.9)
        bar.move_to(np.array([x, origin[1] + bh / 2.0, 0]))
        cat = Text(pt.label, font_size=21, color=TEXT_COLOR).move_to(np.array([x, origin[1] - 0.35, 0]))
        val = Text(str(int(pt.value)), font_size=24, color=GOLD).next_to(bar, np.array([0, 1, 0]), buff=0.12)
        scene.play(FadeIn(bar, shift=np.array([0, 0.35, 0])), FadeIn(cat), Write(val), run_time=0.55)
        bars.append((pt, bar))

    tallest = max(bars, key=lambda t: t[0].value)
    shortest = min(bars, key=lambda t: t[0].value)
    note = Text(
        f"Tallest: {tallest[0].label} ({int(tallest[0].value)})  ·  Shortest: {shortest[0].label} ({int(shortest[0].value)})",
        font_size=22,
        color=GOLD,
    ).to_edge(np.array([0, -1, 0]), buff=0.18)
    scene.play(Indicate(tallest[1], color=GOLD), Indicate(shortest[1], color="#38BDF8"), Write(note), run_time=0.95)
    scene.wait(1.0)


def _scene_hbar_graph(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, Line, Rectangle, Text, Write

    _header(scene, "Scene 4 · Horizontal Bar", "Horizontal Bar Graph", "#F97316")
    points = _get_points(ps, DEFAULT_FRUITS)
    max_v = max(p.value for p in points) or 1.0

    origin = np.array([-3.3, -1.65, 0])
    x_len, y_len = 7.8, 3.6
    y_ax = Line(origin, origin + np.array([0, y_len, 0]), color=TEXT_COLOR, stroke_width=3)
    x_ax = Line(origin, origin + np.array([x_len, 0, 0]), color=TEXT_COLOR, stroke_width=3)
    scene.play(Create(y_ax), Create(x_ax), run_time=0.7)

    slot = (y_len - 0.3) / len(points)
    for i, pt in enumerate(points):
        bw = (pt.value / max_v) * (x_len - 0.8)
        bh = slot * 0.56
        y = origin[1] + y_len - 0.35 - (i + 0.5) * slot
        bar = Rectangle(width=max(0.05, bw), height=bh, color=_fruit_color(pt.label, i), stroke_width=2).set_fill(_fruit_color(pt.label, i), opacity=0.9)
        bar.move_to(np.array([origin[0] + bw / 2.0, y, 0]))
        cat = Text(pt.label, font_size=22, color=TEXT_COLOR).next_to(y_ax, np.array([-1, 0, 0]), buff=0.25).set_y(y)
        val = Text(str(int(pt.value)), font_size=24, color=GOLD).next_to(bar, np.array([1, 0, 0]), buff=0.16)
        scene.play(FadeIn(cat), FadeIn(bar, shift=np.array([0.4, 0, 0])), Write(val), run_time=0.55)

    cap = Text("Same exact data — horizontal bars make long category labels easy to read!", font_size=21, color=GOLD).to_edge(np.array([0, -1, 0]), buff=0.22)
    scene.play(Write(cap), run_time=0.8)
    scene.wait(1.0)


def _scene_line_graph(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, Dot, FadeIn, Line, Text, Write

    _header(scene, "Scene 5 · Line Graph", "Temperature During a Day (Line Graph)", "#38BDF8")
    points = _get_points(ps, DEFAULT_TEMPS)
    min_v = min(p.value for p in points) - 2
    max_v = max(p.value for p in points) + 2
    span = max(1.0, max_v - min_v)

    origin = np.array([-4.6, -1.65, 0])
    x_len, y_len = 9.2, 3.6
    x_ax = Line(origin, origin + np.array([x_len, 0, 0]), color=TEXT_COLOR, stroke_width=3)
    y_ax = Line(origin, origin + np.array([0, y_len, 0]), color=TEXT_COLOR, stroke_width=3)
    scene.play(Create(x_ax), Create(y_ax), run_time=0.7)

    coords = []
    for i, pt in enumerate(points):
        x = origin[0] + 0.55 + (i / max(1, len(points) - 1)) * (x_len - 1.1)
        y = origin[1] + ((pt.value - min_v) / span) * (y_len - 0.5)
        pos = np.array([x, y, 0])
        coords.append(pos)
        xl = Text(pt.label, font_size=19, color=MUTED).move_to(np.array([x, origin[1] - 0.34, 0]))
        dot = Dot(pos, radius=0.1, color=GOLD)
        vl = Text(f"{int(pt.value)}{pt.unit or '°C'}", font_size=18, color="#38BDF8").next_to(dot, np.array([0, 1, 0]), buff=0.14)
        if i > 0:
            seg = Line(coords[i - 1], pos, color="#38BDF8", stroke_width=4)
            scene.play(Create(seg), FadeIn(dot), FadeIn(xl), Write(vl), run_time=0.52)
        else:
            scene.play(FadeIn(dot), FadeIn(xl), Write(vl), run_time=0.52)

    cap = Text("Line graphs show rising and falling changes over time.", font_size=22, color=GOLD).to_edge(np.array([0, -1, 0]), buff=0.22)
    scene.play(Write(cap), run_time=0.8)
    scene.wait(1.0)


def _scene_pie_chart(scene: Any, ps: ParsedScene) -> None:
    from manim import Create, FadeIn, Sector, Square, Text, VGroup, Write

    _header(scene, "Scene 6 · Pie Chart", "Proportional Pie Chart", "#A855F7")
    points = _get_points(ps, DEFAULT_FRUITS)
    total = sum(p.value for p in points) or 1.0

    center = np.array([-2.3, -0.15, 0])
    radius = 1.95
    angle = math.pi / 2.0
    legend = VGroup()

    for i, pt in enumerate(points):
        col = _fruit_color(pt.label, i)
        sweep = (pt.value / total) * (2 * math.pi)
        pct = (pt.value / total) * 100.0
        sec = Sector(
            radius=radius,
            start_angle=angle,
            angle=-sweep,
            color=col,
            fill_opacity=0.92,
            stroke_width=3,
            stroke_color=BG_COLOR,
        ).move_arc_center_to(center)
        angle -= sweep

        swatch = Square(side_length=0.28, color=col, stroke_width=0).set_fill(col, opacity=0.95)
        entry = Text(f"{pt.label}: {int(pt.value)}  ({pct:.2f}%)", font_size=23, color=TEXT_COLOR)
        row = VGroup(swatch, entry).arrange(np.array([1, 0, 0]), buff=0.22)
        legend.add(row)
        scene.play(Create(sec), run_time=0.65)

    legend.arrange(np.array([0, -1, 0]), aligned_edge=np.array([-1, 0, 0]), buff=0.35).move_to(np.array([2.9, 0.0, 0]))
    tot_lbl = Text(f"Total = {int(total)} students  (100%)", font_size=22, color=GOLD).move_to(np.array([2.9, -1.9, 0]))
    cap = Text("Pie charts show each category as part of a whole.", font_size=21, color=MUTED).to_edge(np.array([0, -1, 0]), buff=0.2)
    scene.play(FadeIn(legend, lag_ratio=0.15), Write(tot_lbl), Write(cap), run_time=1.0)
    scene.wait(1.1)


def _scene_pictograph(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, Text, VGroup, Write

    _header(scene, "Scene 7 · Pictograph", "Pictograph (1 icon = 1 student)", "#22C55E")
    points = _get_points(ps, DEFAULT_FRUITS)
    key = Text("Key:  1 fruit icon = 1 student", font_size=21, color=GOLD).move_to(np.array([0, 1.5, 0]))
    scene.play(Write(key), run_time=0.65)

    for i, pt in enumerate(points[:4]):
        y = 0.72 - i * 0.82
        cnt = min(10, max(1, int(round(pt.value))))
        lbl = Text(pt.label, font_size=23, color=TEXT_COLOR).move_to(np.array([-4.9, y, 0]))
        icons = VGroup(*[_fruit_icon(pt.label, 0.44) for _ in range(cnt)]).arrange(np.array([1, 0, 0]), buff=0.16)
        icons.next_to(np.array([-3.7, y, 0]), np.array([1, 0, 0]), buff=0.0).set_y(y)
        num = Text(f"= {cnt}", font_size=24, color=_fruit_color(pt.label, i)).next_to(icons, np.array([1, 0, 0]), buff=0.28)
        scene.play(Write(lbl), FadeIn(icons, lag_ratio=0.07), Write(num), run_time=0.7)

    scene.wait(1.1)


def _scene_compare(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, RoundedRectangle, Text, VGroup, Write

    _header(scene, "Scene 8 · Comparison", "Comparing 4 Graph Types", "#38BDF8")
    cards_spec = [
        ("1. Bar Graph", "Comparing categories", _mini_bar_group(DEFAULT_FRUITS), np.array([-3.1, 0.75, 0])),
        ("2. Line Graph", "Changes over time", _mini_line_group(DEFAULT_TEMPS), np.array([3.1, 0.75, 0])),
        ("3. Pie Chart", "Parts of a whole", _mini_pie_group(DEFAULT_FRUITS, 0.72), np.array([-3.1, -1.75, 0])),
        ("4. Pictograph", "Pictures represent counts", _mini_picto_group(), np.array([3.1, -1.75, 0])),
    ]
    for title_s, sub_s, viz, pos in cards_spec:
        box = RoundedRectangle(width=5.4, height=2.25, corner_radius=0.18, color="#334155", stroke_width=2).set_fill("#1E293B", opacity=0.55).move_to(pos)
        viz.move_to(pos + np.array([-1.25, 0, 0]))
        if viz.width > 2.4:
            viz.scale_to_fit_width(2.4)
        t = Text(title_s, font_size=22, color=GOLD).move_to(pos + np.array([1.25, 0.35, 0]))
        s = Text(sub_s, font_size=17, color=MUTED).move_to(pos + np.array([1.25, -0.25, 0]))
        scene.play(FadeIn(box), FadeIn(viz), Write(t), FadeIn(s), run_time=0.68)
    scene.wait(1.2)


def _scene_interpret(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, FadeOut, Text, Write

    _header(scene, "Scene 9 · Interpret", "Reading & Interpreting Graphs", "#EAB308")
    mini = _mini_bar_group(DEFAULT_FRUITS, w=3.2, h=2.0).move_to(np.array([-3.5, -0.1, 0]))
    lbl = Text("Apple(8)  Banana(5)\nOrange(6)  Mango(10)", font_size=18, color=MUTED).next_to(mini, np.array([0, -1, 0]), buff=0.25)
    scene.play(FadeIn(mini), FadeIn(lbl), run_time=0.75)

    qas = [
        ("Most popular fruit?", "Mango (10 students)"),
        ("Least popular fruit?", "Banana (5 students)"),
        ("Apples + Oranges?", "8 + 6 = 14 students"),
        ("Mango percentage?", "10 / 29 ≈ 34.48%"),
    ]
    for q, a in qas:
        qt = Text(q, font_size=28, color=TEXT_COLOR).move_to(np.array([2.2, 0.55, 0]))
        at = Text(a, font_size=30, color="#22C55E").move_to(np.array([2.2, -0.45, 0]))
        scene.play(Write(qt), run_time=0.55)
        scene.wait(0.45)
        scene.play(FadeIn(at, shift=np.array([0, 0.18, 0])), run_time=0.5)
        scene.wait(0.55)
        scene.play(FadeOut(qt), FadeOut(at), run_time=0.25)


def _scene_chart_practice(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, FadeOut, Text, VGroup, Write

    _header(scene, "Scene 10 · Practice", "Interactive Practice Questions", "#22C55E")

    # Q1: Red/Blue/Green balls
    q1 = Text("Q1: Shop sells 5 red, 8 blue, 3 green balls. Which sells most?", font_size=23, color=TEXT_COLOR).move_to(np.array([0, 1.35, 0]))
    balls_bar = _mini_bar_group([DataPoint("Red", 5), DataPoint("Blue", 8), DataPoint("Green", 3)], w=4.2, h=2.0).move_to(np.array([0, -0.2, 0]))
    a1 = Text("Answer: Blue balls (8)", font_size=28, color="#38BDF8").move_to(np.array([0, -2.05, 0]))
    scene.play(Write(q1), FadeIn(balls_bar), run_time=0.8)
    scene.wait(0.8)
    scene.play(Write(a1), run_time=0.55)
    scene.wait(0.7)
    scene.play(FadeOut(VGroup(q1, balls_bar, a1)), run_time=0.3)

    # Q2: Plant growth line graph
    q2 = Text("Q2: Plant grows 2cm, 4cm, 7cm over 3 weeks. Best graph?", font_size=23, color=TEXT_COLOR).move_to(np.array([0, 1.35, 0]))
    growth = _mini_line_group([DataPoint("W1", 2), DataPoint("W2", 4), DataPoint("W3", 7)], w=4.2, h=2.0).move_to(np.array([0, -0.2, 0]))
    a2 = Text("Answer: Line Graph (growth over time)", font_size=28, color="#22C55E").move_to(np.array([0, -2.05, 0]))
    scene.play(Write(q2), FadeIn(growth), run_time=0.8)
    scene.wait(0.8)
    scene.play(Write(a2), run_time=0.55)
    scene.wait(0.7)
    scene.play(FadeOut(VGroup(q2, growth, a2)), run_time=0.3)

    # Q3: Cricket pie chart
    q3 = Text("Q3: 10 of 20 students like cricket. What percentage?", font_size=23, color=TEXT_COLOR).move_to(np.array([0, 1.35, 0]))
    pie = _mini_pie_group([DataPoint("Cricket", 10), DataPoint("Other", 10)], radius=1.0).move_to(np.array([0, -0.15, 0]))
    a3 = Text("Answer: (10 / 20) × 100 = 50%", font_size=28, color=GOLD).move_to(np.array([0, -2.05, 0]))
    scene.play(Write(q3), FadeIn(pie), run_time=0.8)
    scene.wait(0.8)
    scene.play(Write(a3), run_time=0.55)
    scene.wait(0.9)


def _scene_chart_summary(scene: Any, ps: ParsedScene) -> None:
    from manim import FadeIn, Text, VGroup, Write

    _header(scene, "Scene 11 · Summary", "Understanding Graphs & Charts", GOLD)
    mini_row = VGroup(
        VGroup(_mini_bar_group(DEFAULT_FRUITS, 2.1, 1.4), Text("Bar", font_size=19, color=TEXT_COLOR)).arrange(np.array([0, -1, 0]), buff=0.14),
        VGroup(_mini_line_group(DEFAULT_TEMPS, 2.1, 1.4), Text("Line", font_size=19, color=TEXT_COLOR)).arrange(np.array([0, -1, 0]), buff=0.14),
        VGroup(_mini_pie_group(DEFAULT_FRUITS, 0.68), Text("Pie", font_size=19, color=TEXT_COLOR)).arrange(np.array([0, -1, 0]), buff=0.14),
        VGroup(_mini_picto_group(), Text("Pictograph", font_size=19, color=TEXT_COLOR)).arrange(np.array([0, -1, 0]), buff=0.14),
    ).arrange(np.array([1, 0, 0]), buff=0.72).move_to(np.array([0, 0.2, 0]))
    scene.play(FadeIn(mini_row, lag_ratio=0.15), run_time=1.2)

    msg = Text("Graphs turn numbers into visual information.", font_size=30, color=GOLD).move_to(np.array([0, -2.0, 0]))
    scene.play(Write(msg), run_time=1.0)
    scene.wait(1.3)


def play_chart_scene(scene: Any, ps: ParsedScene) -> bool:
    """Returns True if ps was handled by a chart/data scene renderer."""
    dispatch = {
        "chart_intro": _scene_chart_intro,
        "chart_data": _scene_chart_data,
        "chart_bar": _scene_bar_graph,
        "chart_hbar": _scene_hbar_graph,
        "chart_line": _scene_line_graph,
        "chart_pie": _scene_pie_chart,
        "chart_pictograph": _scene_pictograph,
        "chart_compare": _scene_compare,
        "chart_interpret": _scene_interpret,
        "chart_practice": _scene_chart_practice,
        "chart_summary": _scene_chart_summary,
    }
    fn = dispatch.get(ps.kind)
    if fn is None:
        return False
    scene.camera.background_color = BG_COLOR
    _add_grid(scene)
    fn(scene, ps)
    return True


def play_visual_generic(scene: Any, ps: ParsedScene) -> None:
    """Auto-visualizing fallback for ANY arbitrary prompt/scene (never plain text only)."""
    from manim import FadeIn, Text, VGroup, Write

    scene.camera.background_color = BG_COLOR
    _add_grid(scene)

    # If the scene contains parsed data points (table or key:value numbers), render a real Bar Graph!
    if len(ps.data_points) >= 2:
        _scene_bar_graph(scene, ps)
        return

    _header(scene, f"Scene {ps.scene_index + 1}", ps.title, "#38BDF8")

    # Show matching procedural Manim objects if mentioned anywhere in the text!
    low = ps.raw_text.lower()
    matched_icons = []
    for kw in ("apple", "banana", "orange", "mango", "ball", "book", "car", "house", "sun", "cloud", "human"):
        if kw in low:
            matched_icons.append(_fruit_icon(kw, 0.72))
    if matched_icons:
        icon_row = VGroup(*matched_icons[:5]).arrange(np.array([1, 0, 0]), buff=0.45).move_to(np.array([0, 0.85, 0]))
        scene.play(FadeIn(icon_row, shift=np.array([0, 0.2, 0]), lag_ratio=0.12), run_time=0.9)

    lines = ps.equations[:3] or ps.bullets[:4] or [ps.raw_text[:95]]
    y_target = -0.75 if matched_icons else -0.15
    mobs = VGroup()
    for l in lines:
        t = Text(l[:84], font_size=26, color=TEXT_COLOR)
        if t.width > 11.4:
            t.scale_to_fit_width(11.4)
        mobs.add(t)
    mobs.arrange(np.array([0, -1, 0]), buff=0.36).move_to(np.array([0, y_target, 0]))
    scene.play(FadeIn(mobs, lag_ratio=0.18), run_time=1.0)
    scene.wait(1.3)
