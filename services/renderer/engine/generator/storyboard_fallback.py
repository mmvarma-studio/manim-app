"""Unified educational light-theme caption bar & composable SceneIR storyboard fallback.

Strictly Zero-AI: turns any ParsedScene (equations, bullets, numbers, captions)
into a clean, connected, readable 2D light-theme educational animation — never
meaningless glowing spheres.
"""

from __future__ import annotations

import textwrap
from typing import Any

import numpy as np

from engine.analyzer.script_parser import ParsedScene

# Unified educational light theme palette (shared with visual_math_scenes.py)
LIGHT_BG = "#F8FAFC"
LIGHT_GRID = "#E2E8F0"
LIGHT_CARD = "#FFFFFF"
LIGHT_BORDER = "#CBD5E1"
INK = "#0F172A"
MUTED = "#475569"

C_BLUE = "#2563EB"
C_ORANGE = "#EA580C"
C_GREEN = "#16A34A"
C_PURPLE = "#7C3AED"
C_SKY = "#0284C7"
C_AMBER = "#D97706"


def add_light_canvas(scene: Any) -> None:
    """Apply the unified bright educational background and subtle math grid."""
    from manim import NumberPlane

    scene.camera.background_color = LIGHT_BG
    grid = NumberPlane(
        x_range=[-7, 7, 1],
        y_range=[-4, 4, 1],
        background_line_style={
            "stroke_color": LIGHT_GRID,
            "stroke_width": 1.1,
            "stroke_opacity": 0.6,
        },
        axis_config={"stroke_opacity": 0.0},
    )
    scene.add(grid)


def scene_header(
    scene: Any,
    badge_text: str,
    title_text: str,
    accent: str = C_BLUE,
) -> Any:
    """Render a consistent top header badge, title, and accent underline."""
    from manim import Create, FadeIn, Line, RoundedRectangle, Text, VGroup, Write

    badge_lbl = Text(badge_text.upper(), font_size=14, color="#FFFFFF", weight="BOLD")
    badge_bg = RoundedRectangle(
        width=max(1.2, badge_lbl.width + 0.36),
        height=badge_lbl.height + 0.14,
        corner_radius=0.14,
        color=accent,
        stroke_width=0,
    ).set_fill(accent, opacity=1.0)
    badge = VGroup(badge_bg, badge_lbl).to_edge(np.array([0, 1, 0]), buff=0.18)

    title = Text(title_text, font_size=30, color=INK, weight="BOLD")
    if title.width > 12.2:
        title.scale_to_fit_width(12.2)
    title.next_to(badge, np.array([0, -1, 0]), buff=0.10)

    underline = Line(
        np.array([-2.8, 0, 0]),
        np.array([2.8, 0, 0]),
        color=accent,
        stroke_width=3.2,
    )
    underline.next_to(title, np.array([0, -1, 0]), buff=0.08)

    grp = VGroup(badge, title, underline)
    scene.play(FadeIn(badge), Write(title), Create(underline), run_time=0.65)
    return grp


def build_caption_pill(text: str, max_chars: int = 86) -> Any:
    """Create a clean bottom-edge subtitle caption pill wrapped up to 2 lines."""
    from manim import RoundedRectangle, Text, VGroup

    clean = " ".join(text.split())
    if len(clean) > max_chars * 2 - 4:
        clean = clean[: max_chars * 2 - 7].rstrip() + "..."
    wrapped = "\n".join(textwrap.wrap(clean, width=max_chars)[:2])

    txt = Text(wrapped, font_size=17, color="#F8FAFC", line_spacing=0.95)
    if txt.width > 11.8:
        txt.scale_to_fit_width(11.8)
    box = RoundedRectangle(
        width=txt.width + 0.56,
        height=txt.height + 0.24,
        corner_radius=0.16,
        color="#1E293B",
        stroke_width=1.5,
    ).set_fill("#0F172A", opacity=0.90)
    txt.move_to(box.get_center())
    pill = VGroup(box, txt)
    pill.to_edge(np.array([0, -1, 0]), buff=0.16)
    return pill


def show_caption(scene: Any, text: str, previous: Any = None, run_time: float = 0.45) -> Any:
    """Display or smoothly replace the bottom subtitle caption pill."""
    from manim import FadeIn, FadeOut

    if not text or not text.strip():
        if previous is not None:
            scene.play(FadeOut(previous), run_time=0.25)
        return None
    pill = build_caption_pill(text)
    if previous is not None:
        scene.play(FadeOut(previous), FadeIn(pill, shift=np.array([0, 0.10, 0])), run_time=run_time)
    else:
        scene.play(FadeIn(pill, shift=np.array([0, 0.12, 0])), run_time=run_time)
    return pill


def _derive_fallback_caption(ps: ParsedScene) -> str:
    if ps.caption:
        return ps.caption
    for line in ps.raw_text.splitlines():
        s = line.strip()
        if s and not s.startswith(("-", "•", "*", "#")) and len(s) >= 18:
            return s[:165]
    if ps.bullets:
        return ps.bullets[0][:165]
    return ps.title


def _make_info_card(label: str, accent: str, width: float = 4.6) -> Any:
    from manim import Circle, RoundedRectangle, Text, VGroup

    wrapped = "\n".join(textwrap.wrap(label, width=36)[:2])
    txt = Text(wrapped, font_size=19, color=INK, line_spacing=0.95)
    max_text_w = width - 0.85
    if txt.width > max_text_w:
        txt.scale_to_fit_width(max_text_w)
    card_h = max(0.72, txt.height + 0.32)
    box = RoundedRectangle(
        width=width,
        height=card_h,
        corner_radius=0.16,
        color=accent,
        stroke_width=2.5,
    ).set_fill(LIGHT_CARD, opacity=0.98)
    dot = Circle(radius=0.10, color=accent, stroke_width=0).set_fill(accent, opacity=1.0)
    dot.move_to(box.get_left() + np.array([0.28, 0, 0]))
    txt.next_to(dot, np.array([1, 0, 0]), buff=0.18)
    return VGroup(box, dot, txt)


def _make_equation_pill(eq: str, accent: str = C_BLUE, font_size: int = 24) -> Any:
    from manim import RoundedRectangle, Text, VGroup

    txt = Text(eq, font_size=font_size, color=accent, weight="BOLD")
    if txt.width > 9.6:
        txt.scale_to_fit_width(9.6)
    box = RoundedRectangle(
        width=txt.width + 0.52,
        height=txt.height + 0.26,
        corner_radius=0.16,
        color=accent,
        stroke_width=2.8,
    ).set_fill(LIGHT_CARD, opacity=0.99)
    txt.move_to(box.get_center())
    return VGroup(box, txt)


def play_storyboard_fallback(scene: Any, ps: ParsedScene) -> None:
    """Render any unrecognized ParsedScene as a clean light-theme storyboard card flow."""
    from manim import Arrow, FadeIn, VGroup

    accents = [C_BLUE, C_ORANGE, C_GREEN, C_PURPLE]
    add_light_canvas(scene)
    badge = f"SCENE {ps.scene_index + 1}" if ps.kind != "generic_summary" else "KEY TAKEAWAYS"
    scene_header(scene, badge, ps.title, accent=C_BLUE)

    cap = show_caption(scene, _derive_fallback_caption(ps))

    items: list[str] = []
    if ps.bullets:
        items = ps.bullets[:4]
    else:
        for line in ps.raw_text.splitlines():
            s = line.strip()
            if s and not s.startswith("#") and s not in ps.equations and s != ps.caption:
                items.append(s)
            if len(items) >= 4:
                break

    eqs = ps.equations[:2]
    content_group = VGroup()

    if eqs:
        eq_pills = VGroup(*[_make_equation_pill(eq, accents[i % len(accents)]) for i, eq in enumerate(eqs)])
        eq_pills.arrange(np.array([0, -1, 0]), buff=0.22)
        eq_pills.move_to(np.array([0, 1.15 if items else 0.25, 0]))
        for pill in eq_pills:
            scene.play(FadeIn(pill, shift=np.array([0, 0.18, 0])), run_time=0.55)
        content_group.add(eq_pills)

    if items:
        card_w = 5.2 if len(items) <= 2 else 5.0
        cards = [_make_info_card(item, accents[i % len(accents)], width=card_w) for i, item in enumerate(items)]
        card_grp = VGroup(*cards)
        if len(cards) <= 2:
            card_grp.arrange(np.array([0, -1, 0]), buff=0.28)
        elif len(cards) == 3:
            card_grp.arrange(np.array([0, -1, 0]), buff=0.20)
        else:
            row1 = VGroup(cards[0], cards[1]).arrange(np.array([1, 0, 0]), buff=0.55)
            row2 = VGroup(cards[2], cards[3]).arrange(np.array([1, 0, 0]), buff=0.55)
            card_grp = VGroup(row1, row2).arrange(np.array([0, -1, 0]), buff=0.32)

        y_center = -0.35 if eqs else 0.22
        card_grp.move_to(np.array([0, y_center, 0]))

        for i, card in enumerate(cards):
            scene.play(FadeIn(card, shift=np.array([0, 0.15, 0])), run_time=0.45)
            if len(cards) == 4 and i == 0:
                arr = Arrow(
                    cards[0].get_right(),
                    cards[1].get_left(),
                    buff=0.06,
                    color=MUTED,
                    stroke_width=2.5,
                    max_tip_length_to_length_ratio=0.22,
                )
                scene.play(FadeIn(arr), run_time=0.2)
            elif len(cards) == 4 and i == 2:
                arr = Arrow(
                    cards[2].get_right(),
                    cards[3].get_left(),
                    buff=0.06,
                    color=MUTED,
                    stroke_width=2.5,
                    max_tip_length_to_length_ratio=0.22,
                )
                scene.play(FadeIn(arr), run_time=0.2)

    if cap is not None:
        scene.wait(2.2)
    else:
        scene.wait(1.8)
