"""Bright 2D Chemistry animation scenes (zero AI, zero LaTeX required).

Topics:
  1. chem_states_of_matter    — Solid / Liquid / Gas particle comparison & phase transitions
  2. chem_ph_neutralization   — 0–14 pH scale, indicator dropper, HCl + NaOH → NaCl + H₂O
  3. chem_equation_balancing  — CH₄ + 2O₂ → CO₂ + 2H₂O molecule & atom-count balance table
  4. chem_periodic_trends     — Mini Period 2 & 3 table (atomic radius & electronegativity)
  5. chem_reaction_types      — Synthesis/Decomposition/Displacement + Exo vs Endo curves
"""

from __future__ import annotations

from typing import Any

import numpy as np

from engine.chemistry.builders import (
    make_dropper,
    make_energy_diagram,
    make_lab_beaker,
    make_molecule,
    make_ph_scale_bar,
)
from engine.chemistry.registries import (
    ELEMENT_ELECTRONEGATIVITY,
    ELEMENT_RADIUS_PM,
    ELEMENT_REGISTRY,
    PERIODIC_TREND_ROWS,
    PH_SUBSTANCE_REGISTRY,
)
from engine.objects.physics_builders import make_particle_cluster
from engine.subjects.models import UniversalPlan


def _header(scene: Any, badge: str, title: str, color: str = "#7C3AED") -> None:
    from engine.generator.visual_math_scenes import _light_header

    _light_header(scene, badge, title, color)


def _footer_note(scene: Any, text: str) -> None:
    from manim import FadeIn, Text

    t = Text(text[:112], font_size=15, color="#475569").move_to(np.array([0.0, -3.45, 0.0]))
    if t.width > 12.2:
        t.scale_to_fit_width(12.2)
    scene.play(FadeIn(t), run_time=0.35)


def _card(w: float, h: float, stroke: str = "#CBD5E1", fill: str = "#FFFFFF") -> Any:
    from engine.actions.choreography import make_soft_card

    return make_soft_card(w, h, accent=stroke, fill=fill, corner_radius=0.18, stroke_width=2.5, with_shadow=True)


# =====================================================================
# 1. STATES OF MATTER (Solid / Liquid / Gas)
# =====================================================================
def _scene_chem_states_of_matter(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, Create, FadeIn, Text, Write

    _header(scene, "Chemistry · Matter", plan.title or "States of Matter: Solid, Liquid & Gas", "#0284C7")
    from engine.object_registry.svg_loader import load_contextual_icon

    specs = (
        ("solid", -4.1, "SOLID", "#0C4A6E", "#F0F9FF", "Fixed shape & volume", "box"),
        ("liquid", 0.0, "LIQUID", "#0369A1", "#ECFEFF", "Flows · fixed volume", "water_drop"),
        ("gas", 4.1, "GAS", "#C2410C", "#FFF7ED", "Expands to fill space", "cloud"),
    )
    dot_groups: list[tuple[str, list[tuple[Any, np.ndarray]]]] = []

    for state, cx, label, stroke, fill, note, icon_id in specs:
        c = _card(3.3, 3.05, stroke=stroke, fill=fill).move_to(np.array([cx, -0.15, 0]))
        t = Text(label, font_size=24, color=stroke, weight="BOLD").move_to(np.array([cx + 0.16, 1.0, 0]))
        icon = load_contextual_icon(icon_id, height=0.40)
        p_grp, dots = make_particle_cluster(state, box_w=2.45, box_h=1.7)
        p_grp.move_to(np.array([cx, -0.12, 0]))
        nt = Text(note, font_size=16, color="#334155").move_to(np.array([cx, -1.35, 0]))
        if icon is not None:
            icon.next_to(t, np.array([-1, 0, 0]), buff=0.12)
            scene.play(FadeIn(c), FadeIn(icon, scale=0.7), Write(t), Create(p_grp), Write(nt), run_time=0.65)
        else:
            scene.play(FadeIn(c), Write(t), Create(p_grp), Write(nt), run_time=0.65)
        dot_groups.append((state, dots))

    a1 = Arrow(np.array([-2.38, -0.15, 0]), np.array([-1.72, -0.15, 0]), buff=0, color="#EA580C", stroke_width=5)
    a2 = Arrow(np.array([1.72, -0.15, 0]), np.array([2.38, -0.15, 0]), buff=0, color="#EA580C", stroke_width=5)
    l1 = Text("Melting", font_size=14, color="#EA580C", weight="BOLD").next_to(a1, np.array([0, 1, 0]), buff=0.1)
    l2 = Text("Boiling", font_size=14, color="#EA580C", weight="BOLD").next_to(a2, np.array([0, 1, 0]), buff=0.1)
    scene.play(Create(a1), Write(l1), Create(a2), Write(l2), run_time=0.6)

    # Animate characteristic motion amplitude for each state simultaneously
    anims = []
    for state, dots in dot_groups:
        amp = 0.04 if state == "solid" else (0.14 if state == "liquid" else 0.24)
        for i, (m, base) in enumerate(dots):
            dx = amp if i % 2 == 0 else -amp
            dy = amp * 0.7 if i % 3 == 0 else -amp * 0.7
            anims.append(m.animate.move_to(base + np.array([dx, dy, 0])))
    scene.play(*anims, run_time=0.6)
    _footer_note(scene, "Adding thermal energy increases particle kinetic energy: Solid < Liquid < Gas.")
    scene.wait(1.0)


# =====================================================================
# 2. ACIDS, BASES & pH SCALE + NEUTRALIZATION
# =====================================================================
def _scene_chem_ph_neutralization(scene: Any, plan: UniversalPlan) -> None:
    from manim import Create, Dot, FadeIn, FadeOut, Text, Transform, VGroup, Write

    _header(scene, "Chemistry · Acids & Bases", plan.title or "Acids, Bases & the pH Scale", "#DC2626")
    ph_bar = make_ph_scale_bar(width=10.6, height=0.68).move_to(np.array([0.0, 1.35, 0]))
    scene.play(FadeIn(ph_bar), run_time=0.9)

    # Highlight 4 representative substances above the bar
    cell_w = 10.6 / 15.0
    sub_tags = VGroup()
    for s in PH_SUBSTANCE_REGISTRY:
        if s.ph in (2, 7, 10, 14):
            cx = -5.3 + cell_w * (s.ph + 0.5)
            d = Dot(np.array([cx, 1.85, 0]), radius=0.07, color=s.color)
            lbl = Text(s.name.split()[0], font_size=14, color=s.color, weight="BOLD").move_to(np.array([cx, 2.1, 0]))
            sub_tags.add(d, lbl)
    scene.play(FadeIn(sub_tags, lag_ratio=0.12), run_time=0.7)

    # Beaker neutralization demo: Acid (red) + Base dropper -> Neutral (green)
    beaker = make_lab_beaker(liquid_color="#EF4444", fill_ratio=0.58, scale=0.95).move_to(np.array([-2.8, -1.1, 0]))
    dropper, drop = make_dropper(drop_color="#2563EB", scale=0.85)
    dropper.move_to(np.array([-2.8, 0.25, 0]))
    drop.move_to(np.array([-2.8, -0.25, 0]))
    eq = Text("HCl  +  NaOH  →  NaCl  +  H₂O", font_size=26, color="#0F172A", weight="BOLD").move_to(np.array([2.2, -0.75, 0]))
    note = Text("Acid (pH 2) + Base (pH 14) → Neutral (pH 7)", font_size=18, color="#16A34A", weight="BOLD").move_to(np.array([2.2, -1.45, 0]))

    scene.play(FadeIn(beaker), FadeIn(dropper), Write(eq), run_time=0.85)
    scene.play(drop.animate.shift(np.array([0, -0.72, 0])), run_time=0.55)
    neutral_beaker = make_lab_beaker(liquid_color="#16A34A", fill_ratio=0.68, scale=0.95).move_to(np.array([-2.8, -1.1, 0]))
    scene.play(FadeOut(drop), Transform(beaker, neutral_beaker), Write(note), run_time=0.9)
    _footer_note(scene, "Universal indicator turns red in acid, green at neutral pH 7, and blue/violet in base.")
    scene.wait(1.0)


# =====================================================================
# 3. CHEMICAL EQUATION BALANCING (CH₄ + 2O₂ → CO₂ + 2H₂O)
# =====================================================================
def _scene_chem_equation_balancing(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, Create, FadeIn, Line, Text, VGroup, Write

    _header(scene, "Chemistry · Stoichiometry", plan.title or "Balancing Equations: Methane Combustion", "#059669")
    eq = Text("CH₄  +  2 O₂   →   CO₂  +  2 H₂O", font_size=29, color="#0F172A", weight="BOLD").move_to(np.array([0.0, 1.85, 0]))
    scene.play(Write(eq), run_time=0.8)

    ch4 = make_molecule("CH4", scale=0.65).move_to(np.array([-4.4, 0.35, 0]))
    o2_a = make_molecule("O2", scale=0.62).move_to(np.array([-2.4, 0.8, 0]))
    o2_b = make_molecule("O2", scale=0.62).move_to(np.array([-2.4, -0.25, 0]))
    plus_l = Text("+", font_size=28, color="#475569", weight="BOLD").move_to(np.array([-3.4, 0.35, 0]))
    rxn_arr = Arrow(np.array([-1.3, 0.35, 0]), np.array([0.3, 0.35, 0]), buff=0.05, color="#059669", stroke_width=6)
    co2 = make_molecule("CO2", scale=0.65).move_to(np.array([1.85, 0.35, 0]))
    plus_r = Text("+", font_size=28, color="#475569", weight="BOLD").move_to(np.array([3.3, 0.35, 0]))
    h2o_a = make_molecule("H2O", scale=0.6).move_to(np.array([4.5, 0.85, 0]))
    h2o_b = make_molecule("H2O", scale=0.6).move_to(np.array([4.5, -0.25, 0]))

    scene.play(FadeIn(ch4), Write(plus_l), FadeIn(o2_a), FadeIn(o2_b), run_time=0.9)
    scene.play(Create(rxn_arr), FadeIn(co2), Write(plus_r), FadeIn(h2o_a), FadeIn(h2o_b), run_time=0.95)

    # Atom-conservation verification bar
    divider = Line(np.array([-4.8, -1.05, 0]), np.array([4.8, -1.05, 0]), color="#CBD5E1", stroke_width=2)
    counts = VGroup(
        Text("C:  1  =  1  ✓", font_size=23, color="#059669", weight="BOLD"),
        Text("H:  4  =  4  ✓", font_size=23, color="#059669", weight="BOLD"),
        Text("O:  4  =  4  ✓", font_size=23, color="#059669", weight="BOLD"),
    ).arrange(np.array([1, 0, 0]), buff=1.1).move_to(np.array([0.0, -1.65, 0]))
    scene.play(Create(divider), FadeIn(counts, lag_ratio=0.18), run_time=0.8)
    _footer_note(scene, "Law of Conservation of Mass: equal atom counts on reactant (left) and product (right) sides.")
    scene.wait(1.2)


# =====================================================================
# 4. PERIODIC TABLE TRENDS (Periods 2 & 3)
# =====================================================================
def _scene_chem_periodic_trends(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, Circle, Create, FadeIn, RoundedRectangle, Text, VGroup, Write

    _header(scene, "Chemistry · Periodic Table", plan.title or "Periodic Trends: Radius & Electronegativity", "#4F46E5")

    cell_w, cell_h = 1.28, 1.18
    grid_grp = VGroup()
    radius_dots = VGroup()
    for r_idx, row in enumerate(PERIODIC_TREND_ROWS):
        for c_idx, sym in enumerate(row):
            el = ELEMENT_REGISTRY[sym]
            cx = -4.48 + c_idx * cell_w
            cy = 0.65 - r_idx * (cell_h + 0.14)
            tile = RoundedRectangle(corner_radius=0.1, width=cell_w - 0.1, height=cell_h, color="#64748B", stroke_width=2).set_fill("#FFFFFF", opacity=0.96).move_to(np.array([cx, cy, 0]))
            z_t = Text(str(el.atomic_number), font_size=13, color="#64748B").move_to(np.array([cx - 0.36, cy + 0.36, 0]))
            s_t = Text(sym, font_size=24, color="#0F172A", weight="BOLD").move_to(np.array([cx, cy + 0.08, 0]))
            en = ELEMENT_ELECTRONEGATIVITY.get(sym, 0.0)
            en_t = Text(f"EN {en:.1f}" if en > 0 else "Noble", font_size=12, color="#4F46E5" if en > 0 else "#64748B").move_to(np.array([cx, cy - 0.34, 0]))
            grid_grp.add(VGroup(tile, z_t, s_t, en_t))

            rad_pm = ELEMENT_RADIUS_PM.get(sym, 90)
            rad_vis = 0.08 + (rad_pm / 190.0) * 0.28
            if r_idx == 0:
                dot = Circle(radius=rad_vis, color="#0284C7", stroke_width=2).set_fill("#BAE6FD", opacity=0.9).move_to(np.array([cx, -1.75, 0]))
                radius_dots.add(dot)

    top_arr = Arrow(np.array([-4.9, 1.55, 0]), np.array([4.9, 1.55, 0]), buff=0, color="#4F46E5", stroke_width=5)
    top_lbl = Text("Electronegativity Increases (Li → F)   ·   Atomic Radius Decreases →", font_size=18, color="#4F46E5", weight="BOLD").move_to(np.array([0.0, 1.9, 0]))
    rad_lbl = Text("Relative Atomic Radius (Period 2: Li largest → Ne smallest)", font_size=16, color="#0284C7", weight="BOLD").move_to(np.array([0.0, -2.35, 0]))

    scene.play(FadeIn(grid_grp, lag_ratio=0.04), run_time=1.0)
    scene.play(Create(top_arr), Write(top_lbl), FadeIn(radius_dots, lag_ratio=0.08), Write(rad_lbl), run_time=0.95)
    _footer_note(scene, "More protons pull valence electrons closer across a period (noble gases excluded from EN trend).")
    scene.wait(1.1)


# =====================================================================
# 5. TYPES OF CHEMICAL REACTIONS & ENERGY CURVES
# =====================================================================
def _scene_chem_reaction_types(scene: Any, plan: UniversalPlan) -> None:
    from manim import FadeIn, Text, VGroup, Write

    _header(scene, "Chemistry · Reactions", plan.title or "Types of Reactions & Energy Curves", "#EA580C")

    types_bar = VGroup(
        Text("Synthesis: A + B → AB", font_size=17, color="#0284C7", weight="BOLD"),
        Text("Decomposition: AB → A + B", font_size=17, color="#7C3AED", weight="BOLD"),
        Text("Displacement: A + BC → AC + B", font_size=17, color="#059669", weight="BOLD"),
    ).arrange(np.array([1, 0, 0]), buff=0.65).move_to(np.array([0.0, 1.9, 0]))

    exo = make_energy_diagram("exothermic", width=4.6, height=2.45).move_to(np.array([-3.0, -0.45, 0]))
    endo = make_energy_diagram("endothermic", width=4.6, height=2.45).move_to(np.array([3.0, -0.45, 0]))

    scene.play(FadeIn(types_bar, lag_ratio=0.15), run_time=0.8)
    scene.play(FadeIn(exo), FadeIn(endo), run_time=1.1)
    _footer_note(scene, "Exothermic reactions release heat (ΔH < 0, e.g. combustion); endothermic absorb heat (ΔH > 0, e.g. melting).")
    scene.wait(1.1)


CHEMISTRY_SCENE_DISPATCH: dict[str, Any] = {
    "chem_states_of_matter": _scene_chem_states_of_matter,
    "chem_ph_neutralization": _scene_chem_ph_neutralization,
    "chem_equation_balancing": _scene_chem_equation_balancing,
    "chem_periodic_trends": _scene_chem_periodic_trends,
    "chem_reaction_types": _scene_chem_reaction_types,
}
