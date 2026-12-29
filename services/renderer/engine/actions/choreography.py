"""Reusable show-don't-tell native Manim action choreography (zero AI)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from engine.objects.library import make_drop_shadow


def add_object_tag(mob: Any, text: str, color: str = "#2563EB", *, dark_bg: bool = False, buff: float = 0.16) -> Any:
    """Attach a compact 1–3 word micro-pill label beneath an object."""
    from manim import RoundedRectangle, Text, VGroup

    short = " ".join(text.split())
    words = short.split()
    if len(words) > 3:
        short = " ".join(words[:3])
    if len(short) > 18:
        short = short[:16].rstrip() + "…"

    fg = "#F8FAFC" if dark_bg else "#0F172A"
    bg = "#1E293B" if dark_bg else "#FFFFFF"
    lbl = Text(short, font_size=15, color=fg, weight="BOLD")
    box = RoundedRectangle(
        width=max(0.75, lbl.width + 0.28),
        height=lbl.height + 0.14,
        corner_radius=0.10,
        color=color,
        stroke_width=2.0,
    ).set_fill(bg, opacity=0.95)
    lbl.move_to(box.get_center())
    pill = VGroup(box, lbl)
    pill.next_to(mob, np.array([0, -1, 0]), buff=buff)
    return pill


def animate_appear_with_shadow(
    scene: Any,
    mob: Any,
    pos: tuple[float, float] | np.ndarray,
    *,
    shadow_width: float | None = None,
    with_shadow: bool = True,
    run_time: float = 0.5,
) -> Any:
    """Pop an object cleanly into place over a soft ground shadow."""
    from manim import FadeIn, rate_functions

    target = np.array([pos[0], pos[1], 0.0]) if not isinstance(pos, np.ndarray) else pos.copy()
    mob.move_to(target)
    if with_shadow:
        sw = shadow_width if shadow_width is not None else max(0.55, mob.width * 0.78)
        shadow = make_drop_shadow(width=sw, height=min(0.24, max(0.11, sw * 0.16)), opacity=0.15)
        shadow.move_to(np.array([target[0], mob.get_bottom()[1] - 0.04, 0.0]))
        shadow.set_z_index(-1)
        mob.shadow = shadow
        scene.play(
            FadeIn(shadow),
            FadeIn(mob, scale=0.82, shift=np.array([0, 0.24, 0])),
            run_time=run_time,
            rate_func=rate_functions.ease_out_back,
        )
        return shadow
    scene.play(
        FadeIn(mob, scale=0.82, shift=np.array([0, 0.24, 0])),
        run_time=run_time,
        rate_func=rate_functions.ease_out_back,
    )
    return None


def animate_drive(scene: Any, vehicle: Any, dx: float = 5.4, run_time: float = 2.0) -> None:
    """Translate a vehicle horizontally while spinning any attached wheel sub-parts."""
    from manim import UpdateFromAlphaFunc

    start = vehicle.get_center().copy()
    shadow = getattr(vehicle, "shadow", None)
    shadow_start = shadow.get_center().copy() if shadow is not None else None
    tag = getattr(vehicle, "tag", None)
    tag_start = tag.get_center().copy() if tag is not None else None
    rear = getattr(vehicle, "rear_wheel", None)
    front = getattr(vehicle, "front_wheel", None)
    train_wheels = getattr(vehicle, "wheels", None)
    last_alpha = {"v": 0.0}

    def _update(mob: Any, alpha: float) -> None:
        da = alpha - last_alpha["v"]
        last_alpha["v"] = alpha
        delta = np.array([dx * alpha, 0.0, 0.0])
        mob.move_to(start + delta)
        if shadow is not None and shadow_start is not None:
            shadow.move_to(shadow_start + delta)
        if tag is not None and tag_start is not None:
            tag.move_to(tag_start + delta)
        ang = -3.8 * math.pi * da * (1 if dx >= 0 else -1)
        if rear is not None:
            rear.rotate(ang, about_point=rear.get_center())
        if front is not None:
            front.rotate(ang, about_point=front.get_center())
        if train_wheels is not None:
            for w in train_wheels:
                w.rotate(ang, about_point=w.get_center())

    scene.play(UpdateFromAlphaFunc(vehicle, _update), run_time=run_time)


def animate_launch_rocket(scene: Any, rocket: Any, dy: float = 2.8, run_time: float = 1.9) -> None:
    """Launch a rocket upward with flickering exhaust flame."""
    from manim import UpdateFromAlphaFunc, rate_functions

    start = rocket.get_center().copy()
    flame = getattr(rocket, "flame", None)
    base_h = flame.height if flame is not None else 0.5

    def _update(mob: Any, alpha: float) -> None:
        eased = rate_functions.ease_in_quad(alpha)
        mob.move_to(start + np.array([0.0, dy * eased, 0.0]))
        if flame is not None and base_h > 0:
            pulse = 0.85 + 0.35 * abs(math.sin(alpha * 12 * math.pi))
            flame.stretch_to_fit_height(max(0.18, base_h * pulse))

    scene.play(UpdateFromAlphaFunc(rocket, _update), run_time=run_time)


def animate_fall_and_bounce(scene: Any, mob: Any, floor_y: float = -1.35, bounces: int = 2, run_time_scale: float = 1.0) -> None:
    """Drop an object under gravity and bounce with decreasing height."""
    from manim import rate_functions

    top_y = mob.get_center()[1]
    half_h = mob.height / 2.0
    rest_y = floor_y + half_h
    x = mob.get_center()[0]

    for idx in range(bounces + 1):
        drop_t = max(0.24, (0.50 - idx * 0.10) * run_time_scale)
        scene.play(
            mob.animate.move_to(np.array([x, rest_y, 0.0])),
            run_time=drop_t,
            rate_func=rate_functions.ease_in_quad,
        )
        if idx < bounces:
            next_y = rest_y + (top_y - rest_y) * (0.48 ** (idx + 1))
            rise_t = max(0.22, (0.42 - idx * 0.08) * run_time_scale)
            scene.play(
                mob.animate.move_to(np.array([x, next_y, 0.0])),
                run_time=rise_t,
                rate_func=rate_functions.ease_out_quad,
            )


def animate_orbit(
    scene: Any,
    body: Any,
    center: tuple[float, float] | np.ndarray,
    rx: float = 2.6,
    ry: float = 1.45,
    run_time: float = 2.2,
    *,
    path_color: str = "#38BDF8",
) -> Any:
    """Draw a dashed elliptical orbit path and smoothly orbit `body` around `center`."""
    from manim import Create, DashedVMobject, Ellipse, UpdateFromAlphaFunc

    c = np.array([center[0], center[1], 0.0]) if not isinstance(center, np.ndarray) else center.copy()
    orbit_ring = DashedVMobject(
        Ellipse(width=rx * 2, height=ry * 2, color=path_color, stroke_width=2.0).move_to(c),
        num_dashes=36,
    )
    orbit_ring.set_z_index(-2)
    scene.play(Create(orbit_ring), run_time=0.4)

    def _update(mob: Any, alpha: float) -> None:
        ang = alpha * 2 * math.pi
        mob.move_to(c + np.array([rx * math.cos(ang), ry * math.sin(ang), 0.0]))

    scene.play(UpdateFromAlphaFunc(body, _update), run_time=run_time)
    return orbit_ring


def animate_tick_clock(scene: Any, clock_mob: Any, turns: float = 0.75, run_time: float = 1.6) -> None:
    """Rotate minute and hour hands proportionally on an analog clock."""
    from manim import Rotate

    minute = getattr(clock_mob, "minute_hand", None)
    hour = getattr(clock_mob, "hour_hand", None)
    center = clock_mob.get_center()
    anims = []
    if minute is not None:
        anims.append(Rotate(minute, angle=-turns * 2 * math.pi, about_point=center))
    if hour is not None:
        anims.append(Rotate(hour, angle=-turns * (2 * math.pi / 12), about_point=center))
    if anims:
        scene.play(*anims, run_time=run_time)


def animate_tip_scale(scene: Any, scale_mob: Any, angle_rad: float = 0.22, run_time: float = 1.1) -> None:
    """Tilt a balance_scale beam smoothly around its pivot."""
    from manim import Rotate

    beam = getattr(scale_mob, "beam", None)
    pivot = getattr(scale_mob, "pivot", None)
    left_pan = getattr(scale_mob, "left_pan", None)
    right_pan = getattr(scale_mob, "right_pan", None)
    if beam is None or pivot is None:
        return
    p = pivot.get_center()
    dy = math.sin(angle_rad) * (beam.width / 2.0) * 0.85
    anims = [Rotate(beam, angle=angle_rad, about_point=p)]
    if left_pan is not None:
        anims.append(left_pan.animate.shift(np.array([0, -dy, 0])))
    if right_pan is not None:
        anims.append(right_pan.animate.shift(np.array([0, dy, 0])))
    scene.play(*anims, run_time=run_time)


def animate_flow_tokens(
    scene: Any,
    start_pt: np.ndarray,
    end_pt: np.ndarray,
    *,
    count: int = 3,
    color: str = "#2563EB",
    run_time: float = 1.1,
) -> Any:
    """Draw a sleek arrow and send glowing data/energy tokens across it."""
    from manim import Arrow, Circle, Create, FadeOut, MoveAlongPath, VGroup

    arr = Arrow(
        start_pt,
        end_pt,
        buff=0.14,
        color=color,
        stroke_width=3.5,
        max_tip_length_to_length_ratio=0.18,
    )
    scene.play(Create(arr), run_time=0.45)
    dots = VGroup(*[Circle(radius=0.09, color="#FFFFFF", stroke_width=1.5).set_fill(color, opacity=1.0).move_to(arr.get_start()) for _ in range(count)])
    scene.play(*[MoveAlongPath(d, arr) for d in dots], run_time=run_time)
    scene.play(FadeOut(dots), run_time=0.2)
    return arr


def animate_count_and_group(scene: Any, objs: list[Any], *, color: str = "#2563EB", dark_bg: bool = False) -> Any:
    """Sequentially bounce/pulse each object with a tiny number badge above it."""
    from manim import FadeIn, Indicate, Text, VGroup

    fg = "#F8FAFC" if dark_bg else color
    badges = VGroup()
    for idx, mob in enumerate(objs, start=1):
        b = Text(str(idx), font_size=18, color=fg, weight="BOLD").next_to(mob, np.array([0, 1, 0]), buff=0.10)
        badges.add(b)
        scene.play(Indicate(mob, color="#F59E0B", scale_factor=1.14), FadeIn(b), run_time=0.24)
    return badges


def animate_share_distribute(scene: Any, items: list[Any], targets: list[Any], run_time: float = 1.2) -> None:
    """Visibly distribute items round-robin across recipient targets."""
    if not items or not targets:
        return
    anims = []
    counts = [0] * len(targets)
    for idx, item in enumerate(items):
        t_idx = idx % len(targets)
        row = counts[t_idx] // 2
        col = counts[t_idx] % 2
        counts[t_idx] += 1
        dest = targets[t_idx].get_top() + np.array([(col - 0.5) * 0.52, 0.36 + row * 0.42, 0.0])
        anims.append(item.animate.scale(0.68).move_to(dest))
    scene.play(*anims, run_time=run_time)


def animate_combine(scene: Any, group_a: Any, group_b: Any, center: tuple[float, float] = (0.0, 0.15)) -> None:
    """Slide two object groups together into one combined row."""
    from manim import VGroup

    combined = VGroup(*group_a, *group_b)
    target = combined.copy().arrange(np.array([1, 0, 0]), buff=0.34).move_to(np.array([center[0], center[1], 0.0]))
    if target.width > 11.4:
        target.scale_to_fit_width(11.4)
    scene.play(*[m.animate.move_to(t.get_center()) for m, t in zip(combined, target)], run_time=0.95)


def animate_rain_and_evaporate(scene: Any, cloud_mob: Any, water_y: float = -1.95) -> None:
    """Animate rising steam dashes and falling raindrops from a cloud."""
    from manim import Create, FadeOut, Line, VGroup

    cx = cloud_mob.get_center()[0]
    cy = cloud_mob.get_bottom()[1]
    steam = VGroup(*[
        Line(np.array([cx - 3.0 + i * 0.55, water_y + 0.15, 0]), np.array([cx - 2.6 + i * 0.55, cy - 0.15, 0]), color="#38BDF8", stroke_width=3.2)
        for i in range(3)
    ])
    steam.set_z_index(-1)
    drops = VGroup(*[
        Line(np.array([cx - 0.6 + i * 0.30, cy - 0.05, 0]), np.array([cx - 0.72 + i * 0.30, water_y + 0.25, 0]), color="#0284C7", stroke_width=3.0)
        for i in range(5)
    ])
    drops.set_z_index(-1)
    scene.play(Create(steam, lag_ratio=0.15), run_time=0.65)
    scene.play(Create(drops, lag_ratio=0.12), run_time=0.75)
    scene.play(FadeOut(steam), run_time=0.3)


def animate_fill_level(scene: Any, mob: Any, factor: float = 1.45, run_time: float = 0.9) -> None:
    """Grow liquid/mercury column upward from its bottom edge."""
    bar = getattr(mob, "mercury", None) or getattr(mob, "liquid", None)
    if bar is None:
        return
    bottom = bar.get_bottom()
    scene.play(bar.animate.stretch_to_fit_height(min(1.15, bar.height * factor)).move_to(np.array([bottom[0], bottom[1] + min(1.15, bar.height * factor) / 2.0, 0])), run_time=run_time)


def animate_swing_pendulum(scene: Any, pendulum: Any, angle_rad: float = 0.42, run_time: float = 1.6) -> None:
    """Swing a pendulum smoothly left and right around its pivot."""
    from manim import Rotate, rate_functions

    arm = getattr(pendulum, "arm", None)
    pivot = getattr(pendulum, "pivot_point", None)
    if arm is None or pivot is None:
        return
    scene.play(Rotate(arm, angle=angle_rad, about_point=pivot), run_time=run_time * 0.35, rate_func=rate_functions.ease_in_out_sine)
    scene.play(Rotate(arm, angle=-2 * angle_rad, about_point=pivot), run_time=run_time * 0.45, rate_func=rate_functions.ease_in_out_sine)
    scene.play(Rotate(arm, angle=angle_rad, about_point=pivot), run_time=run_time * 0.3, rate_func=rate_functions.ease_in_out_sine)


def animate_rotate_gear(scene: Any, gear: Any, turns: float = 0.75, run_time: float = 1.5) -> None:
    from manim import Rotate

    scene.play(Rotate(gear, angle=-turns * 2 * math.pi, about_point=gear.get_center()), run_time=run_time)


def animate_pulse_glow(scene: Any, mob: Any, color: str = "#FACC15", run_time: float = 0.7) -> None:
    """Expand a soft circular glow pulse behind an object."""
    from manim import Circle, FadeOut

    ring = Circle(radius=max(0.35, max(mob.width, mob.height) * 0.48), color=color, stroke_width=4).move_to(mob.get_center())
    scene.add(ring)
    scene.play(ring.animate.scale(1.45).set_stroke(opacity=0), run_time=run_time)
    scene.play(FadeOut(ring), run_time=0.08)


def animate_grow(scene: Any, mob: Any, target_scale: float = 1.25, run_time: float = 0.85) -> None:
    """Grow an object upward from its base."""
    from manim import rate_functions

    bottom = mob.get_bottom()
    scene.play(
        mob.animate.scale(target_scale, about_point=bottom),
        run_time=run_time,
        rate_func=rate_functions.ease_out_back,
    )


# ---------------------------------------------------------------------------
# Attractive Card, Badge & Playful Micro-Animation Helpers
# ---------------------------------------------------------------------------
def make_soft_card(
    width: float,
    height: float,
    accent: str = "#2563EB",
    *,
    fill: str = "#FFFFFF",
    corner_radius: float = 0.22,
    stroke_width: float = 2.6,
    with_shadow: bool = True,
) -> Any:
    """Build a crisp rounded card with an optional soft offset drop shadow."""
    from manim import RoundedRectangle, VGroup

    body = RoundedRectangle(
        width=width,
        height=height,
        corner_radius=corner_radius,
        color=accent,
        stroke_width=stroke_width,
    ).set_fill(fill, opacity=0.98)
    if not with_shadow:
        return body
    shadow = (
        RoundedRectangle(
            width=width,
            height=height,
            corner_radius=corner_radius,
            color="#94A3B8",
            stroke_width=0,
        )
        .set_fill("#0F172A", opacity=0.08)
        .shift(np.array([0.09, -0.10, 0.0]))
    )
    shadow.set_z_index(-2)
    return VGroup(shadow, body)


def make_tinted_icon_card(
    mob: Any,
    label: str | None = None,
    accent: str = "#2563EB",
    *,
    fill: str = "#F8FAFC",
    width: float | None = None,
    height: float | None = None,
    dark_bg: bool = False,
) -> Any:
    """Frame any illustrated SVG object cleanly inside a soft tinted card with optional pill label."""
    from manim import VGroup

    pad_x = 0.52
    pad_y = 0.48
    cw = width if width is not None else max(1.65, float(mob.width) + pad_x)
    ch = height if height is not None else max(1.65, float(mob.height) + pad_y)
    # Proportionally fit icon inside card bounds with crisp breathing room
    max_iw = max(0.45, cw * 0.72)
    max_ih = max(0.45, ch * 0.72)
    mw = float(getattr(mob, "width", 0.0) or 0.0)
    mh = float(getattr(mob, "height", 0.0) or 0.0)
    if mw > 1e-4 and mh > 1e-4:
        fit = min(max_iw / mw, max_ih / mh)
        # Scale down overflows; gently boost tiny icons up to 1.45x so cards look bold & balanced
        if fit < 1.0 or fit > 1.25:
            mob.scale(min(fit, 1.45))
    card_fill = "#1E293B" if dark_bg else fill
    card = make_soft_card(cw, ch, accent=accent, fill=card_fill, with_shadow=not dark_bg)
    mob.move_to(card[-1].get_center())
    parts = [card, mob]
    if label:
        pill = add_object_tag(card[-1], label, accent, dark_bg=dark_bg, buff=0.14)
        parts.append(pill)
    return VGroup(*parts)


def animate_sparkle_burst(
    scene: Any,
    center: tuple[float, float] | np.ndarray,
    *,
    color: str = "#FACC15",
    count: int = 6,
    radius: float = 0.85,
    run_time: float = 0.48,
) -> None:
    """Play a tiny celebratory sparkle burst around a newly revealed hero object."""
    from manim import Dot, FadeOut, VGroup, rate_functions

    c = np.array([center[0], center[1], 0.0]) if not isinstance(center, np.ndarray) else np.array([center[0], center[1], 0.0])
    sparks = VGroup()
    targets: list[np.ndarray] = []
    palette = [color, "#38BDF8", "#F97316", "#22C55E"]
    for i in range(count):
        ang = i * (2 * math.pi / count) + 0.35
        d = Dot(c + np.array([math.cos(ang) * radius * 0.25, math.sin(ang) * radius * 0.25, 0]), radius=0.065, color=palette[i % len(palette)])
        sparks.add(d)
        targets.append(c + np.array([math.cos(ang) * radius, math.sin(ang) * radius, 0]))
    scene.add(sparks)
    scene.play(
        *[d.animate.move_to(t).scale(0.35).set_opacity(0.0) for d, t in zip(sparks, targets)],
        run_time=run_time,
        rate_func=rate_functions.ease_out_cubic,
    )
    scene.remove(sparks)


def animate_idle_float(
    scene: Any,
    mobs: list[Any],
    *,
    amplitude: float = 0.08,
    run_time: float = 1.0,
) -> None:
    """Gentle vertical bob/breathe motion keeping hero illustrations feeling alive."""
    from manim import UpdateFromAlphaFunc

    if not mobs:
        return
    starts = [m.get_center().copy() for m in mobs]
    phases = [idx * 1.05 for idx in range(len(mobs))]

    def _bob(mob: Any, alpha: float) -> None:
        for m, st, ph in zip(mobs, starts, phases):
            dy = amplitude * math.sin(alpha * 2 * math.pi + ph)
            m.move_to(st + np.array([0.0, dy, 0.0]))

    scene.play(UpdateFromAlphaFunc(mobs[0], _bob), run_time=run_time)


def animate_curved_connector(
    scene: Any,
    start_pt: np.ndarray,
    end_pt: np.ndarray,
    *,
    color: str = "#2563EB",
    angle: float = 0.38,
    run_time: float = 0.65,
) -> Any:
    """Draw a smooth curved arrow connecting two objects and send a glowing dot across."""
    from manim import Create, CurvedArrow, Dot, FadeOut, MoveAlongPath

    arr = CurvedArrow(start_pt, end_pt, angle=angle, color=color, stroke_width=3.6, tip_length=0.20)
    scene.play(Create(arr), run_time=run_time * 0.55)
    dot = Dot(arr.get_start(), radius=0.085, color=color)
    scene.play(MoveAlongPath(dot, arr), run_time=run_time * 0.65)
    scene.play(FadeOut(dot), run_time=0.12)
    return arr


def animate_slide_exit(
    scene: Any,
    mobs: list[Any],
    *,
    shift: tuple[float, float] = (0.0, -0.45),
    run_time: float = 0.35,
) -> None:
    """Smoothly fade and slide objects off stage between visual beats."""
    from manim import FadeOut, VGroup

    if not mobs:
        return
    scene.play(FadeOut(VGroup(*mobs), shift=np.array([shift[0], shift[1], 0.0])), run_time=run_time)
