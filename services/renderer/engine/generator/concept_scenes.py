"""Dynamic trusted Manim concept scene renderer (zero AI, zero arbitrary Python exec).

Maps analyzed AnalysisResult objects onto reusable procedural Manim VGroups
and native Manim animations, producing genuine educational MP4 videos.
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np

from app.encoder import encode_mp4
from app.runner import RenderCancelled, RenderError, WORK_BASE_DIR, _terminate_process_tree
from engine.analyzer.pipeline import AnalysisResult
from engine.objects.library import (
    make_apple,
    make_ball,
    make_banana,
    make_car,
    make_cloud,
    make_house,
    make_human,
    make_orange,
    make_sun,
)

STATIC_CONCEPT_RUNNER = '''"""Trusted static Manim concept scene wrapper. Never executes user code."""
from pathlib import Path
import json
import sys

RENDERER_ROOT = Path(__file__).resolve().parents[2]
if str(RENDERER_ROOT) not in sys.path:
    sys.path.insert(0, str(RENDERER_ROOT))

from manim import Scene
from engine.analyzer.pipeline import AnalysisResult
from engine.generator.concept_scenes import play_concept_scene


class ConceptScene(Scene):
    def construct(self) -> None:
        data = json.loads(Path(__file__).with_name("analysis.json").read_text(encoding="utf-8"))
        result = AnalysisResult(**data)
        play_concept_scene(self, result)
'''


def _build_countable_object(name: str, scale: float = 0.9) -> Any:
    if name == "banana":
        return make_banana(scale=scale)
    if name == "orange":
        return make_orange(scale=scale)
    if name == "ball":
        return make_ball(radius=0.35 * scale)
    if name == "house":
        return make_house(scale=0.55 * scale)
    return make_apple(scale=scale)


def _add_subtle_grid(scene: Any) -> Any:
    from manim import NumberPlane

    grid = NumberPlane(
        x_range=[-7, 7, 1],
        y_range=[-4, 4, 1],
        background_line_style={"stroke_color": "#1E293B", "stroke_width": 1, "stroke_opacity": 0.45},
        axis_config={"stroke_opacity": 0.0},
    )
    scene.add(grid)
    return grid


def _play_addition(scene: Any, res: AnalysisResult) -> None:
    from manim import Create, FadeIn, Indicate, Line, Text, VGroup, Write

    a, b = (res.quantities + [2, 2])[:2]
    total = a + b
    obj_name = res.primary_object if res.primary_object in {"apple", "banana", "orange", "ball"} else "apple"

    title = Text("Understanding Addition", font_size=40, color="#F8FAFC").to_edge(np.array([0, 1, 0]), buff=0.45)
    underline = Line(np.array([-2.8, 0, 0]), np.array([2.8, 0, 0]), color="#3B82F6", stroke_width=4).next_to(title, np.array([0, -1, 0]), buff=0.14)
    scene.play(Write(title), Create(underline), run_time=0.9)

    group_a = VGroup(*[_build_countable_object(obj_name, 0.85) for _ in range(a)]).arrange(np.array([1, 0, 0]), buff=0.28)
    group_a.move_to(np.array([-2.4, 0.4, 0]))
    lbl_a = Text(f"{a} {obj_name}{'s' if a != 1 else ''}", font_size=26, color="#FCA5A5").next_to(group_a, np.array([0, -1, 0]), buff=0.28)
    scene.play(FadeIn(group_a, shift=np.array([0, 0.25, 0])), FadeIn(lbl_a), run_time=0.9)

    plus_sign = Text("+", font_size=52, color="#EAB308").move_to(np.array([0, 0.4, 0]))
    group_b = VGroup(*[_build_countable_object(obj_name, 0.85) for _ in range(b)]).arrange(np.array([1, 0, 0]), buff=0.28)
    group_b.move_to(np.array([2.4, 0.4, 0]))
    lbl_b = Text(f"{b} more", font_size=26, color="#86EFAC").next_to(group_b, np.array([0, -1, 0]), buff=0.28)
    scene.play(FadeIn(plus_sign), FadeIn(group_b, shift=np.array([0, 0.25, 0])), FadeIn(lbl_b), run_time=0.95)
    scene.wait(0.4)

    # Combine both groups smoothly together
    combined = VGroup(*group_a, *group_b)
    target_row = combined.copy().arrange(np.array([1, 0, 0]), buff=0.32).move_to(np.array([0, 0.55, 0]))
    scene.play(
        plus_sign.animate.set_opacity(0),
        lbl_a.animate.set_opacity(0),
        lbl_b.animate.set_opacity(0),
        *[mob.animate.move_to(tgt.get_center()) for mob, tgt in zip(combined, target_row)],
        run_time=1.1,
    )

    # Count each item sequentially
    count_labels = VGroup()
    for idx, mob in enumerate(combined, start=1):
        num = Text(str(idx), font_size=30, color="#38BDF8").next_to(mob, np.array([0, -1, 0]), buff=0.22)
        count_labels.add(num)
        scene.play(Indicate(mob, color="#EAB308", scale_factor=1.15), FadeIn(num), run_time=0.4)

    eq = Text(f"{a} + {b} = {total}", font_size=58, color="#22C55E").move_to(np.array([0, -1.55, 0]))
    summary = Text(f"Altogether we have {total} {obj_name}{'s' if total != 1 else ''}!", font_size=28, color="#EAB308").move_to(np.array([0, -2.55, 0]))
    scene.play(Write(eq), run_time=0.9)
    scene.play(FadeIn(summary), run_time=0.6)
    scene.wait(1.2)


def _play_subtraction(scene: Any, res: AnalysisResult) -> None:
    from manim import Create, FadeIn, FadeOut, Indicate, Line, Text, VGroup, Write

    total, remove = (res.quantities + [5, 2])[:2]
    left = max(0, total - remove)
    obj_name = res.primary_object if res.primary_object in {"apple", "banana", "orange", "ball"} else "apple"

    title = Text("Understanding Subtraction", font_size=40, color="#F8FAFC").to_edge(np.array([0, 1, 0]), buff=0.45)
    underline = Line(np.array([-3.0, 0, 0]), np.array([3.0, 0, 0]), color="#EF4444", stroke_width=4).next_to(title, np.array([0, -1, 0]), buff=0.14)
    scene.play(Write(title), Create(underline), run_time=0.9)

    items = VGroup(*[_build_countable_object(obj_name, 0.85) for _ in range(total)]).arrange(np.array([1, 0, 0]), buff=0.35)
    items.move_to(np.array([0, 0.5, 0]))
    start_lbl = Text(f"Start with {total} {obj_name}s", font_size=28, color="#E2E8F0").move_to(np.array([0, -0.55, 0]))
    scene.play(FadeIn(items, lag_ratio=0.12), FadeIn(start_lbl), run_time=1.0)
    scene.wait(0.4)

    # Remove the last `remove` objects visibly
    to_remove = VGroup(*items[total - remove :])
    rem_lbl = Text(f"Take away {remove}", font_size=28, color="#FCA5A5").move_to(np.array([0, -0.55, 0]))
    scene.play(FadeOut(start_lbl), FadeIn(rem_lbl), run_time=0.5)
    for mob in to_remove:
        scene.play(Indicate(mob, color="#EF4444"), run_time=0.3)
    scene.play(FadeOut(to_remove, shift=np.array([0, 1.1, 0])), run_time=0.8)

    # Count remaining
    remaining = VGroup(*items[:left])
    scene.play(remaining.animate.arrange(np.array([1, 0, 0]), buff=0.4).move_to(np.array([0, 0.55, 0])), FadeOut(rem_lbl), run_time=0.7)
    nums = VGroup()
    for idx, mob in enumerate(remaining, start=1):
        n = Text(str(idx), font_size=30, color="#38BDF8").next_to(mob, np.array([0, -1, 0]), buff=0.22)
        nums.add(n)
        scene.play(Indicate(mob, color="#22C55E"), FadeIn(n), run_time=0.4)

    eq = Text(f"{total} - {remove} = {left}", font_size=58, color="#38BDF8").move_to(np.array([0, -1.55, 0]))
    summary = Text(f"{left} {obj_name}{'s' if left != 1 else ''} remain.", font_size=28, color="#EAB308").move_to(np.array([0, -2.55, 0]))
    scene.play(Write(eq), run_time=0.9)
    scene.play(FadeIn(summary), run_time=0.6)
    scene.wait(1.2)


def _play_multiplication(scene: Any, res: AnalysisResult) -> None:
    from manim import Create, FadeIn, RoundedRectangle, Text, VGroup, Write

    groups, per_group = (res.quantities + [3, 2])[:2]
    total = groups * per_group
    obj_name = res.primary_object if res.primary_object in {"apple", "banana", "orange", "ball"} else "apple"

    title = Text("Understanding Multiplication", font_size=38, color="#F8FAFC").to_edge(np.array([0, 1, 0]), buff=0.42)
    scene.play(Write(title), run_time=0.8)

    containers = VGroup()
    for g in range(groups):
        items = VGroup(*[_build_countable_object(obj_name, 0.55) for _ in range(per_group)]).arrange(np.array([1, 0, 0]), buff=0.18)
        frame = RoundedRectangle(width=max(1.8, items.width + 0.5), height=1.4, corner_radius=0.2, color="#38BDF8", stroke_width=3).set_fill("#0F172A", opacity=0.45)
        items.move_to(frame.get_center())
        lbl = Text(f"Group {g + 1} ({per_group})", font_size=20, color="#93C5FD").next_to(frame, np.array([0, -1, 0]), buff=0.16)
        containers.add(VGroup(frame, items, lbl))

    containers.arrange(np.array([1, 0, 0]), buff=0.45).move_to(np.array([0, 0.45, 0]))
    if containers.width > 12.2:
        containers.scale_to_fit_width(12.2)

    for grp in containers:
        scene.play(Create(grp[0]), FadeIn(grp[1], lag_ratio=0.1), FadeIn(grp[2]), run_time=0.65)

    rep_add = " + ".join([str(per_group)] * groups) + f" = {total}"
    add_text = Text(rep_add, font_size=34, color="#E2E8F0").move_to(np.array([0, -1.35, 0]))
    eq = Text(f"{groups} × {per_group} = {total}", font_size=56, color="#22C55E").move_to(np.array([0, -2.35, 0]))
    scene.play(Write(add_text), run_time=0.9)
    scene.play(Write(eq), run_time=0.9)
    scene.wait(1.3)


def _play_car_motion(scene: Any, res: AnalysisResult) -> None:
    from manim import Create, DashedLine, Line, Rectangle, Text, UpdateFromAlphaFunc, Write

    title = Text("Car Moving With Rotating Wheels", font_size=36, color="#F8FAFC").to_edge(np.array([0, 1, 0]), buff=0.45)
    scene.play(Write(title), run_time=0.7)

    road = Rectangle(width=15.0, height=1.2, color="#334155", stroke_width=0).set_fill("#1E293B", opacity=1.0).move_to(np.array([0, -1.45, 0]))
    road_top = Line(np.array([-7.5, -0.85, 0]), np.array([7.5, -0.85, 0]), color="#94A3B8", stroke_width=4)
    lane = DashedLine(np.array([-7.5, -1.45, 0]), np.array([7.5, -1.45, 0]), dash_length=0.5, color="#EAB308", stroke_width=3)
    scene.play(Create(road), Create(road_top), Create(lane), run_time=0.7)

    car, rear_wheel, front_wheel = make_car(color=res.color, scale=1.05)
    car.move_to(np.array([-4.4, -0.1, 0]))
    scene.play(Create(car), run_time=0.9)

    start_pos = car.get_center().copy()
    distance = 8.6
    last_alpha = {"val": 0.0}

    def drive_car(mob: Any, alpha: float) -> None:
        da = alpha - last_alpha["val"]
        last_alpha["val"] = alpha
        mob.move_to(start_pos + np.array([distance * alpha, 0.0, 0.0]))
        rear_wheel.rotate(-4 * math.pi * da, about_point=rear_wheel.get_center())
        front_wheel.rotate(-4 * math.pi * da, about_point=front_wheel.get_center())

    scene.play(UpdateFromAlphaFunc(car, drive_car), run_time=3.2)
    caption = Text("Forward motion + wheel rotation (rolling without slipping)", font_size=24, color="#38BDF8").to_edge(np.array([0, -1, 0]), buff=0.45)
    scene.play(Write(caption), run_time=0.7)
    scene.wait(1.0)


def _play_ball_bounce(scene: Any, res: AnalysisResult) -> None:
    from manim import Create, Line, Text, Write, rate_functions

    title = Text("Bouncing Ball on the Ground", font_size=36, color="#F8FAFC").to_edge(np.array([0, 1, 0]), buff=0.45)
    ground = Line(np.array([-6.0, -2.1, 0]), np.array([6.0, -2.1, 0]), color="#22C55E", stroke_width=6)
    ball = make_ball(color=res.color, radius=0.45).move_to(np.array([-3.2, 2.0, 0]))
    scene.play(Write(title), Create(ground), Create(ball), run_time=0.9)

    ground_y = -2.1 + 0.45
    heights = [2.0, 0.7, -0.25, -0.95]
    x_pos = -3.2
    for idx, h in enumerate(heights):
        x_mid = x_pos + 0.85
        scene.play(
            ball.animate.move_to(np.array([x_mid, ground_y, 0])),
            run_time=max(0.35, 0.65 - idx * 0.1),
            rate_func=rate_functions.ease_in_quad,
        )
        if idx < len(heights) - 1:
            next_h = heights[idx + 1]
            x_next = x_mid + 0.85
            scene.play(
                ball.animate.move_to(np.array([x_next, next_h, 0])),
                run_time=max(0.3, 0.55 - idx * 0.08),
                rate_func=rate_functions.ease_out_quad,
            )
            x_pos = x_next

    caption = Text("Gravity pulls down; each bounce loses some energy.", font_size=24, color="#EAB308").to_edge(np.array([0, -1, 0]), buff=0.45)
    scene.play(Write(caption), run_time=0.7)
    scene.wait(1.0)


def _play_human_walk(scene: Any, res: AnalysisResult) -> None:
    from manim import Create, Line, Text, UpdateFromAlphaFunc, Write

    title = Text("Human Walking", font_size=38, color="#F8FAFC").to_edge(np.array([0, 1, 0]), buff=0.45)
    ground = Line(np.array([-6.5, -1.78, 0]), np.array([6.5, -1.78, 0]), color="#64748B", stroke_width=4)
    scene.play(Write(title), Create(ground), run_time=0.8)

    human = make_human(scale=1.0)
    grp = human["group"].move_to(np.array([-4.0, -0.45, 0]))
    scene.play(Create(grp), run_time=0.9)

    start_pos = grp.get_center().copy()
    distance = 7.8

    def walk_update(mob: Any, alpha: float) -> None:
        # Bob slightly while translating horizontally
        bob = 0.08 * abs(math.sin(alpha * 4 * math.pi))
        mob.move_to(start_pos + np.array([distance * alpha, bob, 0.0]))
        phase = math.sin(alpha * 4 * math.pi)
        hip = human["torso"].get_bottom()
        shoulder = human["torso"].get_top() + np.array([0, -0.1, 0])
        # Reset limbs cleanly from current hip/shoulder anchor
        human["left_leg"].put_start_and_end_on(hip, hip + np.array([-0.42 * phase, -0.92, 0]))
        human["right_leg"].put_start_and_end_on(hip, hip + np.array([0.42 * phase, -0.92, 0]))
        human["left_arm"].put_start_and_end_on(shoulder, shoulder + np.array([0.36 * phase, -0.62, 0]))
        human["right_arm"].put_start_and_end_on(shoulder, shoulder + np.array([-0.36 * phase, -0.62, 0]))

    scene.play(UpdateFromAlphaFunc(grp, walk_update), run_time=3.2)

    caption = Text("Alternating leg and arm swing creates walking motion.", font_size=24, color="#38BDF8").to_edge(np.array([0, -1, 0]), buff=0.45)
    scene.play(Write(caption), run_time=0.7)
    scene.wait(1.0)


def _play_circle_to_square(scene: Any, res: AnalysisResult) -> None:
    from manim import Circle, Create, Indicate, Square, Text, Transform, Write

    title = Text("Circle Transforming into a Square", font_size=36, color="#F8FAFC").to_edge(np.array([0, 1, 0]), buff=0.45)
    circle = Circle(radius=1.55, color=res.color, stroke_width=6).set_fill(res.color, opacity=0.32)
    square = Square(side_length=2.85, color="#22C55E", stroke_width=6).set_fill("#22C55E", opacity=0.32)
    lbl_c = Text("Circle", font_size=30, color="#93C5FD").move_to(np.array([0, -2.55, 0]))
    lbl_s = Text("Square", font_size=30, color="#86EFAC").move_to(np.array([0, -2.55, 0]))

    scene.play(Write(title), Create(circle), Write(lbl_c), run_time=1.0)
    scene.wait(0.4)
    scene.play(Transform(circle, square), Transform(lbl_c, lbl_s), run_time=1.8)
    scene.play(Indicate(circle, color="#EAB308"), run_time=0.7)
    scene.wait(1.0)


def _play_water_cycle(scene: Any, res: AnalysisResult) -> None:
    from manim import Arrow, Create, FadeIn, Line, Rectangle, Text, VGroup, Write

    title = Text("The Water Cycle", font_size=40, color="#F8FAFC").to_edge(np.array([0, 1, 0]), buff=0.38)
    scene.play(Write(title), run_time=0.7)

    # Lake / ocean at bottom
    water = Rectangle(width=13.0, height=1.2, color="#0284C7", stroke_width=2).set_fill("#0284C7", opacity=0.78).move_to(np.array([0, -2.75, 0]))
    water_lbl = Text("Lake / Ocean", font_size=22, color="#E0F2FE").move_to(water.get_center())
    sun = make_sun(scale=0.85).move_to(np.array([-4.9, 2.0, 0]))
    cloud = make_cloud(color="#CBD5E1", scale=1.25).move_to(np.array([2.2, 2.05, 0]))

    scene.play(FadeIn(water), Write(water_lbl), FadeIn(sun), run_time=0.9)

    # 1. Evaporation
    evap_arrows = VGroup(
        Arrow(np.array([-2.6, -1.85, 0]), np.array([-1.9, 1.35, 0]), color="#38BDF8", stroke_width=5, buff=0.1),
        Arrow(np.array([-1.3, -1.85, 0]), np.array([-0.6, 1.35, 0]), color="#38BDF8", stroke_width=5, buff=0.1),
    )
    evap_lbl = Text("1. Evaporation", font_size=24, color="#38BDF8").move_to(np.array([-4.45, -0.25, 0]))
    scene.play(Create(evap_arrows), Write(evap_lbl), run_time=1.2)

    # 2. Condensation (label cleanly to the right of the cloud, clear of rain)
    cond_lbl = Text("2. Condensation", font_size=24, color="#E2E8F0").next_to(cloud, np.array([1, 0, 0]), buff=0.28)
    scene.play(FadeIn(cloud, shift=np.array([0.3, 0, 0])), Write(cond_lbl), run_time=1.0)

    # 3. Precipitation (rain)
    rain = VGroup(*[
        Line(np.array([1.25 + i * 0.44, 1.25, 0]), np.array([1.12 + i * 0.44, -1.95, 0]), color="#60A5FA", stroke_width=3)
        for i in range(5)
    ])
    prec_lbl = Text("3. Precipitation", font_size=24, color="#60A5FA").move_to(np.array([4.65, -0.25, 0]))
    scene.play(Create(rain, lag_ratio=0.15), Write(prec_lbl), run_time=1.2)

    # 4. Collection (clean bottom caption bar)
    coll_lbl = Text("4. Collection — water returns to the lake & the cycle repeats!", font_size=22, color="#EAB308").to_edge(np.array([0, -1, 0]), buff=0.2)
    scene.play(Write(coll_lbl), run_time=0.9)
    scene.wait(1.4)


def _play_topic_explainer(scene: Any, res: AnalysisResult) -> None:
    """Universal kinetic-typography explainer so ANY prompt produces a real Manim MP4."""
    from manim import Create, FadeIn, FadeOut, Line, RoundedRectangle, Text, Write

    title = Text(res.title, font_size=40, color="#F8FAFC")
    if title.width > 11.5:
        title.scale_to_fit_width(11.5)
    title.move_to(np.array([0, 2.5, 0]))
    bar = Line(np.array([-3.0, 0, 0]), np.array([3.0, 0, 0]), color=res.color, stroke_width=5).next_to(title, np.array([0, -1, 0]), buff=0.18)
    scene.play(Write(title), Create(bar), run_time=0.9)

    for beat in res.beats[:4]:
        card = RoundedRectangle(width=10.6, height=2.2, corner_radius=0.24, color=res.color, stroke_width=3).set_fill("#1E293B", opacity=0.72).move_to(np.array([0, -0.2, 0]))
        txt = Text(beat[:95], font_size=30, color="#F8FAFC")
        if txt.width > 9.8:
            txt.scale_to_fit_width(9.8)
        txt.move_to(card.get_center())
        scene.play(FadeIn(card, shift=np.array([0, 0.2, 0])), Write(txt), run_time=1.0)
        scene.wait(1.1)
        scene.play(FadeOut(card), FadeOut(txt), run_time=0.4)

    done = Text("Explained deterministically with Manim Studio", font_size=22, color="#94A3B8").move_to(np.array([0, -2.5, 0]))
    scene.play(FadeIn(done), run_time=0.6)
    scene.wait(0.8)


def _play_basic_shape(scene: Any, res: AnalysisResult) -> None:
    from manim import Circle, Create, Indicate, Square, Text, Triangle, Write

    title = Text(res.title, font_size=36, color="#F8FAFC").to_edge(np.array([0, 1, 0]), buff=0.45)
    if res.primary_object == "square":
        shape = Square(side_length=2.4, color=res.color, stroke_width=6).set_fill(res.color, opacity=0.3)
    elif res.primary_object == "triangle":
        shape = Triangle(color=res.color, stroke_width=6).set_fill(res.color, opacity=0.3).scale(1.6)
    else:
        shape = Circle(radius=1.4, color=res.color, stroke_width=6).set_fill(res.color, opacity=0.3)
    scene.play(Write(title), Create(shape), run_time=1.2)
    scene.play(Indicate(shape, color="#EAB308"), run_time=0.8)
    scene.wait(0.9)


def play_concept_scene(scene: Any, res: AnalysisResult) -> None:
    """Entry point invoked inside isolated Manim subprocess."""
    scene.camera.background_color = "#0F172A"
    _add_subtle_grid(scene)

    handlers = {
        "addition": _play_addition,
        "subtraction": _play_subtraction,
        "multiplication": _play_multiplication,
        "car_motion": _play_car_motion,
        "ball_bounce": _play_ball_bounce,
        "human_walk": _play_human_walk,
        "transform_circle_square": _play_circle_to_square,
        "water_cycle": _play_water_cycle,
        "basic_shape": _play_basic_shape,
        "topic_explainer": _play_topic_explainer,
    }
    handler = handlers.get(res.concept, _play_topic_explainer)
    handler(scene, res)


def render_concept_to_mp4(
    job_id: str,
    analysis: AnalysisResult,
    output_mp4: Path,
    *,
    width: int = 854,
    height: int = 480,
    fps: int = 15,
    timeout_sec: int = 120,
    cancel_event: threading.Event | None = None,
    on_stage: Callable[[str, int], None] | None = None,
) -> Path:
    """Render any analyzed concept in an isolated Manim subprocess + FFmpeg MP4."""
    work_dir = (WORK_BASE_DIR / f"concept_{job_id}").resolve()
    if work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    media_dir = work_dir / "media"

    try:
        if on_stage:
            on_stage("rendering", 40)

        (work_dir / "analysis.json").write_text(
            json.dumps(analysis.__dict__, indent=2) + "\n", encoding="utf-8"
        )
        scene_path = work_dir / "concept_scene.py"
        scene_path.write_text(STATIC_CONCEPT_RUNNER, encoding="utf-8")

        cmd = [
            sys.executable,
            "-m",
            "manim",
            "render",
            "--disable_caching",
            "--format=mp4",
            "--resolution",
            f"{width},{height}",
            "--fps",
            str(fps),
            "--media_dir",
            str(media_dir),
            "-o",
            "raw_scene.mp4",
            str(scene_path),
            "ConceptScene",
        ]

        log_path = work_dir / "render.log"
        with log_path.open("w", encoding="utf-8", errors="replace") as log_file:
            popen_kwargs: dict[str, object] = {
                "cwd": str(work_dir),
                "stdout": log_file,
                "stderr": subprocess.STDOUT,
                "env": {
                    **os.environ,
                    "PYTHONUNBUFFERED": "1",
                    "NO_COLOR": "1",
                    "RICH_FORCE_TERMINAL": "0",
                },
            }
            if os.name != "nt":
                popen_kwargs["start_new_session"] = True

            proc = subprocess.Popen(cmd, **popen_kwargs)  # type: ignore[arg-type]
            start = time.monotonic()
            while proc.poll() is None:
                if cancel_event and cancel_event.is_set():
                    _terminate_process_tree(proc)
                    raise RenderCancelled(f"Job {job_id} was cancelled.")
                if time.monotonic() - start > timeout_sec:
                    _terminate_process_tree(proc)
                    raise RenderError(f"Render timed out after {timeout_sec}s.")
                time.sleep(0.25)

        if proc.returncode != 0:
            tail = log_path.read_text(encoding="utf-8", errors="replace")[-1200:] if log_path.exists() else ""
            raise RenderError(f"Manim failed (exit {proc.returncode}): {tail}")

        candidates = list(media_dir.rglob("raw_scene.mp4")) or list(media_dir.rglob("*.mp4"))
        if not candidates:
            raise RenderError("Manim finished without producing an MP4 file.")

        raw_mp4 = max(candidates, key=lambda p: p.stat().st_size)

        if on_stage:
            on_stage("encoding", 85)

        encode_mp4(raw_mp4, output_mp4, width=width, height=height, fps=fps, background_hex="#0F172A")
        return output_mp4
    finally:
        if work_dir.exists():
            shutil.rmtree(work_dir, ignore_errors=True)
