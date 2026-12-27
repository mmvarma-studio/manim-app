"""Trusted Manim object and animation factory.

Zero arbitrary Python execution: only constructs whitelisted Manim objects
from Pydantic-validated SceneIR fields.
"""

from __future__ import annotations

import math
import os
import re
import shutil
from typing import Any

import numpy as np

from .scene_ir import (
    ArrowObject,
    CircleObject,
    DotObject,
    EquationObject,
    GraphObject,
    LineObject,
    RectangleObject,
    SceneAction,
    SceneIR,
    SceneObject,
    SquareObject,
    StickmanObject,
    TextObject,
    TriangleObject,
)


def latex_to_unicode(expr: str) -> str:
    """Clean fallback converter from simple LaTeX math into readable Unicode text."""
    out = expr
    out = re.sub(r"\\frac\{([^}]+)\}\{([^}]+)\}", r"(\1/\2)", out)
    out = re.sub(r"\\sqrt\{([^}]+)\}", r"√(\1)", out)
    out = out.replace("\\times", "×").replace("\\cdot", "·").replace("\\div", "÷")
    out = out.replace("\\pi", "π").replace("\\theta", "θ").replace("\\pm", "±")
    out = out.replace("^2", "²").replace("^3", "³")
    out = re.sub(r"\s+", " ", out).strip()
    return out


def is_latex_available() -> bool:
    """Check if LaTeX + dvisvgm are installed and enabled."""
    if os.environ.get("MANIM_DISABLE_LATEX") == "1":
        return False
    return bool(shutil.which("latex") and shutil.which("dvisvgm"))


def _direction_vec(direction: str | None) -> np.ndarray:
    from manim import DOWN, LEFT, ORIGIN, RIGHT, UP

    mapping = {
        "left": LEFT,
        "right": RIGHT,
        "up": UP,
        "down": DOWN,
        "center": ORIGIN,
        "forward": RIGHT,
        "backward": LEFT,
    }
    return mapping.get(direction or "right", RIGHT)


def _triangle_vertices(obj: TriangleObject) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    center = np.array(obj.position, dtype=float)
    if obj.rightTriangle:
        a = center + np.array([-obj.legB / 2.0, -obj.legA / 2.0, 0.0])
        b = a + np.array([obj.legB, 0.0, 0.0])
        c = a + np.array([0.0, obj.legA, 0.0])
        return a, b, c
    # Equilateral triangle centered at obj.position
    side = obj.sideLength
    h = side * math.sqrt(3) / 2.0
    p0 = center + np.array([-side / 2.0, -h / 3.0, 0.0])
    p1 = center + np.array([side / 2.0, -h / 3.0, 0.0])
    p2 = center + np.array([0.0, 2.0 * h / 3.0, 0.0])
    return p0, p1, p2


def build_mobject(obj: SceneObject) -> tuple[Any, dict[str, Any]]:
    """Build a Manim Mobject plus optional metadata (e.g., triangle vertices/right angle)."""
    from manim import (
        Arrow,
        Axes,
        Circle,
        Dot,
        Line,
        MathTex,
        Polygon,
        Rectangle,
        RightAngle,
        Square,
        Text,
        VGroup,
    )

    meta: dict[str, Any] = {}
    pos = np.array(obj.position, dtype=float)

    if isinstance(obj, CircleObject):
        mob = Circle(radius=obj.radius, color=obj.color, stroke_width=obj.strokeWidth)
        mob.set_fill(obj.color, opacity=obj.fillOpacity)
        mob.move_to(pos)
    elif isinstance(obj, SquareObject):
        mob = Square(side_length=obj.sideLength, color=obj.color, stroke_width=obj.strokeWidth)
        mob.set_fill(obj.color, opacity=obj.fillOpacity)
        mob.move_to(pos)
    elif isinstance(obj, RectangleObject):
        mob = Rectangle(
            width=obj.width,
            height=obj.height,
            color=obj.color,
            stroke_width=obj.strokeWidth,
        )
        mob.set_fill(obj.color, opacity=obj.fillOpacity)
        mob.move_to(pos)
    elif isinstance(obj, TriangleObject):
        v0, v1, v2 = _triangle_vertices(obj)
        mob = Polygon(v0, v1, v2, color=obj.color, stroke_width=obj.strokeWidth)
        mob.set_fill(obj.color, opacity=obj.fillOpacity)
        meta["vertices"] = (v0, v1, v2)
        meta["right_triangle"] = obj.rightTriangle
        if obj.showRightAngle and obj.rightTriangle:
            leg_horiz = Line(v0, v1)
            leg_vert = Line(v0, v2)
            ra = RightAngle(leg_horiz, leg_vert, length=0.32, color="#EAB308")
            meta["right_angle"] = ra
    elif isinstance(obj, LineObject):
        end = np.array(obj.endPosition, dtype=float)
        mob = Line(pos, end, color=obj.color, stroke_width=obj.strokeWidth)
    elif isinstance(obj, ArrowObject):
        end = np.array(obj.endPosition, dtype=float)
        mob = Arrow(pos, end, color=obj.color, stroke_width=obj.strokeWidth, buff=0)
    elif isinstance(obj, DotObject):
        mob = Dot(point=pos, radius=obj.radius, color=obj.color)
    elif isinstance(obj, TextObject):
        mob = Text(obj.text, font_size=obj.fontSize, color=obj.color)
        mob.move_to(pos)
    elif isinstance(obj, EquationObject):
        mob = None
        if is_latex_available():
            try:
                mob = MathTex(obj.latex, font_size=obj.fontSize, color=obj.color)
            except Exception:
                mob = None
        if mob is None:
            fallback = obj.fallbackText or latex_to_unicode(obj.latex)
            mob = Text(fallback, font_size=int(obj.fontSize * 0.78), color=obj.color)
        mob.move_to(pos)
    elif isinstance(obj, GraphObject):
        axes = Axes(
            x_range=[obj.xRange[0], obj.xRange[1], 1],
            y_range=[obj.yRange[0], obj.yRange[1], 1],
            x_length=6.0,
            y_length=4.0,
            tips=True,
        )
        axes.move_to(pos)
        # Safe static default function curve (Phase 4 adds expression evaluator)
        curve = axes.plot(lambda x: x, color=obj.color)
        mob = VGroup(axes, curve)
    elif isinstance(obj, StickmanObject):
        h = obj.height
        head = Circle(radius=h * 0.14, color=obj.color, stroke_width=obj.strokeWidth)
        head.move_to(pos + np.array([0, h * 0.36, 0]))
        torso = Line(
            pos + np.array([0, h * 0.22, 0]),
            pos + np.array([0, -h * 0.18, 0]),
            color=obj.color,
            stroke_width=obj.strokeWidth,
        )
        arms = Line(
            pos + np.array([-h * 0.26, h * 0.08, 0]),
            pos + np.array([h * 0.26, h * 0.08, 0]),
            color=obj.color,
            stroke_width=obj.strokeWidth,
        )
        leg_l = Line(
            pos + np.array([0, -h * 0.18, 0]),
            pos + np.array([-h * 0.22, -h * 0.5, 0]),
            color=obj.color,
            stroke_width=obj.strokeWidth,
        )
        leg_r = Line(
            pos + np.array([0, -h * 0.18, 0]),
            pos + np.array([h * 0.22, -h * 0.5, 0]),
            color=obj.color,
            stroke_width=obj.strokeWidth,
        )
        mob = VGroup(head, torso, arms, leg_l, leg_r)
    else:
        raise ValueError(f"Unsupported object type: {type(obj)}")

    if abs(obj.scale - 1.0) > 1e-4:
        mob.scale(obj.scale)

    return mob, meta


def _build_side_labels(meta: dict[str, Any], labels: tuple[str, str, str]) -> list[Any]:
    from manim import Text

    v0, v1, v2 = meta["vertices"]
    is_right = bool(meta.get("right_triangle"))
    centroid = (v0 + v1 + v2) / 3.0

    if is_right:
        # Edges matching Pythagorean labels: a (vertical v0-v2), b (horizontal v0-v1), c (hyp v1-v2)
        edges = [(v0, v2), (v0, v1), (v1, v2)]
    else:
        edges = [(v0, v2), (v0, v1), (v1, v2)]

    label_mobs = []
    colors = ["#38BDF8", "#22C55E", "#EAB308"]
    for idx, ((p_start, p_end), text_str) in enumerate(zip(edges, labels)):
        mid = (p_start + p_end) / 2.0
        outward = mid - centroid
        norm = np.linalg.norm(outward)
        if norm > 1e-6:
            outward = outward / norm
        else:
            outward = np.array([0.0, 1.0, 0.0])
        label_mob = Text(text_str, font_size=30, color=colors[idx % len(colors)])
        # Ensure labels clear edges cleanly based on their own bounding dimensions
        pad_x = abs(outward[0]) * (label_mob.width / 2.0 + 0.28)
        pad_y = abs(outward[1]) * (label_mob.height / 2.0 + 0.28)
        offset = np.array(
            [
                math.copysign(pad_x, outward[0]) if abs(outward[0]) > 1e-4 else 0.0,
                math.copysign(pad_y, outward[1]) if abs(outward[1]) > 1e-4 else 0.0,
                0.0,
            ]
        )
        label_mob.move_to(mid + offset)
        label_mobs.append(label_mob)
    return label_mobs


def play_scene_ir(scene: Any, scene_ir: SceneIR) -> None:
    """Execute a validated SceneIR on a Manim Scene instance using trusted primitives."""
    from manim import Circumscribe, Create, FadeIn, FadeOut, Indicate, Rotate, Transform, Write

    scene.camera.background_color = scene_ir.backgroundColor

    for spec in scene_ir.scenes:
        objects: dict[str, Any] = {}
        metas: dict[str, dict[str, Any]] = {}

        for obj in spec.objects:
            mob, meta = build_mobject(obj)
            objects[obj.id] = mob
            metas[obj.id] = meta

        for act in spec.actions:
            if act.delay > 0:
                scene.wait(act.delay)

            if act.type == "wait":
                scene.wait(act.duration)
                continue

            target = objects.get(act.targetId)
            meta = metas.get(act.targetId, {})
            if target is None:
                continue

            if act.type == "create":
                scene.play(Create(target), run_time=act.duration)
                if "right_angle" in meta:
                    scene.play(Create(meta["right_angle"]), run_time=0.35)
            elif act.type == "draw":
                if target.__class__.__name__ in {"Text", "MathTex"}:
                    scene.play(Write(target), run_time=act.duration)
                else:
                    scene.play(Create(target), run_time=act.duration)
                    if "right_angle" in meta:
                        scene.play(Create(meta["right_angle"]), run_time=0.35)
            elif act.type == "show":
                scene.play(FadeIn(target), run_time=act.duration)
            elif act.type in {"hide", "fade"}:
                scene.play(FadeOut(target), run_time=act.duration)
            elif act.type == "move":
                vec = _direction_vec(act.direction)
                dist = act.distance if act.distance is not None else 2.5
                if act.direction == "center":
                    scene.play(target.animate.move_to(vec), run_time=act.duration)
                else:
                    scene.play(target.animate.shift(vec * dist), run_time=act.duration)
            elif act.type == "rotate":
                angle_rad = math.radians(act.angleDeg if act.angleDeg is not None else 90.0)
                scene.play(Rotate(target, angle=angle_rad), run_time=act.duration)
            elif act.type == "scale":
                factor = act.factor if act.factor is not None else 1.4
                scene.play(target.animate.scale(factor), run_time=act.duration)
            elif act.type == "bounce":
                scene.play(target.animate.shift(_direction_vec("up") * 0.9), run_time=act.duration * 0.45)
                scene.play(target.animate.shift(_direction_vec("down") * 0.9), run_time=act.duration * 0.55)
            elif act.type == "transform" and act.targetObjectId:
                other = objects.get(act.targetObjectId)
                if other is not None:
                    scene.play(Transform(target, other), run_time=act.duration)
            elif act.type == "highlight":
                if target.__class__.__name__ in {"MathTex", "Text"}:
                    scene.play(Circumscribe(target, color="#EAB308"), run_time=act.duration)
                else:
                    scene.play(Indicate(target, color="#EAB308", scale_factor=1.06), run_time=act.duration)
            elif act.type == "label_sides":
                if "vertices" in meta:
                    labels = act.sideLabels or ("a", "b", "c")
                    label_mobs = _build_side_labels(meta, labels)
                    per_label = max(0.25, act.duration / len(label_mobs))
                    for lm in label_mobs:
                        scene.play(FadeIn(lm), run_time=per_label)

        scene.wait(spec.holdDuration)

        # Fade out between multiple scenes
        if len(scene_ir.scenes) > 1:
            scene.play(*[FadeOut(m) for m in scene.mobjects], run_time=0.5)
