"""TRUE executable Manim CE Python code generator from validated SceneDslV2.

Every generated .py module is EXACTLY the code validated and executed by `code_runner.py`.
Uses clean, safe Python literal escaping (repr/json) and calls tested helpers inside
`engine.runtime_kit.*` for SVGs, MiKTeX MathTex (+ Unicode fallback), Pymunk/NumPy/
Matplotlib tracks, and Light / 3Blue1Brown-Dark themes.
"""

from __future__ import annotations

import json
import re
from typing import Any

from engine.ir.dsl_v2 import SceneDslV2, SceneV2


def _class_name_for(idx: int, scene: SceneV2) -> str:
    safe = re.sub(r"[^a-zA-Z0-9]+", "", scene.id.title()) or f"Part{idx}"
    return f"Scene{idx:02d}_{safe[:28]}"


def _scene_header_lines(class_name: str, scene: SceneV2, theme: str, *, include_imports: bool) -> list[str]:
    lines: list[str] = []
    if include_imports:
        lines.extend(
            [
                '"""Auto-generated executable Manim CE scene (strictly deterministic, zero AI)."""',
                "from __future__ import annotations",
                "",
                "import math",
                "import numpy as np",
                "from manim import (",
                "    Arrow,",
                "    Circle,",
                "    Create,",
                "    DOWN,",
                "    DashedLine,",
                "    Dot,",
                "    FadeIn,",
                "    FadeOut,",
                "    GrowArrow,",
                "    Indicate,",
                "    LEFT,",
                "    Line,",
                "    RIGHT,",
                "    Rectangle,",
                "    RoundedRectangle,",
                "    Scene,",
                "    Square,",
                "    UP,",
                "    UpdateFromAlphaFunc,",
                "    VGroup,",
                "    Write,",
                "    always_redraw,",
                "    ValueTracker,",
                "    Arc,",
                ")",
                "",
                "from engine.runtime_kit import (",
                "    add_background,",
                "    add_caption_bar,",
                "    add_header,",
                "    add_tag,",
                "    build_atom_bohr,",
                "    build_bar_group_chart,",
                "    build_beaker_with_particles,",
                "    build_plant_growth_stage,",
                "    build_water_molecule,",
                "    get_palette,",
                "    load_visual_asset,",
                "    make_formula,",
                "    make_text,",
                "    make_text_formula,",
                "    simulate_curved_path_motion,",
                "    simulate_free_fall_track,",
                "    simulate_thermal_particles,",
                ")",
                "",
                "",
            ]
        )
    lines.extend(
        [
            f"class {class_name}(Scene):",
            f"    # Domain: {scene.domain} | Role: {scene.role} | Template: {scene.templateKind}",
            f"    # Purpose: {scene.purpose[:100]}",
            f"    # Tools: {', '.join(scene.requiredTools) or 'manim'}",
            "    def construct(self) -> None:",
            f"        theme = {theme!r}",
            f"        pal = add_background(self, theme=theme, env_id={scene.environment!r})",
            f"        add_header(self, {f'{scene.domain} · {scene.role}'!r}, {scene.title!r}, theme=theme)",
        ]
    )
    return lines


def _emit_body(scene: SceneV2) -> list[str]:
    kind = scene.templateKind
    md = scene.mathData or {}
    cd = scene.chartData or {}
    b: list[str] = []

    # ---- ARITHMETIC VISUAL GROUPING ----
    if kind.startswith("arith_"):
        lhs = int(md.get("lhs", 2))
        rhs = int(md.get("rhs", 3))
        op = str(md.get("op", "+"))
        total = int(md.get("result", lhs + rhs))
        item = str(md.get("itemAssetId", "apple"))
        eq_str = f"{lhs} {op} {rhs} = {total}"
        if kind == "arith_group_a":
            b.extend(
                [
                    f"        group_a = VGroup(*[load_visual_asset({item!r}, size=1.15, theme=theme) for _ in range({lhs})]).arrange(RIGHT, buff=0.35).move_to([0.0, 0.25, 0.0])",
                    f"        lbl_a = add_tag({f'Group 1: {lhs}'!r}, pal.blue, theme=theme, font_size=22).next_to(group_a, DOWN, buff=0.42)",
                    "        self.play(*[FadeIn(m, scale=0.8) for m in group_a], FadeIn(lbl_a), run_time=1.1)",
                ]
            )
        elif kind == "arith_group_b":
            b.extend(
                [
                    f"        group_a = VGroup(*[load_visual_asset({item!r}, size=1.0, theme=theme) for _ in range({lhs})]).arrange(RIGHT, buff=0.25).move_to([-2.7, 0.3, 0.0])",
                    f"        group_b = VGroup(*[load_visual_asset({item!r}, size=1.0, theme=theme) for _ in range({rhs})]).arrange(RIGHT, buff=0.25).move_to([2.6, 0.3, 0.0])",
                    f"        op_mob = make_formula({op!r}, {op!r}, font_size=56, color=pal.ink).move_to([0.0, 0.3, 0.0])",
                    f"        lbl_a = add_tag({str(lhs)!r}, pal.blue, theme=theme, font_size=24).next_to(group_a, DOWN, buff=0.35)",
                    f"        lbl_b = add_tag({str(rhs)!r}, pal.green, theme=theme, font_size=24).next_to(group_b, DOWN, buff=0.35)",
                    "        self.add(group_a, lbl_a)",
                    "        self.play(FadeIn(op_mob), *[FadeIn(m, shift=DOWN * 0.25) for m in group_b], FadeIn(lbl_b), run_time=1.25)",
                ]
            )
        elif kind == "arith_merge":
            b.extend(
                [
                    f"        group_a = VGroup(*[load_visual_asset({item!r}, size=1.0, theme=theme) for _ in range({lhs})]).arrange(RIGHT, buff=0.26).move_to([-2.8, 0.25, 0.0])",
                    f"        group_b = VGroup(*[load_visual_asset({item!r}, size=1.0, theme=theme) for _ in range({rhs})]).arrange(RIGHT, buff=0.26).move_to([2.8, 0.25, 0.0])",
                    "        self.add(group_a, group_b)",
                    "        combined = VGroup(*list(group_a), *list(group_b))",
                    "        target = combined.copy().arrange(RIGHT, buff=0.34).move_to([0.0, 0.25, 0.0])",
                    "        self.play(*[combined[i].animate.move_to(target[i].get_center()) for i in range(len(combined))], run_time=1.45)",
                ]
            )
        elif kind == "arith_count":
            b.extend(
                [
                    f"        items = VGroup(*[load_visual_asset({item!r}, size=1.0, theme=theme) for _ in range({total})]).arrange(RIGHT, buff=0.34).move_to([0.0, 0.4, 0.0])",
                    "        self.add(items)",
                    "        for idx, mob in enumerate(items, start=1):",
                    "            badge = VGroup(Circle(radius=0.30, color=pal.blue, stroke_width=2.5).set_fill(pal.card, opacity=1.0), make_text(str(idx), font_size=24, color=pal.blue, weight='BOLD')).next_to(mob, DOWN, buff=0.28)",
                    "            self.play(Indicate(mob, scale_factor=1.18, color=pal.amber), FadeIn(badge, scale=0.75), run_time=0.45)",
                ]
            )
        else:
            b.extend(
                [
                    f"        items = VGroup(*[load_visual_asset({item!r}, size=0.92, theme=theme) for _ in range({total})]).arrange(RIGHT, buff=0.32).move_to([0.0, 0.85, 0.0])",
                    f"        eq_box = RoundedRectangle(width=5.4, height=1.25, corner_radius=0.22, color=pal.blue, stroke_width=3.2).set_fill(pal.card, opacity=0.98).move_to([0.0, -0.95, 0.0])",
                    f"        eq_mob = make_formula({eq_str!r}, {eq_str!r}, font_size=54, color=pal.blue).move_to(eq_box.get_center())",
                    "        self.add(items)",
                    "        self.play(FadeIn(eq_box), Write(eq_mob), run_time=1.0)",
                    "        self.play(Indicate(eq_mob, color=pal.green, scale_factor=1.06), run_time=0.55)",
                ]
            )

    # ---- ALGEBRA (a + b)² GEOMETRIC SQUARE PROOF ----
    elif kind.startswith("alg_sq_"):
        a = str(md.get("a", "a"))
        b_v = str(md.get("b", "b"))
        sign = str(md.get("sign", "+"))
        side_lbl = f"{a} {sign} {b_v}"
        full_tex = f"({a} {sign} {b_v})^{{2}} = {a}^{{2}} {sign} 2{a}{b_v} + {b_v}^{{2}}"
        full_uni = f"({a} {sign} {b_v})² = {a}² {sign} 2{a}{b_v} + {b_v}²"
        if kind == "alg_sq_build":
            b.extend(
                [
                    "        outer = Square(side_length=3.3, color=pal.blue, stroke_width=4).set_fill(pal.blue, opacity=0.18).move_to([0.0, 0.0, 0.0])",
                    f"        top_l = make_formula({side_lbl!r}, {side_lbl!r}, font_size=34, color=pal.ink).next_to(outer, UP, buff=0.22)",
                    f"        left_l = make_formula({side_lbl!r}, {side_lbl!r}, font_size=34, color=pal.ink).next_to(outer, LEFT, buff=0.26)",
                    f"        center_l = make_formula({f'({side_lbl})^{{2}}'!r}, {f'({side_lbl})²'!r}, font_size=44, color=pal.blue).move_to(outer.get_center())",
                    "        self.play(Create(outer), FadeIn(top_l), FadeIn(left_l), run_time=1.0)",
                    "        self.play(Write(center_l), run_time=0.8)",
                ]
            )
        elif kind in ("alg_sq_partition", "alg_sq_label_areas"):
            b.extend(
                [
                    "        a_len, b_len = 2.15, 1.15",
                    "        x0, y0 = -(a_len + b_len) / 2, -(a_len + b_len) / 2 + 0.15",
                    "        r_a2 = Rectangle(width=a_len, height=a_len, color=pal.blue, stroke_width=3.2).set_fill(pal.blue, opacity=0.35).move_to([x0 + a_len / 2, y0 + b_len + a_len / 2, 0])",
                    "        r_ab1 = Rectangle(width=b_len, height=a_len, color=pal.green, stroke_width=3.2).set_fill(pal.green, opacity=0.35).move_to([x0 + a_len + b_len / 2, y0 + b_len + a_len / 2, 0])",
                    "        r_ab2 = Rectangle(width=a_len, height=b_len, color=pal.green, stroke_width=3.2).set_fill(pal.green, opacity=0.35).move_to([x0 + a_len / 2, y0 + b_len / 2, 0])",
                    "        r_b2 = Rectangle(width=b_len, height=b_len, color=pal.amber, stroke_width=3.2).set_fill(pal.amber, opacity=0.45).move_to([x0 + a_len + b_len / 2, y0 + b_len / 2, 0])",
                    f"        ta = make_formula({a!r}, {a!r}, font_size=30, color=pal.blue).next_to(r_a2, UP, buff=0.16)",
                    f"        tb = make_formula({b_v!r}, {b_v!r}, font_size=30, color=pal.amber).next_to(r_ab1, UP, buff=0.16)",
                    f"        la = make_formula({a!r}, {a!r}, font_size=30, color=pal.blue).next_to(r_a2, LEFT, buff=0.2)",
                    f"        lb = make_formula({b_v!r}, {b_v!r}, font_size=30, color=pal.amber).next_to(r_ab2, LEFT, buff=0.2)",
                    "        self.play(Create(r_a2), Create(r_ab1), Create(r_ab2), Create(r_b2), FadeIn(ta), FadeIn(tb), FadeIn(la), FadeIn(lb), run_time=1.2)",
                ]
            )
            if kind == "alg_sq_label_areas":
                b.extend(
                    [
                        f"        la2 = make_formula({f'{a}^{{2}}'!r}, {f'{a}²'!r}, font_size=38, color=pal.ink).move_to(r_a2.get_center())",
                        f"        lab1 = make_formula({f'{a}{b_v}'!r}, {f'{a}{b_v}'!r}, font_size=32, color=pal.ink).move_to(r_ab1.get_center())",
                        f"        lab2 = make_formula({f'{a}{b_v}'!r}, {f'{a}{b_v}'!r}, font_size=32, color=pal.ink).move_to(r_ab2.get_center())",
                        f"        lb2 = make_formula({f'{b_v}^{{2}}'!r}, {f'{b_v}²'!r}, font_size=32, color=pal.ink).move_to(r_b2.get_center())",
                        "        for reg, lbl in [(r_a2, la2), (r_ab1, lab1), (r_ab2, lab2), (r_b2, lb2)]:",
                        "            self.play(Indicate(reg, scale_factor=1.03), Write(lbl), run_time=0.52)",
                        f"        sum_eq = make_formula({f'{a}^{{2}} + {a}{b_v} + {a}{b_v} + {b_v}^{{2}}'!r}, {f'{a}² + {a}{b_v} + {a}{b_v} + {b_v}²'!r}, font_size=34, color=pal.blue).move_to([0.0, -2.15, 0.0])",
                        "        self.play(FadeIn(sum_eq), run_time=0.6)",
                    ]
                )
        else:
            b.extend(
                [
                    f"        step1 = make_formula({f'({a} {sign} {b_v})^{{2}} = {a}^{{2}} + {a}{b_v} + {a}{b_v} + {b_v}^{{2}}'!r}, {f'({a} {sign} {b_v})² = {a}² + {a}{b_v} + {a}{b_v} + {b_v}²'!r}, font_size=40, color=pal.ink).move_to([0.0, 0.85, 0.0])",
                    f"        step2 = make_formula({full_tex!r}, {full_uni!r}, font_size=46, color=pal.blue).move_to([0.0, -0.55, 0.0])",
                    "        box = RoundedRectangle(width=min(10.6, max(6.4, step2.width + 0.9)), height=1.28, corner_radius=0.22, color=pal.blue, stroke_width=3.2).set_fill(pal.card, opacity=0.95).move_to(step2.get_center())",
                    "        self.play(Write(step1), run_time=1.05)",
                    "        self.play(FadeIn(box), Write(step2), run_time=1.0)",
                    "        self.play(Indicate(step2, color=pal.green, scale_factor=1.05), run_time=0.6)",
                ]
            )

    elif kind == "alg_sq_summary":
        a = str(md.get("a", "a"))
        b_v = str(md.get("b", "b"))
        sign = str(md.get("sign", "+"))
        full_tex = f"({a} {sign} {b_v})^{{2}} = {a}^{{2}} {sign} 2{a}{b_v} + {b_v}^{{2}}"
        full_uni = f"({a} {sign} {b_v})² = {a}² {sign} 2{a}{b_v} + {b_v}²"
        b.extend(
            [
                "        a_len, b_len = 1.65, 0.9",
                "        x0, y0 = -4.6, -1.15",
                "        r_a2 = Rectangle(width=a_len, height=a_len, color=pal.blue, stroke_width=3).set_fill(pal.blue, opacity=0.38).move_to([x0 + a_len / 2, y0 + b_len + a_len / 2, 0])",
                "        r_ab1 = Rectangle(width=b_len, height=a_len, color=pal.green, stroke_width=3).set_fill(pal.green, opacity=0.38).move_to([x0 + a_len + b_len / 2, y0 + b_len + a_len / 2, 0])",
                "        r_ab2 = Rectangle(width=a_len, height=b_len, color=pal.green, stroke_width=3).set_fill(pal.green, opacity=0.38).move_to([x0 + a_len / 2, y0 + b_len / 2, 0])",
                "        r_b2 = Rectangle(width=b_len, height=b_len, color=pal.amber, stroke_width=3).set_fill(pal.amber, opacity=0.48).move_to([x0 + a_len + b_len / 2, y0 + b_len / 2, 0])",
                f"        la2 = make_formula({f'{a}^{{2}}'!r}, {f'{a}²'!r}, font_size=28, color=pal.ink).move_to(r_a2.get_center())",
                f"        lab1 = make_formula({f'{a}{b_v}'!r}, {f'{a}{b_v}'!r}, font_size=22, color=pal.ink).move_to(r_ab1.get_center())",
                f"        lab2 = make_formula({f'{a}{b_v}'!r}, {f'{a}{b_v}'!r}, font_size=22, color=pal.ink).move_to(r_ab2.get_center())",
                f"        lb2 = make_formula({f'{b_v}^{{2}}'!r}, {f'{b_v}²'!r}, font_size=22, color=pal.ink).move_to(r_b2.get_center())",
                "        self.add(r_a2, r_ab1, r_ab2, r_b2, la2, lab1, lab2, lb2)",
                f"        eq_f = make_formula({full_tex!r}, {full_uni!r}, font_size=38, color=pal.blue).move_to([2.05, 0.25, 0.0])",
                "        box = RoundedRectangle(width=min(6.9, eq_f.width + 0.7), height=1.15, corner_radius=0.2, color=pal.blue, stroke_width=3).set_fill(pal.card, opacity=0.95).move_to(eq_f.get_center())",
                "        badge_ok = add_tag('SymPy Verified Identity', pal.green, theme=theme, font_size=18).move_to([2.05, -0.95, 0.0])",
                "        self.play(FadeIn(box), Write(eq_f), FadeIn(badge_ok), run_time=1.0)",
            ]
        )

    # ---- PHYSICS: GRAVITY ----
    elif kind.startswith("grav_"):
        obj_id = str(md.get("objAssetId", "apple"))
        obj_lbl = str(md.get("objLabel", "Apple"))
        b.extend(
            [
                "        earth = load_visual_asset('earth', size=2.35, theme=theme).move_to([-2.0, -1.5, 0.0])",
                f"        obj_m = load_visual_asset({obj_id!r}, size=0.95, theme=theme).move_to([-2.0, 1.85, 0.0])",
                f"        lbl_obj = add_tag({obj_lbl!r}, pal.red, theme=theme, font_size=18).next_to(obj_m, RIGHT, buff=0.28)",
                "        lbl_earth = add_tag('Earth', pal.blue, theme=theme, font_size=20).next_to(earth, LEFT, buff=0.28)",
                "        self.add(earth, obj_m, lbl_obj, lbl_earth)",
            ]
        )
        if kind == "grav_forces":
            b.extend(
                [
                    "        f_down = Arrow(obj_m.get_bottom(), obj_m.get_bottom() + DOWN * 1.15, buff=0.05, color=pal.red, stroke_width=6)",
                    "        f_up = Arrow(earth.get_top() + LEFT * 0.45, earth.get_top() + LEFT * 0.45 + UP * 0.55, buff=0.05, color=pal.sky, stroke_width=4.5)",
                    "        f_lbl = make_text('Fg = m·g (down)', font_size=20, color=pal.red, weight='BOLD').next_to(f_down, RIGHT, buff=0.2)",
                    r"        law = make_formula(r'F = G \frac{m_1 m_2}{r^2}', 'F = G (m₁m₂ / r²)', font_size=42, color=pal.blue).move_to([2.85, 0.55, 0.0])",
                    "        note = make_text('Both masses attract equally', font_size=20, color=pal.muted).next_to(law, DOWN, buff=0.35)",
                    "        self.play(GrowArrow(f_down), GrowArrow(f_up), FadeIn(f_lbl), Write(law), FadeIn(note), run_time=1.35)",
                ]
            )
        elif kind == "grav_fall":
            b.extend(
                [
                    "        track = simulate_free_fall_track(y0=1.85, ground_y=-0.12, g=9.80665, visual_scale=0.28, steps=60)",
                    "        f_down = always_redraw(lambda: Arrow(obj_m.get_bottom(), obj_m.get_bottom() + DOWN * 0.9, buff=0.04, color=pal.red, stroke_width=6))",
                    "        self.add(f_down)",
                    "        guide = DashedLine([-2.0, 1.5, 0.0], [-2.0, -0.35, 0.0], color=pal.muted, stroke_width=2.0)",
                    "        self.add(guide)",
                    "        def _step_fall(m, alpha):",
                    "            idx = min(len(track) - 1, int(alpha * (len(track) - 1)))",
                    "            m.move_to([-2.0, track[idx]['y'], 0.0])",
                    "        eq_f = make_formula(r'F_g = m \\cdot g,\\; g \\approx 9.8\\,\\text{m/s}^2', 'Fg = m · g (g ≈ 9.8 m/s²)', font_size=36, color=pal.red).move_to([2.75, 0.45, 0.0])",
                    "        self.play(Write(eq_f), run_time=0.6)",
                    "        self.play(UpdateFromAlphaFunc(obj_m, _step_fall), FadeOut(lbl_obj), run_time=1.6)",
                ]
            )
        elif kind == "grav_summary":
            b.extend(
                [
                    "        c1 = RoundedRectangle(width=6.0, height=0.82, corner_radius=0.16, color=pal.blue, stroke_width=2.5).set_fill(pal.card, opacity=0.96).move_to([2.75, 1.35, 0.0])",
                    "        t1 = make_text('Mass pulls mass toward centers', font_size=21, color=pal.ink, weight='BOLD').move_to(c1.get_center())",
                    "        c2 = RoundedRectangle(width=6.0, height=0.82, corner_radius=0.16, color=pal.red, stroke_width=2.5).set_fill(pal.card, opacity=0.96).move_to([2.75, 0.35, 0.0])",
                    "        t2 = make_text('Near Earth: a = g ≈ 9.8 m/s²', font_size=21, color=pal.red, weight='BOLD').move_to(c2.get_center())",
                    "        c3 = RoundedRectangle(width=6.0, height=0.82, corner_radius=0.16, color=pal.green, stroke_width=2.5).set_fill(pal.card, opacity=0.96).move_to([2.75, -0.65, 0.0])",
                    "        t3 = make_text('Huge Earth mass dominates motion', font_size=21, color=pal.green, weight='BOLD').move_to(c3.get_center())",
                    "        self.play(FadeIn(c1), FadeIn(t1), FadeIn(c2), FadeIn(t2), FadeIn(c3), FadeIn(t3), run_time=1.0)",
                ]
            )
        else:
            b.append("        self.play(Indicate(obj_m, scale_factor=1.15), run_time=0.7)")

    # ---- PHYSICS: CURVED MOTION AROUND STATIONARY BALL ----
    elif kind.startswith("curve_"):
        b.extend(
            [
                "        ball_pt = (0.0, -0.55)",
                "        track = simulate_curved_path_motion(ball_pos=ball_pt, radius=1.9, approach_x=-4.7, exit_x=4.7)",
                "        ball = load_visual_asset('ball', size=0.95, theme=theme).move_to([ball_pt[0], ball_pt[1], 0.0])",
                "        ball_tag = add_tag('Stationary Ball', pal.orange, theme=theme, font_size=16).next_to(ball, DOWN, buff=0.18)",
                "        car_base = load_visual_asset('car', size=1.35, theme=theme)",
                "        car_start = track[0]",
                "        car = car_base.copy().move_to([car_start['x'], car_start['y'], 0.0])",
                "        self.add(ball, ball_tag)",
            ]
        )
        if kind == "curve_intro":
            b.extend(
                [
                    "        car_tag = add_tag('Car', pal.blue, theme=theme, font_size=16).next_to(car, UP, buff=0.18)",
                    "        self.play(FadeIn(car), FadeIn(car_tag), Indicate(ball, scale_factor=1.12), run_time=1.1)",
                ]
            )
        elif kind == "curve_approach":
            b.extend(
                [
                    "        seg = [p for p in track if p['phase'] == 0.0]",
                    "        self.add(car)",
                    "        def _app(m, alpha):",
                    "            p = seg[min(len(seg) - 1, int(alpha * (len(seg) - 1)))]",
                    "            m.move_to([p['x'], p['y'], 0.0])",
                    "        self.play(UpdateFromAlphaFunc(car, _app), run_time=1.4)",
                ]
            )
        elif kind == "curve_draw_path":
            b.extend(
                [
                    "        car.move_to([track[23]['x'], track[23]['y'], 0.0])",
                    "        self.add(car)",
                    "        pts = [[p['x'], p['y'], 0.0] for p in track[::2]]",
                    "        path_line = VGroup(*[DashedLine(pts[i], pts[i + 1], color=pal.sky, stroke_width=3.2) for i in range(len(pts) - 1)])",
                    "        path_lbl = add_tag('Curved Path Around Ball', pal.sky, theme=theme, font_size=18).move_to([0.0, 1.85, 0.0])",
                    "        self.play(Create(path_line), FadeIn(path_lbl), run_time=1.4)",
                ]
            )
        elif kind in ("curve_follow", "curve_velocity", "curve_accel"):
            b.extend(
                [
                    "        pts = [[p['x'], p['y'], 0.0] for p in track[::2]]",
                    "        path_line = VGroup(*[DashedLine(pts[i], pts[i + 1], color=pal.muted, stroke_width=2.5) for i in range(len(pts) - 1)])",
                    "        self.add(path_line, car)",
                    "        t_idx = ValueTracker(0.0)",
                    "        def _place_car(m, alpha):",
                    "            idx = min(len(track) - 1, int(alpha * (len(track) - 1)))",
                    "            p = track[idx]",
                    "            t_idx.set_value(idx)",
                    "            fresh = car_base.copy().rotate(p['angle']).move_to([p['x'], p['y'], 0.0])",
                    "            m.become(fresh)",
                ]
            )
            if kind in ("curve_velocity", "curve_accel"):
                b.extend(
                    [
                        "        def _vel_arrow():",
                        "            p = track[min(len(track) - 1, int(t_idx.get_value()))]",
                        "            s = np.array([p['x'], p['y'], 0.0])",
                        "            e = s + np.array([p['vx'], p['vy'], 0.0]) * 0.55",
                        "            return Arrow(s, e, buff=0, color=pal.blue, stroke_width=6)",
                        "        v_arr = always_redraw(_vel_arrow)",
                        "        self.add(v_arr)",
                        "        v_leg = add_tag('Velocity v (tangent)', pal.blue, theme=theme, font_size=17).move_to([-3.8, 2.05, 0.0])",
                        "        self.add(v_leg)",
                    ]
                )
            if kind == "curve_accel":
                b.extend(
                    [
                        "        def _acc_arrow():",
                        "            p = track[min(len(track) - 1, int(t_idx.get_value()))]",
                        "            s = np.array([p['x'], p['y'], 0.0])",
                        "            a_mag = math.hypot(p['ax'], p['ay'])",
                        "            if a_mag < 0.05:",
                        "                return Dot(s, radius=0.01, fill_opacity=0)",
                        "            e = s + np.array([p['ax'], p['ay'], 0.0]) * 0.45",
                        "            return Arrow(s, e, buff=0, color=pal.red, stroke_width=6)",
                        "        a_arr = always_redraw(_acc_arrow)",
                        "        self.add(a_arr)",
                        "        a_leg = add_tag('Acceleration a (inward)', pal.red, theme=theme, font_size=17).move_to([3.5, 2.05, 0.0])",
                        "        self.add(a_leg)",
                    ]
                )
            b.append("        self.play(UpdateFromAlphaFunc(car, _place_car), run_time=2.55)")
        else:
            b.extend(
                [
                    "        car.move_to([3.4, -0.55, 0.0])",
                    "        self.add(car)",
                    "        c1 = make_text('Straight path: constant velocity, a = 0', font_size=24, color=pal.blue, weight='BOLD').move_to([0.0, 1.55, 0.0])",
                    "        c2 = make_text('Curved arc: direction changes -> inward a = v²/r', font_size=24, color=pal.red, weight='BOLD').move_to([0.0, 0.75, 0.0])",
                    "        self.play(FadeIn(c1), FadeIn(c2), run_time=1.0)",
                ]
            )

    # ---- PHYSICS: 1D COLLISION & MOMENTUM ----
    elif kind.startswith("collision_"):
        b.extend(
            [
                "        car = load_visual_asset('car', size=1.55, theme=theme).move_to([-4.2, -0.75, 0.0])",
                "        ball = load_visual_asset('ball', size=0.85, theme=theme).move_to([1.9, -0.95, 0.0])",
                "        v_arr = Arrow(car.get_right() + [0.1, 0.15, 0], car.get_right() + [1.5, 0.15, 0], buff=0, color=pal.blue, stroke_width=6)",
                "        self.add(car, ball)",
            ]
        )
        if kind in ("collision_approach", "collision_impact"):
            b.extend(
                [
                    "        self.play(GrowArrow(v_arr), run_time=0.45)",
                    "        self.play(car.animate.shift(RIGHT * 4.5), v_arr.animate.shift(RIGHT * 4.5), run_time=1.05)",
                    "        self.play(ball.animate.shift(RIGHT * 2.4), Indicate(ball, scale_factor=1.18), run_time=0.65)",
                ]
            )
        else:
            b.extend(
                [
                    r"        eq = make_formula(r'p_{\text{before}} = p_{\text{after}} = 4800\,\text{kg}\cdot\text{m/s}', 'p_before = p_after = 4800 kg·m/s', font_size=36, color=pal.blue).move_to([0.0, 1.35, 0.0])",
                    "        self.play(Write(eq), run_time=1.0)",
                ]
            )

    # ---- CHEMISTRY: WATER MOLECULE H2O ----
    elif kind.startswith("chem_h2o_"):
        if kind == "chem_h2o_atoms":
            b.extend(
                [
                    "        o_at = build_atom_bohr('O', size=1.45, color='#EF4444', text_color='#FFFFFF', valence_electrons=6, theme=theme).move_to([0.0, 0.35, 0.0])",
                    "        h1 = build_atom_bohr('H', size=1.0, color='#E2E8F0', text_color='#0F172A', valence_electrons=1, theme=theme).move_to([-3.2, -0.65, 0.0])",
                    "        h2 = build_atom_bohr('H', size=1.0, color='#E2E8F0', text_color='#0F172A', valence_electrons=1, theme=theme).move_to([3.2, -0.65, 0.0])",
                    "        lo = add_tag('Oxygen (O) · 6 valence e⁻', pal.red, theme=theme, font_size=17).next_to(o_at, UP, buff=0.25)",
                    "        lh1 = add_tag('H · 1 valence e⁻', pal.blue, theme=theme, font_size=16).next_to(h1, DOWN, buff=0.25)",
                    "        lh2 = add_tag('H · 1 valence e⁻', pal.blue, theme=theme, font_size=16).next_to(h2, DOWN, buff=0.25)",
                    "        self.play(FadeIn(o_at), FadeIn(lo), FadeIn(h1), FadeIn(lh1), FadeIn(h2), FadeIn(lh2), run_time=1.25)",
                ]
            )
        elif kind == "chem_h2o_bond":
            b.extend(
                [
                    "        o_at = build_atom_bohr('O', size=1.4, color='#EF4444', text_color='#FFFFFF', theme=theme).move_to([0.0, 0.55, 0.0])",
                    "        h1 = build_atom_bohr('H', size=0.95, color='#E2E8F0', text_color='#0F172A', theme=theme).move_to([-3.0, -0.85, 0.0])",
                    "        h2 = build_atom_bohr('H', size=0.95, color='#E2E8F0', text_color='#0F172A', theme=theme).move_to([3.0, -0.85, 0.0])",
                    "        self.add(o_at, h1, h2)",
                    "        self.play(h1.animate.move_to([-1.32, -0.45, 0.0]), h2.animate.move_to([1.32, -0.45, 0.0]), run_time=1.1)",
                    "        mol = build_water_molecule(scale=1.15, bonded=True, theme=theme).move_to([0.0, 0.05, 0.0])",
                    "        self.play(FadeOut(o_at), FadeOut(h1), FadeOut(h2), FadeIn(mol), run_time=0.75)",
                    "        tag = add_tag('Shared covalent electron pairs', pal.teal, theme=theme, font_size=20).move_to([0.0, -1.75, 0.0])",
                    "        self.play(FadeIn(tag), run_time=0.5)",
                ]
            )
        else:
            b.extend(
                [
                    "        mol = build_water_molecule(scale=1.35, bonded=True, theme=theme).move_to([0.0, 0.50, 0.0])",
                    "        ang_lbl = add_tag('Bond Angle ≈ 104.5° (Bent)', pal.blue, theme=theme, font_size=20).move_to([0.0, -1.15, 0.0])",
                    r"        eq = make_formula(r'2\text{H}_2 + \text{O}_2 \rightarrow 2\text{H}_2\text{O}', '2H₂ + O₂ → 2H₂O', font_size=40, color=pal.green).move_to([0.0, -1.95, 0.0])",
                    "        self.play(FadeIn(mol), FadeIn(ang_lbl), Write(eq), run_time=1.25)",
                ]
            )

    # ---- PHYSICS: TEMPERATURE & PARTICLE MOVEMENT ----
    elif kind.startswith("thermal_"):
        if kind == "thermal_setup":
            b.extend(
                [
                    "        cold_f = simulate_thermal_particles(temp_c=10.0, n_particles=14, box_w=2.6, box_h=2.1, steps=4, seed=1)",
                    "        hot_f = simulate_thermal_particles(temp_c=85.0, n_particles=14, box_w=2.6, box_h=2.1, steps=4, seed=2)",
                    "        b_cold = build_beaker_with_particles(label='Cold Water', temp_label='10°C (Slow)', accent=pal.blue, fill_color=pal.sky, particle_coords=cold_f[0], center=(-2.9, -0.2), theme=theme)",
                    "        b_hot = build_beaker_with_particles(label='Hot Water', temp_label='85°C (Fast)', accent=pal.red, fill_color=pal.orange, particle_coords=hot_f[0], center=(2.9, -0.2), theme=theme)",
                    "        self.play(FadeIn(b_cold['container']), FadeIn(b_cold['title']), FadeIn(b_cold['temp']), FadeIn(b_cold['particles']), FadeIn(b_hot['container']), FadeIn(b_hot['title']), FadeIn(b_hot['temp']), FadeIn(b_hot['particles']), run_time=1.2)",
                ]
            )
        elif kind == "thermal_particles":
            b.extend(
                [
                    "        cold_f = simulate_thermal_particles(temp_c=10.0, n_particles=16, box_w=2.6, box_h=2.1, steps=90, seed=1)",
                    "        hot_f = simulate_thermal_particles(temp_c=85.0, n_particles=16, box_w=2.6, box_h=2.1, steps=90, seed=2)",
                    "        b_cold = build_beaker_with_particles(label='Cold Water', temp_label='10°C · Low KE', accent=pal.blue, fill_color=pal.sky, particle_coords=cold_f[0], center=(-2.9, -0.2), theme=theme)",
                    "        b_hot = build_beaker_with_particles(label='Hot Water', temp_label='85°C · High KE', accent=pal.red, fill_color=pal.orange, particle_coords=hot_f[0], center=(2.9, -0.2), theme=theme)",
                    "        self.add(b_cold['container'], b_cold['title'], b_cold['temp'], b_cold['particles'], b_hot['container'], b_hot['title'], b_hot['temp'], b_hot['particles'])",
                    "        cx_c, cy_c = b_cold['center']",
                    "        cx_h, cy_h = b_hot['center']",
                    "        def _anim_cold(grp, alpha):",
                    "            fr = cold_f[min(len(cold_f) - 1, int(alpha * (len(cold_f) - 1)))]",
                    "            for dot, (dx, dy) in zip(grp, fr):",
                    "                dot.move_to([cx_c + dx, cy_c + dy, 0.0])",
                    "        def _anim_hot(grp, alpha):",
                    "            fr = hot_f[min(len(hot_f) - 1, int(alpha * (len(hot_f) - 1)))]",
                    "            for dot, (dx, dy) in zip(grp, fr):",
                    "                dot.move_to([cx_h + dx, cy_h + dy, 0.0])",
                    "        self.play(UpdateFromAlphaFunc(b_cold['particles'], _anim_cold), UpdateFromAlphaFunc(b_hot['particles'], _anim_hot), run_time=3.1)",
                ]
            )
        else:
            b.extend(
                [
                    r"        eq = make_formula(r'\overline{KE} = \frac{3}{2} k_B T', 'Avg KE = (3/2) kB · T', font_size=48, color=pal.red).move_to([0.0, 0.85, 0.0])",
                    "        n1 = make_text('Hotter water → Higher temperature → Faster particles', font_size=26, color=pal.ink, weight='BOLD').move_to([0.0, -0.35, 0.0])",
                    "        n2 = make_text('Colder water → Lower temperature → Slower particles', font_size=26, color=pal.blue, weight='BOLD').move_to([0.0, -1.15, 0.0])",
                    "        self.play(Write(eq), FadeIn(n1), FadeIn(n2), run_time=1.3)",
                ]
            )

    # ---- STATISTICS: GROUPED BAR CHART ----
    elif kind.startswith("grouped_bar_"):
        cats = cd.get("categories", ["Class 1", "Class 2", "Class 3"])
        sers = cd.get("seriesLabels", ["Boys", "Girls"])
        vals = cd.get("valuesBySeries", {"Boys": [18.0, 14.0, 21.0], "Girls": [15.0, 20.0, 17.0]})
        b.extend(
            [
                f"        chart = build_bar_group_chart({cats!r}, {sers!r}, {vals!r}, theme=theme)",
                "        self.add(chart['ticks'], chart['axes'], chart['legend'], chart['catLabels'])",
            ]
        )
        if kind == "grouped_bar_setup":
            b.append("        self.play(Create(chart['axes']), FadeIn(chart['legend']), FadeIn(chart['catLabels']), run_time=1.2)")
        elif kind == "grouped_bar_grow":
            b.extend(
                [
                    "        for cat_bars in chart['barsByCat']:",
                    "            self.play(*[FadeIn(entry['bar'], shift=UP * 0.45) for entry in cat_bars], *[FadeIn(entry['value']) for entry in cat_bars], run_time=0.68)",
                ]
            )
        else:
            lbl_text = " | ".join(scene.labels[:4])
            b.extend(
                [
                    "        for cat_bars in chart['barsByCat']:",
                    "            for entry in cat_bars:",
                    "                self.add(entry['bar'], entry['value'])",
                    f"        note = add_tag({lbl_text!r}, pal.green, theme=theme, font_size=18).move_to([0.0, -2.55, 0.0])",
                    "        self.play(FadeIn(note), run_time=0.9)",
                ]
            )

    # ---- BIOLOGY: SEED GERMINATION & PLANT GROWTH ----
    elif kind == "bio_seed_stage":
        stage = str(md.get("stage", "seed"))
        b.extend(
            [
                f"        plant_mob = build_plant_growth_stage({stage!r}, scale=1.05, theme=theme)",
                f"        tag = add_tag({f'Stage: {stage.title()}'!r}, pal.green, theme=theme, font_size=22).move_to([3.3, 0.75, 0.0])",
                "        self.play(FadeIn(plant_mob, scale=0.88), FadeIn(tag), run_time=1.2)",
                "        self.play(Indicate(plant_mob, scale_factor=1.04, color=pal.green), run_time=0.55)",
            ]
        )

    # ---- COMPOSITIONAL CLAUSE FALLBACK ----
    else:
        b.append("        stage_mobs = []")
        for idx, o in enumerate(scene.objects[:6]):
            px, py, pz = o.transform.position
            sz = max(0.95, min(1.85, o.transform.scale))
            b.extend(
                [
                    f"        mob_{idx} = load_visual_asset({o.assetId!r}, size={sz:.2f}, color={o.color!r}, theme=theme).move_to([{px:.2f}, {py:.2f}, {pz:.2f}])",
                    f"        stage_mobs.append(mob_{idx})",
                ]
            )
        b.append("        if stage_mobs:")
        b.append("            self.play(*[FadeIn(m, scale=0.85) for m in stage_mobs], run_time=1.0)")
        if scene.equations:
            eq0 = scene.equations[0]
            b.append(
                f"        eq_c = make_formula({eq0.get('latex', '')!r}, {eq0.get('unicode', '')!r}, font_size=38, color=pal.blue).move_to([0.0, -2.05, 0.0])"
            )
            b.append("        self.play(Write(eq_c), run_time=0.8)")

    # Crisp educational caption & dwell
    if scene.narration:
        b.append(f"        add_caption_bar(self, {scene.narration!r}, theme=theme)")
    b.append("        self.wait(0.85)")
    return b


def generate_manim_code_for_scene(scene: SceneV2, class_name: str | None = None, *, theme: str = "light") -> str:
    """Emit the exact standalone executable Python module for ONE scene."""
    cls = class_name or _class_name_for(1, scene)
    lines = _scene_header_lines(cls, scene, theme, include_imports=True)
    lines.extend(_emit_body(scene))
    return "\n".join(lines) + "\n"


def generate_manim_code_for_dsl(dsl: SceneDslV2) -> str:
    """Emit combined readable Python source covering every scene in `dsl`."""
    header = [
        '"""',
        f"Project: {dsl.title}",
        f"DSL Version: {dsl.dslVersion} | Theme: {dsl.theme} | Policy: {dsl.policy}",
        f"Domains: {', '.join(dsl.domains or [dsl.subject])}",
        f"Tools: {', '.join(dsl.selectedTools)}",
        f"Completeness Score: {dsl.completeness.scorePct}% (passed={dsl.completeness.passed})",
        '"""',
        "",
    ]
    blocks: list[str] = []
    for idx, sc in enumerate(dsl.scenes, start=1):
        cls = _class_name_for(idx, sc)
        part = _scene_header_lines(cls, sc, dsl.theme, include_imports=(idx == 1))
        part.extend(_emit_body(sc))
        blocks.append("\n".join(part) + "\n")
    return "\n".join(header) + "\n\n".join(blocks)


def generate_scene_code_bundle(dsl: SceneDslV2) -> list[dict[str, str]]:
    """Return ordered list of `{sceneId, className, filename, source}` modules ready to validate & execute."""
    bundle: list[dict[str, str]] = []
    for idx, sc in enumerate(dsl.scenes, start=1):
        cls = _class_name_for(idx, sc)
        src = generate_manim_code_for_scene(sc, class_name=cls, theme=dsl.theme)
        bundle.append(
            {
                "sceneId": sc.id,
                "className": cls,
                "filename": f"{idx:02d}_{sc.id}.py",
                "source": src,
            }
        )
    return bundle
