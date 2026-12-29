"""Theme palettes and anti-overlap layout helpers for Light & 3b1b-Dark Manim scenes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class ThemePalette:
    name: str
    bg: str
    grid: str
    card: str
    card_border: str
    ink: str
    muted: str
    caption_bg: str
    caption_fg: str
    blue: str
    sky: str
    green: str
    orange: str
    red: str
    amber: str
    violet: str
    pink: str
    teal: str
    is_dark: bool


LIGHT_PALETTE = ThemePalette(
    name="light",
    bg="#F8FAFC",
    grid="#E2E8F0",
    card="#FFFFFF",
    card_border="#CBD5E1",
    ink="#0F172A",
    muted="#475569",
    caption_bg="#0F172A",
    caption_fg="#F8FAFC",
    blue="#2563EB",
    sky="#0284C7",
    green="#16A34A",
    orange="#EA580C",
    red="#DC2626",
    amber="#D97706",
    violet="#7C3AED",
    pink="#EC4899",
    teal="#0D9488",
    is_dark=False,
)

DARK_3B1B_PALETTE = ThemePalette(
    name="dark_3b1b",
    bg="#0F172A",
    grid="#1E293B",
    card="#182235",
    card_border="#334155",
    ink="#F8FAFC",
    muted="#94A3B8",
    caption_bg="#020617",
    caption_fg="#E2E8F0",
    blue="#58C4DD",
    sky="#38BDF8",
    green="#83C167",
    orange="#FF862F",
    red="#FC6255",
    amber="#F0AC5F",
    violet="#9A72AC",
    pink="#F472B6",
    teal="#5CD0B3",
    is_dark=True,
)


def get_palette(theme: str = "light") -> ThemePalette:
    return DARK_3B1B_PALETTE if theme == "dark_3b1b" else LIGHT_PALETTE


def clamp_pos(x: float, y: float, z: float = 0.0) -> np.ndarray:
    return np.array([max(-6.2, min(6.2, float(x))), max(-3.3, min(3.3, float(y))), float(z)])


def add_background(scene: Any, theme: str = "light", env_id: str = "clean_math") -> ThemePalette:
    from manim import Line, Rectangle, VGroup

    pal = get_palette(theme)
    scene.camera.background_color = pal.bg

    # Subtle graph paper grid for math/physics/stats clarity
    if env_id in ("clean_math", "laboratory", "classroom") or theme == "dark_3b1b":
        grid_lines = VGroup()
        for x in range(-6, 7, 1):
            grid_lines.add(Line([x, -3.9, 0], [x, 3.9, 0], color=pal.grid, stroke_width=0.9, stroke_opacity=0.55))
        for y in range(-3, 4, 1):
            grid_lines.add(Line([-7.1, y, 0], [7.1, y, 0], color=pal.grid, stroke_width=0.9, stroke_opacity=0.55))
        scene.add(grid_lines)

    if env_id == "road":
        road_col = "#1E293B" if pal.is_dark else "#334155"
        road = Rectangle(width=15.0, height=4.4, stroke_width=0).set_fill(road_col, opacity=0.22 if pal.is_dark else 0.12).move_to([0, -0.35, 0])
        scene.add(road)
    elif env_id == "outdoor":
        grass_col = "#14532D" if pal.is_dark else "#86EFAC"
        soil_col = "#451A03" if pal.is_dark else "#92400E"
        grass = Rectangle(width=15.0, height=0.35, stroke_width=0).set_fill(grass_col, opacity=0.88).move_to([0, -1.15, 0])
        soil = Rectangle(width=15.0, height=2.6, stroke_width=0).set_fill(soil_col, opacity=0.90).move_to([0, -2.62, 0])
        scene.add(soil, grass)
    elif env_id == "laboratory":
        bench = Rectangle(width=15.0, height=0.28, stroke_width=0).set_fill(pal.card_border, opacity=0.55).move_to([0, -2.55, 0])
        scene.add(bench)
    return pal


def add_header(
    scene: Any,
    badge_text: str,
    title_text: str,
    *,
    theme: str = "light",
    accent: str | None = None,
) -> Any:
    from manim import Create, FadeIn, Line, RoundedRectangle, Text, UP, VGroup

    pal = get_palette(theme)
    col = accent or pal.blue
    clean_badge = badge_text.replace("_", " ").upper()
    if len(clean_badge) > 32:
        clean_badge = clean_badge[:31].rstrip() + "…"
    badge_lbl = Text(clean_badge, font_size=12, color="#FFFFFF", weight="BOLD")
    badge_bg = RoundedRectangle(
        width=max(1.2, badge_lbl.width + 0.34),
        height=badge_lbl.height + 0.14,
        corner_radius=0.11,
        stroke_width=0,
    ).set_fill(col, opacity=1.0)
    badge = VGroup(badge_bg, badge_lbl).to_edge(UP, buff=0.18)

    t = title_text.strip()
    if len(t) > 58:
        t = t[:57].rstrip() + "…"
    title = Text(t, font_size=26, color=pal.ink, weight="BOLD")
    if title.width > 12.0:
        title.scale_to_fit_width(12.0)
    title.next_to(badge, np.array([0.0, -1.0, 0.0]), buff=0.08)

    rule = Line([-2.5, 0, 0], [2.5, 0, 0], color=col, stroke_width=2.6).next_to(title, np.array([0.0, -1.0, 0.0]), buff=0.06)
    grp = VGroup(badge, title, rule)
    scene.play(FadeIn(badge), FadeIn(title, shift=np.array([0.0, -0.08, 0.0])), Create(rule), run_time=0.45)
    return grp


def add_caption_bar(
    scene: Any,
    text: str,
    *,
    theme: str = "light",
    previous: Any = None,
    run_time: float = 0.3,
) -> Any:
    from manim import DOWN, FadeIn, FadeOut, RoundedRectangle, Text, VGroup

    if not text.strip():
        return previous
    pal = get_palette(theme)
    shown = text.strip()
    if len(shown) > 96:
        shown = shown[:95].rstrip() + "…"
    lbl = Text(shown, font_size=17, color=pal.caption_fg)
    if lbl.width > 12.0:
        lbl.scale_to_fit_width(12.0)
    bg = RoundedRectangle(
        width=min(13.0, max(4.2, lbl.width + 0.56)),
        height=lbl.height + 0.24,
        corner_radius=0.14,
        color=pal.card_border,
        stroke_width=1.0,
    ).set_fill(pal.caption_bg, opacity=0.88)
    lbl.move_to(bg.get_center())
    pill = VGroup(bg, lbl).to_edge(DOWN, buff=0.14)
    if previous is not None:
        scene.play(FadeOut(previous), FadeIn(pill, shift=np.array([0.0, 0.08, 0.0])), run_time=run_time)
    else:
        scene.play(FadeIn(pill, shift=np.array([0.0, 0.1, 0.0])), run_time=run_time)
    return pill


def add_tag(text: str, color: str, *, theme: str = "light", font_size: int = 16) -> Any:
    from manim import RoundedRectangle, Text, VGroup

    pal = get_palette(theme)
    lbl = Text(text, font_size=font_size, color=color, weight="BOLD")
    bg = RoundedRectangle(
        width=lbl.width + 0.28,
        height=lbl.height + 0.14,
        corner_radius=0.10,
        color=color,
        stroke_width=1.5,
    ).set_fill(pal.card, opacity=0.94)
    lbl.move_to(bg.get_center())
    return VGroup(bg, lbl)
