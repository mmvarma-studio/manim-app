"""Bright 2D Physics animation scenes (zero AI, zero LaTeX required).

Topics:
  1. phys_phase_change       — Why Does Ice Melt? (supports step_mode for 6-scene scripts)
  2. phys_newtons_second_law — F = m × a cart acceleration comparison
  3. phys_projectile_motion  — Parabolic trajectory with vx / vy components
  4. phys_waves_sound        — Transverse & longitudinal wave properties (v = fλ)
  5. phys_optics_refraction  — Snell's Law refraction + convex lens ray diagram
  6. phys_energy_pendulum    — Swinging pendulum with live PE / KE conservation bars
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from engine.objects.physics_builders import (
    make_convex_lens,
    make_force_arrow,
    make_glass_container,
    make_heat_arrows,
    make_ice_cubes,
    make_particle_cluster,
    make_pendulum,
    make_thermometer,
)
from engine.subjects.models import UniversalPlan


def _header(scene: Any, badge: str, title: str, color: str = "#0284C7") -> None:
    from engine.generator.visual_math_scenes import _light_header

    _light_header(scene, badge, title, color)


def _footer_note(scene: Any, text: str) -> None:
    from manim import FadeIn, Text

    t = Text(text[:112], font_size=15, color="#475569").move_to(np.array([0.0, -3.45, 0.0]))
    if t.width > 12.2:
        t.scale_to_fit_width(12.2)
    scene.play(FadeIn(t), run_time=0.35)


def _caption_bar(scene: Any, caption: str) -> None:
    from manim import FadeIn, RoundedRectangle, Text, VGroup

    if not caption:
        return
    clean = caption.strip()[:120]
    t = Text(clean, font_size=16, color="#0F172A")
    if t.width > 11.4:
        t.scale_to_fit_width(11.4)
    bg = (
        RoundedRectangle(corner_radius=0.12, width=t.width + 0.55, height=t.height + 0.24, color="#CBD5E1", stroke_width=2)
        .set_fill("#FFFFFF", opacity=0.95)
    )
    t.move_to(bg.get_center())
    bar = VGroup(bg, t).move_to(np.array([0.0, -3.05, 0.0]))
    scene.play(FadeIn(bar), run_time=0.4)


def _card(w: float, h: float, stroke: str = "#CBD5E1", fill: str = "#FFFFFF") -> Any:
    from engine.actions.choreography import make_soft_card

    return make_soft_card(w, h, accent=stroke, fill=fill, corner_radius=0.18, stroke_width=2.5, with_shadow=True)


# =====================================================================
# 1. PHASE CHANGE — WHY DOES ICE MELT? (supports full + 6 step_modes)
# =====================================================================
def _scene_phys_phase_change(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, Create, FadeIn, FadeOut, Line, Rectangle, RoundedRectangle, Text, Transform, VGroup, Write

    step_mode = str(plan.metadata.get("step_mode", "full")).lower()
    caption = str(plan.metadata.get("caption", "")).strip()

    if step_mode == "starting":
        _header(scene, "Physics · Step 1 of 6", plan.title or "Starting Condition: Solid Ice at 0°C", "#0284C7")
        table = Line(np.array([-5.6, -1.75, 0]), np.array([-0.6, -1.75, 0]), color="#78350F", stroke_width=7)
        glass, _ = make_glass_container(width=2.5, height=2.5, fill_ratio=0.0)
        glass.move_to(np.array([-3.1, -0.45, 0]))
        ice = make_ice_cubes(count=3, size=0.66).move_to(np.array([-3.1, -0.95, 0]))
        temp_pill = Text("Temp: 0°C (Solid)", font_size=22, color="#0284C7", weight="BOLD").move_to(np.array([-3.1, 1.35, 0]))

        zoom_card = _card(5.2, 3.2, stroke="#0284C7", fill="#F0F9FF").move_to(np.array([2.9, -0.2, 0]))
        zoom_title = Text("Zoom: Crystal Lattice", font_size=22, color="#0C4A6E", weight="BOLD").move_to(np.array([2.9, 1.0, 0]))
        lattice, dots = make_particle_cluster("solid", box_w=3.2, box_h=1.9)
        lattice.move_to(np.array([2.9, -0.35, 0]))
        zoom_note = Text("Fixed positions · slight vibration", font_size=17, color="#334155").move_to(np.array([2.9, -1.5, 0]))
        conn = Arrow(np.array([-1.8, -0.5, 0]), np.array([0.25, -0.2, 0]), buff=0.08, color="#0284C7", stroke_width=4)

        scene.play(Create(table), Create(glass), FadeIn(ice), Write(temp_pill), run_time=0.9)
        scene.play(Create(conn), FadeIn(zoom_card), Write(zoom_title), Create(lattice), FadeIn(zoom_note), run_time=1.0)
        # Gentle lattice vibration
        for _ in range(2):
            scene.play(*[m.animate.move_to(base + np.array([0.05 if i % 2 == 0 else -0.05, 0.03, 0])) for i, (m, base) in enumerate(dots)], run_time=0.28)
            scene.play(*[m.animate.move_to(base) for m, base in dots], run_time=0.28)
        _caption_bar(scene, caption)
        scene.wait(0.8)
        return

    if step_mode == "heating":
        _header(scene, "Physics · Step 2 of 6", plan.title or "Heating Process: Energy Transfer", "#EA580C")
        table = Line(np.array([-3.2, -1.9, 0]), np.array([3.2, -1.9, 0]), color="#78350F", stroke_width=7)
        glass, _ = make_glass_container(width=2.8, height=2.6, fill_ratio=0.14, liquid_color="#BAE6FD")
        glass.move_to(np.array([0.0, -0.55, 0]))
        ice = make_ice_cubes(count=3, size=0.68).move_to(np.array([0.0, -1.0, 0]))
        heat_l = make_heat_arrows(count=2, color="#EA580C").rotate(-math.pi / 2).move_to(np.array([-2.6, -0.55, 0]))
        heat_r = make_heat_arrows(count=2, color="#EA580C").rotate(math.pi / 2).move_to(np.array([2.6, -0.55, 0]))
        heat_b = make_heat_arrows(count=3, color="#DC2626").scale(0.85).move_to(np.array([0.0, -2.55, 0]))
        lbl = Text("Heat Energy Flows: Surroundings → Ice", font_size=26, color="#EA580C", weight="BOLD").move_to(np.array([0.0, 1.5, 0]))
        scene.play(Create(table), Create(glass), FadeIn(ice), Write(lbl), run_time=0.8)
        scene.play(FadeIn(heat_l), FadeIn(heat_r), FadeIn(heat_b), run_time=0.6)
        scene.play(heat_l.animate.shift(np.array([0.55, 0, 0])), heat_r.animate.shift(np.array([-0.55, 0, 0])), heat_b.animate.shift(np.array([0, 0.35, 0])), run_time=0.85)
        scene.play(heat_l.animate.shift(np.array([0.15, 0, 0])), heat_r.animate.shift(np.array([-0.15, 0, 0])), run_time=0.55)
        _caption_bar(scene, caption)
        _footer_note(scene, "Heat is energy in transit — it breaks intermolecular bonds without raising pure ice's temperature during melting.")
        scene.wait(0.8)
        return

    if step_mode == "particles":
        _header(scene, "Physics · Step 3 of 6", plan.title or "Particle Visualization: Energy Increases Vibration", "#7C3AED")
        box = _card(6.6, 3.3, stroke="#7C3AED", fill="#F5F3FF").move_to(np.array([0.0, -0.1, 0]))
        lattice, dots = make_particle_cluster("solid", box_w=4.4, box_h=2.2, dot_color="#0284C7")
        lattice.move_to(np.array([0.0, -0.1, 0]))
        status = Text("Low Energy → Gentle Vibration", font_size=24, color="#0284C7", weight="BOLD").move_to(np.array([0.0, 1.95, 0]))
        scene.play(FadeIn(box), Create(lattice), Write(status), run_time=0.8)
        for amp, col, txt in ((0.06, "#0284C7", "Low Energy → Gentle Vibration"), (0.14, "#F59E0B", "More Heat → Faster Vibration"), (0.24, "#DC2626", "High Energy → Bonds Begin Weakening")):
            ns = Text(txt, font_size=24, color=col, weight="BOLD").move_to(status.get_center())
            scene.play(Transform(status, ns), *[m.animate.set_fill(col, opacity=0.95).move_to(base + np.array([amp if i % 2 == 0 else -amp, amp * 0.6 if i % 3 == 0 else -amp * 0.6, 0])) for i, (m, base) in enumerate(dots)], run_time=0.45)
            scene.play(*[m.animate.move_to(base) for m, base in dots], run_time=0.35)
        _caption_bar(scene, caption)
        scene.wait(0.7)
        return

    if step_mode == "melting":
        _header(scene, "Physics · Step 4 of 6", plan.title or "Melting Process: Solid Lattice → Liquid Flow", "#0EA5E9")
        left_card = _card(4.6, 3.1, stroke="#0284C7", fill="#F0F9FF").move_to(np.array([-3.3, -0.15, 0]))
        right_card = _card(4.6, 3.1, stroke="#0EA5E9", fill="#ECFEFF").move_to(np.array([3.3, -0.15, 0]))
        l_lbl = Text("Solid Ice (Fixed)", font_size=22, color="#0C4A6E", weight="BOLD").move_to(np.array([-3.3, 1.05, 0]))
        r_lbl = Text("Liquid Water (Flowing)", font_size=22, color="#0369A1", weight="BOLD").move_to(np.array([3.3, 1.05, 0]))
        solid_grp, _ = make_particle_cluster("solid", box_w=3.1, box_h=1.8)
        solid_grp.move_to(np.array([-3.3, -0.35, 0]))
        liquid_grp, l_dots = make_particle_cluster("liquid", box_w=3.2, box_h=1.8, dot_color="#0EA5E9")
        liquid_grp.move_to(np.array([3.3, -0.35, 0]))
        arr = Arrow(np.array([-0.85, -0.15, 0]), np.array([0.85, -0.15, 0]), buff=0.06, color="#EA580C", stroke_width=6)
        arr_lbl = Text("+ Heat", font_size=22, color="#EA580C", weight="BOLD").next_to(arr, np.array([0, 1, 0]), buff=0.16)
        scene.play(FadeIn(left_card), Write(l_lbl), Create(solid_grp), run_time=0.8)
        scene.play(Create(arr), Write(arr_lbl), FadeIn(right_card), Write(r_lbl), Create(liquid_grp), run_time=0.9)
        for _ in range(2):
            scene.play(*[m.animate.move_to(base + np.array([0.16 if i % 2 == 0 else -0.14, 0.12 if i % 3 == 0 else -0.1, 0])) for i, (m, base) in enumerate(l_dots)], run_time=0.45)
            scene.play(*[m.animate.move_to(base + np.array([-0.12 if i % 2 == 0 else 0.14, -0.1 if i % 3 == 0 else 0.12, 0])) for i, (m, base) in enumerate(l_dots)], run_time=0.45)
        _caption_bar(scene, caption)
        _footer_note(scene, "Water molecules break free from fixed lattice positions and slide past one another.")
        scene.wait(0.7)
        return

    if step_mode == "thermometer":
        _header(scene, "Physics · Step 5 of 6", plan.title or "Thermometer: Temperature Stays at 0°C", "#DC2626")
        therm, _, _ = make_thermometer(temp_c=0.0, min_c=-20.0, max_c=100.0, height=3.1)
        therm.move_to(np.array([-4.0, -0.15, 0]))

        # Mini heating curve showing flat 0°C plateau
        ox, oy = -1.2, -1.6
        ax_x = Arrow(np.array([ox, oy, 0]), np.array([ox + 6.4, oy, 0]), buff=0, color="#334155", stroke_width=3.5)
        ax_y = Arrow(np.array([ox, oy, 0]), np.array([ox, oy + 3.4, 0]), buff=0, color="#334155", stroke_width=3.5)
        xl = Text("Heat Energy Added →", font_size=18, color="#334155").move_to(np.array([ox + 3.2, oy - 0.38, 0]))
        yl = Text("Temp (°C)", font_size=18, color="#334155").move_to(np.array([ox + 0.0, oy + 3.65, 0]))
        seg1 = Line(np.array([ox + 0.2, oy + 0.45, 0]), np.array([ox + 1.6, oy + 1.3, 0]), color="#0284C7", stroke_width=6)
        plat = Line(np.array([ox + 1.6, oy + 1.3, 0]), np.array([ox + 4.4, oy + 1.3, 0]), color="#DC2626", stroke_width=7)
        seg3 = Line(np.array([ox + 4.4, oy + 1.3, 0]), np.array([ox + 5.9, oy + 2.8, 0]), color="#0EA5E9", stroke_width=6)
        p_lbl = Text("0°C Melting Plateau (Ice + Water)", font_size=18, color="#DC2626", weight="BOLD").move_to(np.array([ox + 3.0, oy + 1.72, 0]))
        l1 = Text("Ice", font_size=16, color="#0284C7").move_to(np.array([ox + 0.75, oy + 1.05, 0]))
        l3 = Text("Water", font_size=16, color="#0EA5E9").move_to(np.array([ox + 5.3, oy + 2.65, 0]))

        scene.play(FadeIn(therm), Create(ax_x), Create(ax_y), Write(xl), Write(yl), run_time=0.8)
        scene.play(Create(seg1), Write(l1), run_time=0.6)
        scene.play(Create(plat), Write(p_lbl), run_time=1.0)
        scene.play(Create(seg3), Write(l3), run_time=0.65)
        _caption_bar(scene, caption)
        _footer_note(scene, "At 1 atm, pure ice and liquid water stay at ~0°C until all ice has melted (latent heat of fusion).")
        scene.wait(0.8)
        return

    if step_mode == "comparison":
        _header(scene, "Physics · Step 6 of 6", plan.title or "Final Result: Solid vs Liquid Water", "#0284C7")
        left_c = _card(4.9, 3.2, stroke="#0284C7", fill="#F0F9FF").move_to(np.array([-3.0, -0.05, 0]))
        right_c = _card(4.9, 3.2, stroke="#0EA5E9", fill="#ECFEFF").move_to(np.array([3.0, -0.05, 0]))
        lt = Text("SOLID (Ice)", font_size=24, color="#0C4A6E", weight="BOLD").move_to(np.array([-3.0, 1.15, 0]))
        rt = Text("LIQUID (Water)", font_size=24, color="#0369A1", weight="BOLD").move_to(np.array([3.0, 1.15, 0]))
        sg, _ = make_particle_cluster("solid", box_w=3.2, box_h=1.7)
        sg.move_to(np.array([-3.0, -0.1, 0]))
        lg, _ = make_particle_cluster("liquid", box_w=3.2, box_h=1.7, dot_color="#0EA5E9")
        lg.move_to(np.array([3.0, -0.1, 0]))
        ln = Text("Fixed shape · Ordered lattice", font_size=17, color="#334155").move_to(np.array([-3.0, -1.25, 0]))
        rn = Text("Takes container shape · Flows freely", font_size=17, color="#334155").move_to(np.array([3.0, -1.25, 0]))
        scene.play(FadeIn(left_c), Write(lt), Create(sg), Write(ln), FadeIn(right_c), Write(rt), Create(lg), Write(rn), run_time=1.0)
        _caption_bar(scene, caption)
        _footer_note(scene, "Melting is a physical phase change — water molecules (H₂O) remain intact throughout.")
        scene.wait(1.2)
        return

    # Full single-scene overview animation
    _header(scene, "Physics · Phase Change", plan.title or "Why Does Ice Melt When We Heat It?", "#0284C7")
    glass, _ = make_glass_container(width=2.3, height=2.2, fill_ratio=0.18, liquid_color="#BAE6FD")
    glass.move_to(np.array([-4.4, -0.5, 0]))
    ice = make_ice_cubes(count=3, size=0.56).move_to(np.array([-4.4, -0.9, 0]))
    heat = make_heat_arrows(count=3, color="#EA580C").scale(0.65).move_to(np.array([-4.4, -2.05, 0]))
    solid_p, s_dots = make_particle_cluster("solid", box_w=2.4, box_h=1.6)
    solid_p.move_to(np.array([-0.7, -0.3, 0]))
    s_lbl = Text("Solid Ice (0°C)", font_size=19, color="#0C4A6E", weight="BOLD").move_to(np.array([-0.7, 1.0, 0]))
    liquid_p, _ = make_particle_cluster("liquid", box_w=2.4, box_h=1.6, dot_color="#0EA5E9")
    liquid_p.move_to(np.array([2.6, -0.3, 0]))
    l_lbl = Text("Liquid Water", font_size=19, color="#0369A1", weight="BOLD").move_to(np.array([2.6, 1.0, 0]))
    therm, _, _ = make_thermometer(temp_c=0.0, min_c=-20.0, max_c=100.0, height=2.5)
    therm.move_to(np.array([5.1, -0.35, 0]))
    arr1 = Arrow(np.array([-3.0, -0.3, 0]), np.array([-2.0, -0.3, 0]), buff=0.05, color="#EA580C", stroke_width=5)
    arr2 = Arrow(np.array([0.6, -0.3, 0]), np.array([1.3, -0.3, 0]), buff=0.05, color="#EA580C", stroke_width=5)

    scene.play(Create(glass), FadeIn(ice), FadeIn(heat), run_time=0.8)
    scene.play(Create(arr1), Create(solid_p), Write(s_lbl), run_time=0.8)
    for _ in range(2):
        scene.play(*[m.animate.move_to(base + np.array([0.08 if i % 2 == 0 else -0.08, 0.05, 0])) for i, (m, base) in enumerate(s_dots)], run_time=0.28)
        scene.play(*[m.animate.move_to(base) for m, base in s_dots], run_time=0.28)
    scene.play(Create(arr2), Create(liquid_p), Write(l_lbl), FadeIn(therm), run_time=0.95)
    _caption_bar(scene, caption)
    _footer_note(scene, "Pure ice & water stay at ~0°C (1 atm) while melting absorbs latent heat — Heat ≠ Temperature.")
    scene.wait(1.2)


# =====================================================================
# 2. NEWTON'S SECOND LAW (F = m × a)
# =====================================================================
def _scene_phys_newtons_second_law(scene: Any, plan: UniversalPlan) -> None:
    from manim import Create, FadeIn, Line, RoundedRectangle, Text, VGroup, Write

    _header(scene, "Physics · Mechanics", plan.title or "Newton's Second Law: F = m × a", "#2563EB")
    f_n = float(plan.metadata.get("force_n", 12.0))
    m_l = float(plan.metadata.get("mass_light_kg", 2.0))
    a_l = float(plan.metadata.get("accel_light_ms2", 6.0))
    m_h = float(plan.metadata.get("mass_heavy_kg", 6.0))
    a_h = float(plan.metadata.get("accel_heavy_ms2", 2.0))

    eq_pill = Text(f"F = m × a   (Same Force F = {f_n:g} N)", font_size=26, color="#1D4ED8", weight="BOLD").move_to(np.array([0.0, 1.85, 0]))
    track1 = Line(np.array([-5.6, 0.15, 0]), np.array([5.6, 0.15, 0]), color="#64748B", stroke_width=4)
    track2 = Line(np.array([-5.6, -2.05, 0]), np.array([5.6, -2.05, 0]), color="#64748B", stroke_width=4)

    box_l = VGroup(
        RoundedRectangle(corner_radius=0.1, width=1.15, height=0.85, color="#0284C7", stroke_width=3).set_fill("#BAE6FD", opacity=0.95),
        Text(f"{m_l:g} kg", font_size=21, color="#0C4A6E", weight="BOLD"),
    ).move_to(np.array([-3.6, 0.62, 0]))
    box_h = VGroup(
        RoundedRectangle(corner_radius=0.1, width=1.75, height=1.1, color="#B45309", stroke_width=3).set_fill("#FDE68A", opacity=0.95),
        Text(f"{m_h:g} kg", font_size=22, color="#78350F", weight="BOLD"),
    ).move_to(np.array([-3.4, -1.45, 0]))

    f1 = make_force_arrow((-5.2, 0.62), (-4.25, 0.62), f"F = {f_n:g} N", "#DC2626")
    f2 = make_force_arrow((-5.2, -1.45), (-4.3, -1.45), f"F = {f_n:g} N", "#DC2626")
    lbl_l = Text(f"Light mass → a = {a_l:g} m/s² (FAST)", font_size=21, color="#0284C7", weight="BOLD").move_to(np.array([1.9, 1.0, 0]))
    lbl_h = Text(f"Heavy mass → a = {a_h:g} m/s² (SLOW)", font_size=21, color="#B45309", weight="BOLD").move_to(np.array([1.9, -1.1, 0]))

    scene.play(Write(eq_pill), Create(track1), Create(track2), FadeIn(box_l), FadeIn(box_h), run_time=0.9)
    scene.play(FadeIn(f1), FadeIn(f2), Write(lbl_l), Write(lbl_h), run_time=0.7)
    scene.play(
        box_l.animate.shift(np.array([6.8, 0, 0])),
        box_h.animate.shift(np.array([2.4, 0, 0])),
        run_time=1.8,
    )
    _footer_note(scene, "Simplified frictionless surface. For the same force, acceleration is inversely proportional to mass.")
    scene.wait(1.0)


# =====================================================================
# 3. PROJECTILE MOTION
# =====================================================================
def _scene_phys_projectile_motion(scene: Any, plan: UniversalPlan) -> None:
    from manim import Create, Dot, FadeIn, Line, Text, VMobject, Write

    _header(scene, "Physics · Kinematics", plan.title or "Projectile Motion: Parabolic Trajectory", "#0D9488")
    v0 = float(plan.metadata.get("v0_ms", 20.0))
    theta_deg = float(plan.metadata.get("angle_deg", 45.0))
    g = float(plan.metadata.get("gravity_ms2", 9.8))

    ground = Line(np.array([-5.8, -1.9, 0]), np.array([5.8, -1.9, 0]), color="#334155", stroke_width=4)
    ox, oy = -4.6, -1.9
    pts = [
        np.array([ox + 9.2 * t, oy + 3.6 * (4.0 * t * (1.0 - t)), 0.0])
        for t in np.linspace(0.0, 1.0, 28)
    ]
    curve = VMobject(color="#0284C7", stroke_width=4.5)
    curve.set_points_smoothly(pts)
    ball = Dot(pts[0], radius=0.18, color="#EA580C").set_stroke("#9A3412", width=2.5)

    r_m = (v0 * v0 * math.sin(2.0 * math.radians(theta_deg))) / g
    h_m = (v0 * math.sin(math.radians(theta_deg))) ** 2 / (2.0 * g)
    info = Text(f"v₀ = {v0:g} m/s · θ = {theta_deg:g}° · Max H ≈ {h_m:.1f} m · Range ≈ {r_m:.1f} m", font_size=20, color="#0F172A", weight="BOLD").move_to(np.array([0.0, 2.05, 0]))
    vx_note = make_force_arrow((-4.6, -1.9), (-2.8, -1.9), "vₓ (const)", "#16A34A")
    peak_lbl = Text("Peak: vᵧ = 0", font_size=18, color="#DC2626", weight="BOLD").move_to(np.array([0.0, 2.4 - 0.85, 0]))

    scene.play(Create(ground), Write(info), FadeIn(ball), FadeIn(vx_note), run_time=0.8)
    scene.play(Create(curve), ball.animate.move_to(pts[len(pts) // 2]), run_time=1.3)
    scene.play(Write(peak_lbl), ball.animate.move_to(pts[-1]), run_time=1.1)
    _footer_note(scene, "Air resistance neglected. Horizontal velocity vₓ stays constant while gravity changes vᵧ.")
    scene.wait(1.0)


# =====================================================================
# 4. WAVES & SOUND
# =====================================================================
def _scene_phys_waves_sound(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, Create, Dot, FadeIn, Line, Text, VGroup, VMobject, Write

    _header(scene, "Physics · Waves & Sound", plan.title or "Waves & Sound: v = f × λ", "#7C3AED")
    freq = float(plan.metadata.get("frequency_hz", 2.0))
    wl = float(plan.metadata.get("wavelength_m", 1.5))
    spd = float(plan.metadata.get("speed_ms", 3.0))

    eq = Text(f"v = f × λ   →   {freq:g} Hz × {wl:g} m = {spd:g} m/s", font_size=24, color="#6D28D9", weight="BOLD").move_to(np.array([0.0, 1.95, 0]))
    mid_y = 0.55
    axis = Line(np.array([-5.2, mid_y, 0]), np.array([5.2, mid_y, 0]), color="#94A3B8", stroke_width=2.5)
    xs = np.linspace(-5.0, 5.0, 80)
    pts = [np.array([float(x), mid_y + 0.82 * math.sin(1.25 * float(x)), 0.0]) for x in xs]
    wave = VMobject(color="#7C3AED", stroke_width=5)
    wave.set_points_smoothly(pts)

    # Wavelength marker between two peaks
    p1_x = math.pi / (2.0 * 1.25)
    p2_x = p1_x + (2.0 * math.pi) / 1.25
    wl_arr = Arrow(np.array([p1_x - 2.5, mid_y + 1.0, 0]), np.array([p2_x - 2.5, mid_y + 1.0, 0]), buff=0, color="#0284C7", stroke_width=4)
    wl_lbl = Text("Wavelength (λ)", font_size=18, color="#0284C7", weight="BOLD").next_to(wl_arr, np.array([0, 1, 0]), buff=0.08)

    # Longitudinal compression / rarefaction strip below
    l_lbl = Text("Longitudinal Sound Wave (Compressions & Rarefactions)", font_size=18, color="#0F172A", weight="BOLD").move_to(np.array([0.0, -1.05, 0]))
    dots = VGroup()
    for i in range(28):
        base_x = -5.0 + i * (10.0 / 27.0)
        shift = 0.22 * math.sin(1.6 * base_x)
        dots.add(Dot(np.array([base_x + shift, -1.7, 0.0]), radius=0.08, color="#0EA5E9"))

    scene.play(Write(eq), Create(axis), Create(wave), run_time=1.0)
    scene.play(Create(wl_arr), Write(wl_lbl), Write(l_lbl), FadeIn(dots, lag_ratio=0.04), run_time=1.0)
    _footer_note(scene, "Transverse waves oscillate perpendicular to travel; sound waves oscillate parallel (compressions).")
    scene.wait(1.1)


# =====================================================================
# 5. OPTICS — REFRACTION (SNELL'S LAW) & CONVEX LENS
# =====================================================================
def _scene_phys_optics_refraction(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, Create, DashedLine, FadeIn, Line, Rectangle, Text, VGroup, Write

    _header(scene, "Physics · Optics", plan.title or "Refraction (Snell's Law) & Convex Lens", "#0284C7")

    # Left: Air -> Glass refraction
    glass_block = Rectangle(width=4.6, height=1.7, color="#0284C7", stroke_width=2.5).set_fill("#BAE6FD", opacity=0.45).move_to(np.array([-3.2, -0.95, 0]))
    normal = DashedLine(np.array([-3.2, 1.35, 0]), np.array([-3.2, -2.0, 0]), color="#475569", stroke_width=2.5)
    inc = Arrow(np.array([-5.1, 1.3, 0]), np.array([-3.2, -0.1, 0]), buff=0, color="#EA580C", stroke_width=5)
    ref = Arrow(np.array([-3.2, -0.1, 0]), np.array([-2.3, -1.75, 0]), buff=0, color="#DC2626", stroke_width=5)
    air_t = Text("Air (n₁ = 1.0)", font_size=17, color="#334155").move_to(np.array([-4.5, 0.25, 0]))
    gl_t = Text("Glass (n₂ = 1.5)", font_size=17, color="#0C4A6E", weight="BOLD").move_to(np.array([-4.5, -1.45, 0]))
    snell = Text("n₁ sin θ₁ = n₂ sin θ₂", font_size=20, color="#0F172A", weight="BOLD").move_to(np.array([-3.2, 1.75, 0]))

    # Right: Convex Lens diagram
    lens = make_convex_lens(height=2.8).move_to(np.array([3.2, -0.15, 0]))
    opt_ax = Line(np.array([0.8, -0.15, 0]), np.array([5.8, -0.15, 0]), color="#64748B", stroke_width=2.5)
    obj_arr = Arrow(np.array([1.2, -0.15, 0]), np.array([1.2, 0.85, 0]), buff=0, color="#16A34A", stroke_width=5)
    ray1 = Line(np.array([1.2, 0.85, 0]), np.array([3.2, 0.85, 0]), color="#EA580C", stroke_width=3.5)
    ray2 = Arrow(np.array([3.2, 0.85, 0]), np.array([5.2, -0.95, 0]), buff=0, color="#EA580C", stroke_width=3.5)
    ray_c = Arrow(np.array([1.2, 0.85, 0]), np.array([5.2, -0.95, 0]), buff=0, color="#DC2626", stroke_width=3.0)
    img_arr = Arrow(np.array([5.2, -0.15, 0]), np.array([5.2, -0.95, 0]), buff=0, color="#7C3AED", stroke_width=5)
    lens_lbl = Text("Convex Lens → Focus", font_size=20, color="#0284C7", weight="BOLD").move_to(np.array([3.2, 1.75, 0]))
    f_lbl = Text("F", font_size=18, color="#0F172A", weight="BOLD").move_to(np.array([4.2, -0.45, 0]))

    left_g = VGroup(glass_block, normal, air_t, gl_t, snell)
    right_g = VGroup(lens, opt_ax, lens_lbl, f_lbl)

    scene.play(FadeIn(left_g), Create(inc), run_time=0.8)
    scene.play(Create(ref), FadeIn(right_g), Create(obj_arr), run_time=0.9)
    scene.play(Create(ray1), Create(ray2), Create(ray_c), Create(img_arr), run_time=1.0)
    _footer_note(scene, "Light slows down in glass and bends toward the normal; convex lenses converge parallel rays to F.")
    scene.wait(1.1)


# =====================================================================
# 6. ENERGY CONSERVATION — PENDULUM (PE + KE = E)
# =====================================================================
def _scene_phys_energy_pendulum(scene: Any, plan: UniversalPlan) -> None:
    from manim import Create, FadeIn, Rectangle, Text, Transform, VGroup, Write

    _header(scene, "Physics · Energy", plan.title or "Conservation of Energy: Pendulum", "#16A34A")

    pend = make_pendulum(angle_rad=-0.75, length=2.45, pivot=(-2.5, 1.55))
    eq_lbl = Text("PE + KE = Total Energy (Constant)", font_size=22, color="#15803D", weight="BOLD").move_to(np.array([2.6, 1.65, 0]))

    def _bars(pe_frac: float, ke_frac: float, label_txt: str) -> Any:
        bar_base_y = -1.55
        max_h = 2.4
        pe_h = max(0.08, max_h * pe_frac)
        ke_h = max(0.08, max_h * ke_frac)
        pe_r = Rectangle(width=1.05, height=pe_h, color="#0284C7", stroke_width=2.5).set_fill("#38BDF8", opacity=0.9).move_to(np.array([1.7, bar_base_y + pe_h / 2, 0]))
        ke_r = Rectangle(width=1.05, height=ke_h, color="#EA580C", stroke_width=2.5).set_fill("#FB923C", opacity=0.9).move_to(np.array([3.5, bar_base_y + ke_h / 2, 0]))
        pe_t = Text(f"PE {int(pe_frac * 100)}%", font_size=18, color="#0369A1", weight="BOLD").move_to(np.array([1.7, bar_base_y - 0.35, 0]))
        ke_t = Text(f"KE {int(ke_frac * 100)}%", font_size=18, color="#C2410C", weight="BOLD").move_to(np.array([3.5, bar_base_y - 0.35, 0]))
        st = Text(label_txt, font_size=18, color="#0F172A").move_to(np.array([2.6, bar_base_y - 0.85, 0]))
        return VGroup(pe_r, ke_r, pe_t, ke_t, st)

    bars = _bars(1.0, 0.0, "Left Peak: Max PE, Zero KE")
    scene.play(FadeIn(pend), Write(eq_lbl), FadeIn(bars), run_time=0.9)

    for ang, pef, kef, txt in (
        (0.0, 0.0, 1.0, "Bottom: Zero PE, Max KE"),
        (0.75, 1.0, 0.0, "Right Peak: Max PE, Zero KE"),
        (0.0, 0.0, 1.0, "Bottom: Max Speed Again!"),
    ):
        scene.play(
            Transform(pend, make_pendulum(angle_rad=ang, length=2.45, pivot=(-2.5, 1.55))),
            Transform(bars, _bars(pef, kef, txt)),
            run_time=0.85,
        )
    _footer_note(scene, "Simplified frictionless pendulum — total mechanical energy (PE + KE) stays conserved.")
    scene.wait(1.0)


PHYSICS_SCENE_DISPATCH: dict[str, Any] = {
    "phys_phase_change": _scene_phys_phase_change,
    "phys_newtons_second_law": _scene_phys_newtons_second_law,
    "phys_projectile_motion": _scene_phys_projectile_motion,
    "phys_waves_sound": _scene_phys_waves_sound,
    "phys_optics_refraction": _scene_phys_optics_refraction,
    "phys_energy_pendulum": _scene_phys_energy_pendulum,
}
