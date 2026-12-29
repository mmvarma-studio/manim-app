"""Bright 2D light-theme Manim scenes for Physics, Chemistry, Biology, CS & Geography (Zero AI).

Shares the exact #F8FAFC educational design system with visual_math_scenes.py so every
subject looks cohesive, bold, colorful, and crystal clear at 1280×720.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from engine.actions.choreography import (
    animate_idle_float,
    animate_sparkle_burst,
    make_soft_card,
    make_tinted_icon_card,
)
from engine.chemistry.builders import make_atom_sphere, make_bohr_atom, make_molecule
from engine.chemistry.registries import ELEMENT_REGISTRY
from engine.generator.visual_math_scenes import (
    C_AMBER,
    C_BLUE,
    C_GREEN,
    C_PINK,
    C_RED,
    C_SKY,
    C_TEAL,
    C_VIOLET,
    INK,
    LIGHT_BG,
    MUTED,
    _add_light_grid,
    _light_header,
    _pill,
    play_visual_math_scene,
)
from engine.object_registry.builders import make_cloud, make_cpu, make_keyboard, make_monitor, make_sun
from engine.object_registry.registry import default_registry
from engine.object_registry.svg_loader import load_contextual_icon
from engine.subjects.models import SUBJECT_THEMES, SubjectId, UniversalPlan


def _disclaimer(scene: Any, text: str) -> Any:
    from manim import FadeIn, RoundedRectangle, Text, VGroup

    lbl = Text(text, font_size=13, color=MUTED)
    bg = RoundedRectangle(width=lbl.width + 0.28, height=lbl.height + 0.12, corner_radius=0.1, color="#CBD5E1", stroke_width=1.5).set_fill("#F1F5F9", opacity=0.95)
    grp = VGroup(bg, lbl).to_corner(np.array([1, -1, 0]), buff=0.2)
    scene.play(FadeIn(grp), run_time=0.25)
    return grp


def _card(w: float, h: float, border: str, fill: str = "#FFFFFF") -> Any:
    return make_soft_card(w, h, accent=border, fill=fill, corner_radius=0.2, stroke_width=3, with_shadow=True)


# ---------------------------------------------------------------------------
# PHYSICS 0: Gravity — Falling Apple, Earth & Force Arrows
# ---------------------------------------------------------------------------
def _scene_phys_gravity(scene: Any, plan: UniversalPlan) -> None:
    from manim import (
        Arrow,
        Circle,
        DashedLine,
        FadeIn,
        GrowArrow,
        GrowFromCenter,
        Line,
        RoundedRectangle,
        Text,
        VGroup,
        rate_functions,
    )
    from engine.object_registry.builders import make_apple

    theme = SUBJECT_THEMES["physics"]
    _light_header(scene, f"{theme.label} · Gravitation", "Gravity: Falling Apple & Earth", theme.accent)

    # Stylized Earth disk at bottom-left with continent patches and subtle glow
    earth_center = np.array([-2.35, -3.55, 0])
    earth_r = 2.35
    earth_glow = Circle(radius=earth_r + 0.16, color="#7DD3FC", stroke_width=0).set_fill("#BAE6FD", opacity=0.45).move_to(earth_center)
    earth_ocean = Circle(radius=earth_r, color="#0284C7", stroke_width=3.5).set_fill("#0EA5E9", opacity=1.0).move_to(earth_center)
    land1 = RoundedRectangle(width=1.45, height=0.72, corner_radius=0.32, color="#15803D", stroke_width=0).set_fill("#22C55E", opacity=0.95).move_to(np.array([-2.95, -1.82, 0]))
    land2 = RoundedRectangle(width=1.05, height=0.58, corner_radius=0.25, color="#15803D", stroke_width=0).set_fill("#4ADE80", opacity=0.95).move_to(np.array([-1.3, -2.08, 0]))
    earth_lbl = Text("Earth", font_size=24, color="#FFFFFF", weight="BOLD").move_to(np.array([-2.35, -2.48, 0]))
    earth = VGroup(earth_glow, earth_ocean, land1, land2, earth_lbl)

    # Real illustrated SVG tree, falling apple & comparison ball above Earth
    tree = default_registry.build("tree", scale=1.18, with_overlays=False).move_to(np.array([-4.55, -0.58, 0]))
    apple = default_registry.build("apple", scale=0.88, with_overlays=False).move_to(np.array([-2.6, 1.32, 0]))
    ball = default_registry.build("ball", scale=0.82, with_overlays=False).move_to(np.array([-0.95, 1.32, 0]))
    ball_lbl = Text("Ball", font_size=16, color=C_BLUE, weight="BOLD").next_to(ball, np.array([0, 1, 0]), buff=0.14)
    apple_lbl = Text("Apple", font_size=16, color=C_RED, weight="BOLD").next_to(apple, np.array([0, 1, 0]), buff=0.14)

    scene.play(FadeIn(earth), FadeIn(tree), run_time=0.7)
    scene.play(GrowFromCenter(apple), FadeIn(apple_lbl), GrowFromCenter(ball), FadeIn(ball_lbl), run_time=0.65)
    animate_sparkle_burst(scene, (-1.78, 1.32), color=C_AMBER, radius=0.85, run_time=0.38)

    # Vertical dashed trajectory guides
    dash_apple = DashedLine(np.array([-2.6, 0.92, 0]), np.array([-2.6, -1.05, 0]), color="#94A3B8", stroke_width=2.2)
    dash_ball = DashedLine(np.array([-0.95, 0.92, 0]), np.array([-0.95, -1.2, 0]), color="#94A3B8", stroke_width=2.2)

    # Gravity force arrows pulling downward toward Earth's center (placed with clear label room)
    f_apple = Arrow(np.array([-3.32, 1.15, 0]), np.array([-3.32, 0.05, 0]), color=C_RED, stroke_width=7, buff=0, max_tip_length_to_length_ratio=0.25)
    f_apple_lbl = Text("Fg = mg", font_size=16, color=C_RED, weight="BOLD").next_to(f_apple, np.array([0, 1, 0]), buff=0.12)
    f_ball = Arrow(np.array([-0.32, 1.15, 0]), np.array([-0.32, 0.05, 0]), color=C_RED, stroke_width=7, buff=0, max_tip_length_to_length_ratio=0.25)
    g_lbl = Text("9.8 m/s²", font_size=17, color=C_AMBER, weight="BOLD").next_to(f_ball, np.array([1, 0, 0]), buff=0.12)

    scene.play(FadeIn(dash_apple), FadeIn(dash_ball), GrowArrow(f_apple), FadeIn(f_apple_lbl), GrowArrow(f_ball), FadeIn(g_lbl), run_time=0.8)

    # Accelerate both objects downward simultaneously (free-fall curve: rush_into)
    apple_fall = VGroup(apple, apple_lbl, f_apple, f_apple_lbl)
    ball_fall = VGroup(ball, ball_lbl, f_ball, g_lbl)
    scene.play(
        apple_fall.animate.shift(np.array([0, -1.75, 0])),
        ball_fall.animate.shift(np.array([0, -1.9, 0])),
        rate_func=rate_functions.rush_into,
        run_time=1.35,
    )

    # Right explanation panel shifted cleanly clear of arrows & labels
    eq_panel = _pill("F = m × g", C_BLUE, bg="#DBEAFE", font_size=28, pad_x=0.6, pad_y=0.26).move_to(np.array([3.95, 1.0, 0]))
    c1 = _pill("g ≈ 9.8 m/s² downward", C_RED, bg="#FEE2E2", font_size=20, pad_x=0.4, pad_y=0.18).move_to(np.array([3.95, 0.05, 0]))
    c2 = _pill("Mass attracts mass", C_TEAL, bg="#CCFBF1", font_size=20, pad_x=0.4, pad_y=0.18).move_to(np.array([3.95, -0.82, 0]))
    c3 = _pill("All objects fall equally*", C_AMBER, bg="#FEF3C7", font_size=19, pad_x=0.38, pad_y=0.18).move_to(np.array([3.95, -1.68, 0]))

    scene.play(GrowFromCenter(eq_panel), FadeIn(c1), FadeIn(c2), FadeIn(c3), run_time=0.85)
    _disclaimer(scene, "*Ignoring air resistance (not to planetary scale).")
    scene.wait(1.0)


# ---------------------------------------------------------------------------
# PHYSICS 1: Newton's Third Law — Rocket Propulsion
# ---------------------------------------------------------------------------
def _scene_phys_newtons_third_law(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, FadeIn, GrowArrow, GrowFromCenter, Line, Polygon, Rectangle, RoundedRectangle, Text, VGroup

    theme = SUBJECT_THEMES["physics"]
    _light_header(scene, f"{theme.label} · Newton's 3rd Law", "Action & Reaction: Rocket Launch", theme.accent)

    # Launch ground strip
    ground = Rectangle(width=12.8, height=0.55, color="#64748B", stroke_width=0).set_fill("#94A3B8", opacity=1.0).move_to(np.array([0, -2.85, 0]))
    pad = Rectangle(width=3.2, height=0.2, color="#334155", stroke_width=0).set_fill("#334155", opacity=1.0).move_to(np.array([-1.6, -2.52, 0]))
    scene.play(FadeIn(ground), FadeIn(pad), run_time=0.45)

    # Rich SVG rocket with hybrid flickering exhaust flame
    rx = -2.15
    rocket = default_registry.build("rocket", scale=1.18, with_overlays=True).move_to(np.array([rx, -1.18, 0]))
    flame = getattr(rocket, "flame", None)
    if flame is not None:
        flame.set_opacity(0.0)
    scene.play(FadeIn(rocket, shift=np.array([0, 0.4, 0])), run_time=0.65)

    # Equal and opposite force vectors
    act_arrow = Arrow(np.array([rx - 1.4, -1.15, 0]), np.array([rx - 1.4, -2.65, 0]), color=C_RED, stroke_width=7, buff=0, max_tip_length_to_length_ratio=0.25)
    act_lbl = Text("Action\n(Exhaust ↓)", font_size=18, color=C_RED, weight="BOLD").next_to(act_arrow, np.array([-1, 0, 0]), buff=0.16)
    react_arrow = Arrow(np.array([rx + 1.4, -1.75, 0]), np.array([rx + 1.4, -0.25, 0]), color=C_BLUE, stroke_width=7, buff=0, max_tip_length_to_length_ratio=0.25)
    react_lbl = Text("Reaction\n(Thrust ↑)", font_size=18, color=C_BLUE, weight="BOLD").next_to(react_arrow, np.array([1, 0, 0]), buff=0.16)

    if flame is not None:
        scene.play(flame.animate.set_opacity(1.0), GrowArrow(act_arrow), FadeIn(act_lbl), run_time=0.65)
    else:
        scene.play(GrowArrow(act_arrow), FadeIn(act_lbl), run_time=0.65)
    scene.play(GrowArrow(react_arrow), FadeIn(react_lbl), run_time=0.65)

    # Rocket lifts upward smoothly with flame attached!
    scene.play(rocket.animate.shift(np.array([0, 1.35, 0])), run_time=1.05)
    animate_sparkle_burst(scene, (rx, -1.2), color=C_AMBER, radius=0.9, run_time=0.4)

    # Right explanation panel
    panel_eq = _pill("F_action = −F_reaction", C_BLUE, bg="#DBEAFE", font_size=26, pad_x=0.55, pad_y=0.26).move_to(np.array([3.65, 0.85, 0]))
    c1 = _pill("1. Gas pushed DOWN", C_RED, bg="#FEE2E2", font_size=21, pad_x=0.45, pad_y=0.2).move_to(np.array([3.65, -0.15, 0]))
    c2 = _pill("2. Rocket pushed UP", C_BLUE, bg="#DBEAFE", font_size=21, pad_x=0.45, pad_y=0.2).move_to(np.array([3.65, -1.0, 0]))
    c3 = Text("Equal magnitude,\nopposite direction!", font_size=21, color=INK, weight="BOLD").move_to(np.array([3.65, -1.9, 0]))
    scene.play(GrowFromCenter(panel_eq), FadeIn(c1), FadeIn(c2), FadeIn(c3), run_time=0.8)
    scene.wait(1.0)


# ---------------------------------------------------------------------------
# PHYSICS 2: Electric Circuit (Open vs Closed + Conventional Current)
# ---------------------------------------------------------------------------
def _scene_phys_electric_circuit(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, Circle, Create, FadeIn, FadeOut, GrowFromCenter, Line, Rectangle, RoundedRectangle, Text, VGroup

    theme = SUBJECT_THEMES["physics"]
    _light_header(scene, f"{theme.label} · Electricity", "Open vs Closed Electric Circuit", theme.accent)

    # Outer rectangular wire loop shifted cleanly left so right pills never touch bulb
    lx, rx, by, ty = -4.95, 0.85, -1.65, 1.25
    wire_l = Line(np.array([lx, by, 0]), np.array([lx, ty, 0]), color="#334155", stroke_width=5)
    wire_t_l = Line(np.array([lx, ty, 0]), np.array([-2.65, ty, 0]), color="#334155", stroke_width=5)
    wire_t_r = Line(np.array([-1.45, ty, 0]), np.array([rx, ty, 0]), color="#334155", stroke_width=5)
    wire_r = Line(np.array([rx, ty, 0]), np.array([rx, by, 0]), color="#334155", stroke_width=5)
    wire_b = Line(np.array([rx, by, 0]), np.array([lx, by, 0]), color="#334155", stroke_width=5)

    # Real SVG battery icon on left wire (Fluent battery is already vertical!)
    bat_svg = default_registry.build("battery", scale=1.42, with_overlays=False).move_to(np.array([lx, -0.2, 0]))
    bat_lbl = Text("9 V\nBattery", font_size=18, color=INK, weight="BOLD").next_to(bat_svg, np.array([-1, 0, 0]), buff=0.22)

    # Switch on top wire (initially OPEN!)
    sw_open = Line(np.array([-2.65, ty, 0]), np.array([-1.58, ty + 0.65, 0]), color=C_RED, stroke_width=6)
    sw_closed = Line(np.array([-2.65, ty, 0]), np.array([-1.45, ty, 0]), color=C_GREEN, stroke_width=6)
    sw_lbl_open = Text("Switch: OPEN", font_size=18, color=C_RED, weight="BOLD").move_to(np.array([-2.05, ty + 0.95, 0]))
    sw_lbl_closed = Text("Switch: CLOSED", font_size=18, color=C_GREEN, weight="BOLD").move_to(np.array([-2.05, ty + 0.55, 0]))

    # Real SVG light bulb on right wire (with glowing halo when CLOSED)
    bulb_off = default_registry.build("bulb", scale=1.22, with_overlays=False).move_to(np.array([rx, -0.2, 0]))
    halo = Circle(radius=0.88, color="#FACC15", stroke_width=0).set_fill("#FEF08A", opacity=0.48).move_to(np.array([rx, -0.1, 0]))
    halo.set_z_index(-1)
    bulb_lbl = Text("Bulb", font_size=18, color=INK, weight="BOLD").next_to(bulb_off, np.array([-1, 0, 0]), buff=0.22)

    # Resistor on bottom wire
    res_box = RoundedRectangle(width=1.4, height=0.46, corner_radius=0.06, color=INK, stroke_width=2.5).set_fill("#FDE68A", opacity=1.0).move_to(np.array([-2.05, by, 0]))
    res_lbl = Text("Resistor (3 Ω)", font_size=17, color=INK, weight="BOLD").next_to(res_box, np.array([0, -1, 0]), buff=0.14)

    scene.play(
        Create(VGroup(wire_l, wire_t_l, wire_t_r, wire_r, wire_b)),
        FadeIn(VGroup(bat_svg, bat_lbl)),
        FadeIn(VGroup(bulb_off, bulb_lbl)),
        FadeIn(VGroup(res_box, res_lbl)),
        Create(sw_open),
        FadeIn(sw_lbl_open),
        run_time=1.0,
    )
    status_off = _pill("OPEN → No Current (I = 0 A)", C_RED, bg="#FEE2E2", font_size=19, pad_x=0.32, pad_y=0.18).move_to(np.array([4.35, 0.45, 0]))
    scene.play(FadeIn(status_off), run_time=0.45)
    scene.wait(0.4)

    # Close switch -> Bulb glows -> Conventional current arrows appear (+ to -)
    a_top = Arrow(np.array([-4.15, ty + 0.28, 0]), np.array([-3.05, ty + 0.28, 0]), color=C_AMBER, stroke_width=5, buff=0)
    a_top2 = Arrow(np.array([-0.85, ty + 0.28, 0]), np.array([0.25, ty + 0.28, 0]), color=C_AMBER, stroke_width=5, buff=0)
    a_right = Arrow(np.array([rx + 0.72, 0.85, 0]), np.array([rx + 0.72, -1.05, 0]), color=C_AMBER, stroke_width=5, buff=0)
    a_bot = Arrow(np.array([-0.25, by + 0.28, 0]), np.array([-1.25, by + 0.28, 0]), color=C_AMBER, stroke_width=5, buff=0)
    arrows = VGroup(a_top, a_top2, a_right, a_bot)

    ohm_pill = _pill("V = I × R  ⇒  I = 9 / 3 = 3 A", C_BLUE, bg="#DBEAFE", font_size=19, pad_x=0.32, pad_y=0.18).move_to(np.array([4.35, -0.55, 0]))
    status_on = _pill("CLOSED → Bulb ON!", C_GREEN, bg="#DCFCE7", font_size=19, pad_x=0.32, pad_y=0.18).move_to(np.array([4.35, 0.45, 0]))

    scene.play(
        FadeOut(sw_open), FadeOut(sw_lbl_open), FadeOut(status_off),
        Create(sw_closed), FadeIn(sw_lbl_closed),
        FadeIn(halo), bulb_off.animate.scale(1.10),
        FadeIn(arrows, lag_ratio=0.15),
        FadeIn(status_on), GrowFromCenter(ohm_pill),
        run_time=1.0,
    )
    animate_sparkle_burst(scene, (rx, -0.1), color="#FACC15", radius=1.0, run_time=0.4)
    _disclaimer(scene, "Arrows show conventional current (+ to −)")
    scene.wait(1.0)


# ---------------------------------------------------------------------------
# CHEMISTRY 1: Structure of an Atom (Bohr Shell Model)
# ---------------------------------------------------------------------------
def _scene_chem_atomic_structure(scene: Any, plan: UniversalPlan) -> None:
    from manim import Create, FadeIn, GrowFromCenter, Text, VGroup

    sym = str(plan.metadata.get("element_symbol", "C"))
    el = ELEMENT_REGISTRY.get(sym, ELEMENT_REGISTRY["C"])
    theme = SUBJECT_THEMES["chemistry"]
    _light_header(scene, f"{theme.label} · Atomic Structure", f"{el.name} Atom ({el.symbol})", theme.accent)

    atom_grp, electrons, nucleus = make_bohr_atom(el.symbol, scale=1.08)
    atom_grp.move_to(np.array([-2.35, -0.45, 0]))
    scene.play(GrowFromCenter(nucleus), run_time=0.6)
    scene.play(Create(atom_grp[0]), FadeIn(VGroup(*electrons), lag_ratio=0.12), run_time=0.95)

    # Rotate outer electrons gently around nucleus center
    nc = nucleus.get_center()
    scene.play(VGroup(*electrons).animate.rotate(0.7, about_point=nc), run_time=0.8)

    # Right side property cards
    shells_str = ", ".join(str(s) for s in el.shells)
    cards = VGroup(
        _pill(f"Atomic # (Z) = {el.atomic_number}", C_RED, bg="#FEE2E2", font_size=22, pad_x=0.45, pad_y=0.2),
        _pill(f"Protons = {el.protons}  |  Neutrons = {el.neutrons}", C_BLUE, bg="#DBEAFE", font_size=20, pad_x=0.4, pad_y=0.18),
        _pill(f"Electrons = {el.electrons} (Shells: {shells_str})", C_TEAL, bg="#CCFBF1", font_size=20, pad_x=0.4, pad_y=0.18),
        _pill(f"Mass # (A) = {el.protons} + {el.neutrons} = {el.mass_number}", C_VIOLET, bg="#EDE9FE", font_size=21, pad_x=0.4, pad_y=0.18),
    ).arrange(np.array([0, -1, 0]), buff=0.3).move_to(np.array([3.3, -0.35, 0]))
    scene.play(FadeIn(cards, lag_ratio=0.15, shift=np.array([0.3, 0, 0])), run_time=0.95)
    _disclaimer(scene, "Simplified Bohr model (not to nuclear scale)")
    scene.wait(1.0)


# ---------------------------------------------------------------------------
# CHEMISTRY 2: Water Molecule Formation (2H₂ + O₂ → 2H₂O, atom conserved!)
# ---------------------------------------------------------------------------
def _scene_chem_water_formation(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, FadeIn, FadeOut, GrowFromCenter, Text, VGroup

    theme = SUBJECT_THEMES["chemistry"]
    _light_header(scene, f"{theme.label} · Chemical Reaction", "Formation of Water: 2H₂ + O₂ → 2H₂O", theme.accent)

    # Reactants on top stage
    h2_a = make_molecule("H2", scale=0.95, show_formula=False).move_to(np.array([-4.3, 0.75, 0]))
    h2_b = make_molecule("H2", scale=0.95, show_formula=False).move_to(np.array([-4.3, -0.35, 0]))
    plus = Text("+", font_size=40, color=INK, weight="BOLD").move_to(np.array([-2.65, 0.2, 0]))
    o2 = make_molecule("O2", scale=0.95, show_formula=False).move_to(np.array([-1.2, 0.2, 0]))

    react_lbl = _pill("Reactants: 2H₂ + O₂", C_BLUE, bg="#DBEAFE", font_size=20, pad_x=0.4, pad_y=0.16).move_to(np.array([-2.8, 1.82, 0]))
    scene.play(FadeIn(h2_a), FadeIn(h2_b), FadeIn(plus), FadeIn(o2), FadeIn(react_lbl), run_time=0.9)

    rxn_arrow = Arrow(np.array([0.1, 0.2, 0]), np.array([1.45, 0.2, 0]), color=C_TEAL, stroke_width=6, buff=0)
    scene.play(FadeIn(rxn_arrow), run_time=0.45)

    # Products (bent 104.5° H₂O molecules!) on right
    w1 = make_molecule("H2O", scale=0.95, show_formula=False).move_to(np.array([3.2, 0.72, 0]))
    w2 = make_molecule("H2O", scale=0.95, show_formula=False).move_to(np.array([3.2, -0.62, 0]))
    prod_lbl = _pill("Products: 2H₂O (104.5° bent)", C_TEAL, bg="#CCFBF1", font_size=20, pad_x=0.4, pad_y=0.16).move_to(np.array([3.2, 1.82, 0]))
    scene.play(GrowFromCenter(w1), GrowFromCenter(w2), FadeIn(prod_lbl), run_time=0.95)

    # Live verified Atom Conservation bar
    c_h = _pill("Hydrogen (H):  4 → 4  ✓", C_GREEN, bg="#DCFCE7", font_size=21, pad_x=0.45, pad_y=0.18)
    c_o = _pill("Oxygen (O):  2 → 2  ✓", C_GREEN, bg="#DCFCE7", font_size=21, pad_x=0.45, pad_y=0.18)
    counts = VGroup(c_h, c_o).arrange(np.array([1, 0, 0]), buff=0.5).move_to(np.array([0, -1.75, 0]))
    eq = _pill("2H₂ + O₂  →  2H₂O   (Atoms Conserved!)", C_TEAL, bg="#CCFBF1", font_size=26, pad_x=0.6, pad_y=0.22).move_to(np.array([0, -2.55, 0]))
    scene.play(FadeIn(counts, lag_ratio=0.2), GrowFromCenter(eq), run_time=0.8)
    _disclaimer(scene, "Simplified 2D molecular geometry")
    scene.wait(1.0)


# ---------------------------------------------------------------------------
# CHEMISTRY 3: Ionic vs Covalent Bonding
# ---------------------------------------------------------------------------
def _scene_chem_chemical_bonding(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, DashedLine, Dot, FadeIn, GrowFromCenter, Line, Text, VGroup

    theme = SUBJECT_THEMES["chemistry"]
    _light_header(scene, f"{theme.label} · Chemical Bonds", "Ionic Bonding vs Covalent Bonding", theme.accent)

    # Two bright side-by-side panels
    left_card = _card(5.9, 4.35, C_VIOLET, "#FAF5FF").move_to(np.array([-3.25, -0.5, 0]))
    right_card = _card(5.9, 4.35, C_TEAL, "#F0FDFA").move_to(np.array([3.25, -0.5, 0]))
    scene.play(FadeIn(left_card), FadeIn(right_card), run_time=0.55)

    # Left: Ionic Bond (Na transfers electron to Cl -> Na+ Cl-)
    lt = Text("IONIC BOND (Electron Transfer)", font_size=20, color=C_VIOLET, weight="BOLD").move_to(np.array([-3.25, 1.25, 0]))
    na = make_atom_sphere("Na", radius=0.58).move_to(np.array([-4.55, -0.2, 0]))
    cl = make_atom_sphere("Cl", radius=0.64).move_to(np.array([-1.95, -0.2, 0]))
    e_dot = Dot(np.array([-3.82, 0.15, 0]), radius=0.12, color=C_RED)
    e_lbl = Text("e⁻", font_size=18, color=C_RED, weight="BOLD").next_to(e_dot, np.array([0, 1, 0]), buff=0.08)
    scene.play(FadeIn(lt), FadeIn(na), FadeIn(cl), FadeIn(e_dot), FadeIn(e_lbl), run_time=0.75)

    # Electron physically transfers from Na to Cl!
    scene.play(VGroup(e_dot, e_lbl).animate.move_to(np.array([-2.68, 0.15, 0])), run_time=0.95)
    ionic_dash = DashedLine(np.array([-3.95, -0.2, 0]), np.array([-2.6, -0.2, 0]), color=C_VIOLET, stroke_width=4, dash_length=0.1)
    ions_lbl = _pill("Na⁺  +  Cl⁻  →  NaCl", C_VIOLET, bg="#EDE9FE", font_size=22, pad_x=0.45, pad_y=0.18).move_to(np.array([-3.25, -1.75, 0]))
    l_note = Text("Metal gives e⁻ to Nonmetal", font_size=17, color=MUTED, weight="BOLD").move_to(np.array([-3.25, -2.35, 0]))
    scene.play(FadeIn(ionic_dash), GrowFromCenter(ions_lbl), FadeIn(l_note), run_time=0.6)

    # Right: Covalent Bond (H + H share electron pair)
    rt = Text("COVALENT BOND (Electron Sharing)", font_size=20, color=C_TEAL, weight="BOLD").move_to(np.array([3.25, 1.25, 0]))
    h_l = make_atom_sphere("H", radius=0.52).move_to(np.array([2.05, -0.2, 0]))
    h_r = make_atom_sphere("H", radius=0.52).move_to(np.array([4.45, -0.2, 0]))
    e1 = Dot(np.array([2.65, 0.1, 0]), radius=0.11, color=C_BLUE)
    e2 = Dot(np.array([3.85, -0.5, 0]), radius=0.11, color=C_BLUE)
    scene.play(FadeIn(rt), FadeIn(h_l), FadeIn(h_r), FadeIn(e1), FadeIn(e2), run_time=0.75)

    # Move both H atoms closer and share both electrons in the center!
    scene.play(
        h_l.animate.move_to(np.array([2.62, -0.2, 0])),
        h_r.animate.move_to(np.array([3.88, -0.2, 0])),
        e1.animate.move_to(np.array([3.25, -0.04, 0])),
        e2.animate.move_to(np.array([3.25, -0.36, 0])),
        run_time=0.95,
    )
    cov_lbl = _pill("H — H  →  H₂ (Shared pair)", C_TEAL, bg="#CCFBF1", font_size=22, pad_x=0.45, pad_y=0.18).move_to(np.array([3.25, -1.75, 0]))
    r_note = Text("Nonmetals share e⁻ pairs", font_size=17, color=MUTED, weight="BOLD").move_to(np.array([3.25, -2.35, 0]))
    scene.play(GrowFromCenter(cov_lbl), FadeIn(r_note), run_time=0.6)
    _disclaimer(scene, "Simplified valence electron representation")
    scene.wait(1.0)


# ---------------------------------------------------------------------------
# BIOLOGY 1: Photosynthesis
# ---------------------------------------------------------------------------
def _scene_bio_photosynthesis(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, Ellipse, FadeIn, GrowArrow, GrowFromCenter, Line, Rectangle, Text, VGroup

    theme = SUBJECT_THEMES["biology"]
    _light_header(scene, f"{theme.label} · Plant Process", "How Photosynthesis Works", theme.accent)

    # Ground/soil + Sun (SVG) + water drop accent
    soil = Rectangle(width=12.6, height=0.95, color="#78350F", stroke_width=0).set_fill("#B45309", opacity=0.92).move_to(np.array([0, -2.15, 0]))
    sun = default_registry.build("sun", scale=0.95, with_overlays=False).move_to(np.array([-4.5, 1.05, 0]))
    drop_icon = load_contextual_icon("water_drop", height=0.45)
    # Plant: stem, roots, lush leaves
    stem = Line(np.array([0, -1.7, 0]), np.array([0, 0.85, 0]), color="#15803D", stroke_width=12)
    leaf_l = Ellipse(width=1.85, height=0.82, color="#15803D", stroke_width=3).set_fill("#22C55E", opacity=1.0).rotate(0.45).move_to(np.array([-0.92, 0.15, 0]))
    leaf_r = Ellipse(width=1.85, height=0.82, color="#15803D", stroke_width=3).set_fill("#22C55E", opacity=1.0).rotate(-0.45).move_to(np.array([0.92, 0.35, 0]))
    leaf_t = Ellipse(width=1.1, height=1.55, color="#15803D", stroke_width=3).set_fill("#16A34A", opacity=1.0).move_to(np.array([0, 1.05, 0]))
    roots = VGroup(
        Line(np.array([0, -1.7, 0]), np.array([-0.75, -2.4, 0]), color="#FDE68A", stroke_width=5),
        Line(np.array([0, -1.7, 0]), np.array([0.0, -2.48, 0]), color="#FDE68A", stroke_width=5),
        Line(np.array([0, -1.7, 0]), np.array([0.8, -2.38, 0]), color="#FDE68A", stroke_width=5),
    )
    scene.play(FadeIn(soil), FadeIn(sun, scale=0.8), FadeIn(VGroup(roots, stem, leaf_l, leaf_r, leaf_t)), run_time=0.9)
    if drop_icon is not None:
        drop_icon.move_to(np.array([-1.65, -2.15, 0]))
        scene.play(FadeIn(drop_icon, scale=0.6), run_time=0.3)

    # Animated Inputs (Sunlight, CO₂, H₂O)
    a_sun = Arrow(np.array([-3.7, 0.85, 0]), np.array([-1.55, 0.35, 0]), color="#EAB308", stroke_width=6, buff=0)
    lbl_sun = Text("Sunlight", font_size=19, color="#B45309", weight="BOLD").move_to(np.array([-2.75, 1.02, 0]))
    a_co2 = Arrow(np.array([-3.55, -0.55, 0]), np.array([-1.55, -0.15, 0]), color="#475569", stroke_width=5, buff=0)
    lbl_co2 = Text("CO₂ in", font_size=19, color=INK, weight="BOLD").move_to(np.array([-3.95, -0.65, 0]))
    a_h2o = Arrow(np.array([-1.4, -2.35, 0]), np.array([-0.45, -1.72, 0]), color=C_SKY, stroke_width=5, buff=0)
    lbl_h2o = _pill("H₂O (roots)", C_SKY, bg="#E0F2FE", font_size=17, pad_x=0.28, pad_y=0.12).move_to(np.array([-2.85, -2.15, 0]))
    scene.play(GrowArrow(a_sun), FadeIn(lbl_sun), GrowArrow(a_co2), FadeIn(lbl_co2), GrowArrow(a_h2o), FadeIn(lbl_h2o), run_time=0.9)

    # Animated Outputs (O₂, Glucose)
    a_o2 = Arrow(np.array([1.75, 0.5, 0]), np.array([3.65, 0.85, 0]), color=C_RED, stroke_width=6, buff=0)
    lbl_o2 = _pill("O₂ released", C_RED, bg="#FEE2E2", font_size=19, pad_x=0.32, pad_y=0.14).move_to(np.array([4.65, 0.85, 0]))
    a_glu = Arrow(np.array([1.75, 0.05, 0]), np.array([3.65, -0.45, 0]), color=C_GREEN, stroke_width=6, buff=0)
    lbl_glu = _pill("Glucose (C₆H₁₂O₆)", C_GREEN, bg="#DCFCE7", font_size=19, pad_x=0.32, pad_y=0.14).move_to(np.array([4.75, -0.45, 0]))
    scene.play(GrowArrow(a_o2), FadeIn(lbl_o2), GrowArrow(a_glu), FadeIn(lbl_glu), run_time=0.85)

    eq = _pill("6CO₂ + 6H₂O  + Light  →  C₆H₁₂O₆ + 6O₂", C_GREEN, bg="#DCFCE7", font_size=24, pad_x=0.6, pad_y=0.22).move_to(np.array([0, -3.02, 0]))
    scene.play(GrowFromCenter(eq), run_time=0.6)
    scene.wait(1.0)


# ---------------------------------------------------------------------------
# BIOLOGY 2: Human Heart & Circulatory Flow
# ---------------------------------------------------------------------------
def _scene_bio_human_heart(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, Circle, Dot, FadeIn, GrowArrow, GrowFromCenter, RoundedRectangle, Text, VGroup

    theme = SUBJECT_THEMES["biology"]
    _light_header(scene, f"{theme.label} · Circulatory System", "How the Human Heart Pumps Blood", theme.accent)

    # Top Lungs & Bottom Body nodes
    lungs = _pill("LUNGS  (Add O₂)", C_SKY, bg="#E0F2FE", font_size=21, pad_x=0.45, pad_y=0.18).move_to(np.array([0, 1.45, 0]))
    body = _pill("BODY  (Uses O₂)", C_VIOLET, bg="#EDE9FE", font_size=21, pad_x=0.45, pad_y=0.18).move_to(np.array([0, -2.55, 0]))

    # 4 chambers (Right side of heart on viewer's LEFT, standard anatomical view!)
    ra = RoundedRectangle(width=1.85, height=1.05, corner_radius=0.18, color="#1D4ED8", stroke_width=3).set_fill("#BFDBFE", opacity=1.0).move_to(np.array([-1.08, 0.05, 0]))
    rv = RoundedRectangle(width=1.85, height=1.05, corner_radius=0.18, color="#1E40AF", stroke_width=3).set_fill("#93C5FD", opacity=1.0).move_to(np.array([-1.08, -1.12, 0]))
    la = RoundedRectangle(width=1.85, height=1.05, corner_radius=0.18, color="#B91C1C", stroke_width=3).set_fill("#FECACA", opacity=1.0).move_to(np.array([1.08, 0.05, 0]))
    lv = RoundedRectangle(width=1.85, height=1.05, corner_radius=0.18, color="#991B1B", stroke_width=3).set_fill("#FCA5A5", opacity=1.0).move_to(np.array([1.08, -1.12, 0]))
    t_ra = Text("RA\n(Right Atrium)", font_size=14, color=INK, weight="BOLD").move_to(ra.get_center())
    t_rv = Text("RV\n(Right Ventricle)", font_size=14, color=INK, weight="BOLD").move_to(rv.get_center())
    t_la = Text("LA\n(Left Atrium)", font_size=14, color=INK, weight="BOLD").move_to(la.get_center())
    t_lv = Text("LV\n(Left Ventricle)", font_size=14, color=INK, weight="BOLD").move_to(lv.get_center())
    heart = VGroup(ra, rv, la, lv, t_ra, t_rv, t_la, t_lv)
    scene.play(FadeIn(lungs), FadeIn(body), GrowFromCenter(heart), run_time=0.85)

    # Blue deoxygenated arrows (Body -> RA -> RV -> Lungs) routed cleanly outside chambers
    a_b_ra = Arrow(np.array([-1.6, -2.25, 0]), np.array([-2.55, 0.05, 0]), color=C_BLUE, stroke_width=5, buff=0.05)
    a_ra_rv = Arrow(np.array([-1.08, -0.45, 0]), np.array([-1.08, -0.65, 0]), color=C_BLUE, stroke_width=5, buff=0)
    a_rv_l = Arrow(np.array([-2.45, -1.12, 0]), np.array([-1.5, 1.25, 0]), color=C_BLUE, stroke_width=5, buff=0.05)
    # Red oxygenated arrows (Lungs -> LA -> LV -> Body) routed cleanly outside chambers
    a_l_la = Arrow(np.array([1.5, 1.25, 0]), np.array([2.45, 0.05, 0]), color=C_RED, stroke_width=5, buff=0.05)
    a_la_lv = Arrow(np.array([1.08, -0.45, 0]), np.array([1.08, -0.65, 0]), color=C_RED, stroke_width=5, buff=0)
    a_lv_b = Arrow(np.array([2.55, -1.12, 0]), np.array([1.6, -2.25, 0]), color=C_RED, stroke_width=5, buff=0.05)

    scene.play(GrowArrow(a_b_ra), GrowArrow(a_rv_l), GrowArrow(a_l_la), GrowArrow(a_lv_b), run_time=0.95)

    # Legend left & right
    blue_leg = _pill("Blue = Low O₂", C_BLUE, bg="#DBEAFE", font_size=18, pad_x=0.35, pad_y=0.14).move_to(np.array([-4.55, -0.55, 0]))
    red_leg = _pill("Red = Rich O₂", C_RED, bg="#FEE2E2", font_size=18, pad_x=0.35, pad_y=0.14).move_to(np.array([4.55, -0.55, 0]))
    scene.play(FadeIn(blue_leg), FadeIn(red_leg), run_time=0.45)

    # Animated pumping pulse!
    scene.play(heart.animate.scale(1.06), run_time=0.28)
    scene.play(heart.animate.scale(1.0 / 1.06), run_time=0.28)
    scene.play(heart.animate.scale(1.06), run_time=0.28)
    scene.play(heart.animate.scale(1.0 / 1.06), run_time=0.28)
    _disclaimer(scene, "Simplified 4-chamber circulation diagram")
    scene.wait(0.8)


# ---------------------------------------------------------------------------
# COMPUTER SCIENCE 1: Binary Addition (with carry propagation!)
# ---------------------------------------------------------------------------
def _scene_cs_binary_addition(scene: Any, plan: UniversalPlan) -> None:
    from manim import FadeIn, GrowFromCenter, Line, Text, VGroup

    a_bin = str(plan.metadata.get("a_bin", "1011"))
    b_bin = str(plan.metadata.get("b_bin", "0110"))
    width = max(len(a_bin), len(b_bin))
    a_pad = a_bin.zfill(width)
    b_pad = b_bin.zfill(width)
    res_val = int(a_bin, 2) + int(b_bin, 2)
    res_bin = bin(res_val)[2:].zfill(width + 1)

    theme = SUBJECT_THEMES["computer_science"]
    _light_header(scene, f"{theme.label} · Binary Arithmetic", f"Binary Addition: {a_pad} + {b_pad}", theme.accent)

    # Compute exact carries right-to-left
    carries = [0] * (width + 1)
    sum_bits = [0] * (width + 1)
    c = 0
    for i in range(width):
        idx = width - 1 - i
        s = int(a_pad[idx]) + int(b_pad[idx]) + c
        sum_bits[idx + 1] = s % 2
        c = s // 2
        carries[idx] = c
    sum_bits[0] = c

    col_w = 1.05
    start_x = -2.25 - col_w * (width / 2.0 - 0.5)
    xs = [start_x + i * col_w for i in range(width + 1)]

    carry_lbl = Text("carry", font_size=18, color=C_AMBER, weight="BOLD").move_to(np.array([xs[0] - 1.15, 0.9, 0]))
    plus_lbl = Text("+", font_size=40, color=INK, weight="BOLD").move_to(np.array([xs[0] - 0.7, -0.65, 0]))
    div_line = Line(np.array([xs[0] - 0.9, -1.15, 0]), np.array([xs[-1] + 0.55, -1.15, 0]), color=INK, stroke_width=4)

    a_mobs = VGroup(*[Text(ch, font_size=44, color=INK, weight="BOLD").move_to(np.array([xs[i + 1], 0.15, 0])) for i, ch in enumerate(a_pad)])
    b_mobs = VGroup(*[Text(ch, font_size=44, color=INK, weight="BOLD").move_to(np.array([xs[i + 1], -0.65, 0])) for i, ch in enumerate(b_pad)])
    scene.play(FadeIn(carry_lbl), FadeIn(a_mobs), FadeIn(b_mobs), FadeIn(plus_lbl), FadeIn(div_line), run_time=0.8)

    # Reveal sum bits & carries right-to-left
    for col in range(width, 0, -1):
        s_mob = Text(str(sum_bits[col]), font_size=46, color=C_VIOLET, weight="BOLD").move_to(np.array([xs[col], -1.65, 0]))
        anims = [GrowFromCenter(s_mob)]
        if carries[col - 1] == 1:
            c_mob = Text("1", font_size=26, color=C_AMBER, weight="BOLD").move_to(np.array([xs[col - 1], 0.9, 0]))
            anims.append(GrowFromCenter(c_mob))
        scene.play(*anims, run_time=0.42)

    if sum_bits[0] == 1:
        lead = Text("1", font_size=46, color=C_GREEN, weight="BOLD").move_to(np.array([xs[0], -1.65, 0]))
        scene.play(GrowFromCenter(lead), run_time=0.4)

    # Right rules + decimal verification card
    rules = VGroup(
        _pill("0 + 0 = 0   |   0 + 1 = 1", C_BLUE, bg="#DBEAFE", font_size=20, pad_x=0.38, pad_y=0.16),
        _pill("1 + 1 = 10  (write 0, carry 1)", C_AMBER, bg="#FEF3C7", font_size=20, pad_x=0.38, pad_y=0.16),
        _pill("1 + 1 + 1 = 11 (write 1, carry 1)", C_RED, bg="#FEE2E2", font_size=20, pad_x=0.38, pad_y=0.16),
        _pill(f"Check: {int(a_bin, 2)} + {int(b_bin, 2)} = {res_val}₁₀  ✓", C_GREEN, bg="#DCFCE7", font_size=22, pad_x=0.42, pad_y=0.2),
    ).arrange(np.array([0, -1, 0]), buff=0.28).move_to(np.array([3.35, -0.35, 0]))
    scene.play(FadeIn(rules, lag_ratio=0.16, shift=np.array([0.25, 0, 0])), run_time=0.95)
    scene.wait(1.0)


# ---------------------------------------------------------------------------
# COMPUTER SCIENCE 2: CPU Architecture (Input -> CPU <-> RAM -> Output)
# ---------------------------------------------------------------------------
def _scene_cs_cpu_architecture(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, Dot, DoubleArrow, FadeIn, GrowArrow, GrowFromCenter, RoundedRectangle, Text, VGroup

    theme = SUBJECT_THEMES["computer_science"]
    _light_header(scene, f"{theme.label} · Computer Architecture", "How a Computer Processor (CPU) Works", theme.accent)

    # Left: Input Keyboard (real SVG)
    kb = default_registry.build("keyboard", scale=0.92, with_overlays=False).move_to(np.array([-4.55, -0.1, 0]))
    kb_lbl = Text("INPUT\n(Keyboard)", font_size=18, color=INK, weight="BOLD").next_to(kb, np.array([0, -1, 0]), buff=0.18)

    # Center: Expanded CPU box (CU, ALU, Registers)
    cpu_box = _card(3.75, 2.85, C_VIOLET, "#EDE9FE").move_to(np.array([0.0, 0.05, 0]))
    cpu_hdr = Text("CPU (Processor)", font_size=22, color=C_VIOLET, weight="BOLD").move_to(np.array([0.0, 1.05, 0]))
    cu = _pill("Control Unit (CU)", C_BLUE, bg="#DBEAFE", font_size=17, pad_x=0.35, pad_y=0.16).move_to(np.array([0.0, 0.35, 0]))
    alu = _pill("ALU (Math & Logic)", C_GREEN, bg="#DCFCE7", font_size=17, pad_x=0.35, pad_y=0.16).move_to(np.array([0.0, -0.32, 0]))
    regs = _pill("Registers (Fast)", C_AMBER, bg="#FEF3C7", font_size=17, pad_x=0.35, pad_y=0.16).move_to(np.array([0.0, -0.98, 0]))
    cpu_grp = VGroup(cpu_box, cpu_hdr, cu, alu, regs)

    # Bottom: RAM
    ram = _pill("RAM (Main Memory)", C_TEAL, bg="#CCFBF1", font_size=19, pad_x=0.45, pad_y=0.22).move_to(np.array([0.0, -2.55, 0]))

    # Right: Output Monitor (real SVG)
    mon = default_registry.build("monitor", scale=0.88, with_overlays=False).move_to(np.array([4.55, -0.05, 0]))
    mon_lbl = Text("OUTPUT\n(Monitor)", font_size=18, color=INK, weight="BOLD").next_to(mon, np.array([0, -1, 0]), buff=0.16)

    a_in = Arrow(np.array([-3.65, -0.1, 0]), np.array([-1.95, -0.1, 0]), color=C_BLUE, stroke_width=5.5, buff=0)
    a_out = Arrow(np.array([1.95, -0.1, 0]), np.array([3.65, -0.1, 0]), color=C_GREEN, stroke_width=5.5, buff=0)
    a_ram = DoubleArrow(np.array([0.0, -1.42, 0]), np.array([0.0, -2.18, 0]), color=C_TEAL, stroke_width=5, buff=0)

    scene.play(
        FadeIn(VGroup(kb, kb_lbl)),
        GrowFromCenter(cpu_grp),
        FadeIn(ram),
        FadeIn(VGroup(mon, mon_lbl)),
        GrowArrow(a_in), GrowArrow(a_out), GrowArrow(a_ram),
        run_time=1.0,
    )

    # Animated data packet moving Input -> CPU -> Output!
    pkt = Dot(np.array([-3.65, -0.1, 0]), radius=0.16, color=C_RED)
    scene.play(FadeIn(pkt), pkt.animate.move_to(np.array([-1.95, -0.1, 0])), run_time=0.55)
    scene.play(alu.animate.scale(1.1), run_time=0.22)
    scene.play(alu.animate.scale(1.0 / 1.1), run_time=0.22)
    scene.play(pkt.animate.move_to(np.array([3.65, -0.1, 0])), run_time=0.65)

    cycle = _pill("Fetch  →  Decode  →  Execute  →  Store", C_VIOLET, bg="#EDE9FE", font_size=21, pad_x=0.5, pad_y=0.18).move_to(np.array([0, 1.98, 0]))
    scene.play(GrowFromCenter(cycle), run_time=0.5)
    scene.wait(0.95)


# ---------------------------------------------------------------------------
# GEOGRAPHY: Water Cycle (Bright Light Theme, Zero Overlaps!)
# ---------------------------------------------------------------------------
def _scene_geo_water_cycle(scene: Any, plan: UniversalPlan) -> None:
    from manim import Arrow, FadeIn, GrowArrow, GrowFromCenter, Polygon, Rectangle, Text, VGroup

    theme = SUBJECT_THEMES["geography"]
    _light_header(scene, f"{theme.label} · Earth Science", "The Water Cycle", theme.accent)

    sun = default_registry.build("sun", scale=0.95, with_overlays=False).move_to(np.array([-4.45, 1.15, 0]))
    ocean = Rectangle(width=6.4, height=1.35, color="#0369A1", stroke_width=3).set_fill("#38BDF8", opacity=0.92).move_to(np.array([-2.9, -2.05, 0]))
    ocean_lbl = Text("Ocean / Lake", font_size=20, color="#FFFFFF", weight="BOLD").move_to(ocean.get_center())
    hill = default_registry.build("mountain", scale=1.55, with_overlays=False).move_to(np.array([3.3, -1.55, 0]))
    cloud = default_registry.build("cloud", scale=1.18, with_overlays=False).move_to(np.array([3.15, 1.15, 0]))
    drop = default_registry.build("water_drop", scale=0.58, with_overlays=False).move_to(np.array([3.65, -0.15, 0]))

    scene.play(FadeIn(sun, scale=0.8), FadeIn(ocean), FadeIn(ocean_lbl), FadeIn(hill), FadeIn(cloud, shift=np.array([0.2, 0, 0])), FadeIn(drop, scale=0.6), run_time=0.9)

    # 4 crisp labeled stage arrows positioned cleanly with zero overlaps
    a_evap = Arrow(np.array([-2.6, -1.2, 0]), np.array([-2.6, 0.85, 0]), color=C_AMBER, stroke_width=6, buff=0)
    l_evap = _pill("1. Evaporation ↑", C_AMBER, bg="#FEF3C7", font_size=18, pad_x=0.3, pad_y=0.14).move_to(np.array([-2.6, -0.18, 0]))

    a_cond = Arrow(np.array([-0.8, 1.15, 0]), np.array([1.55, 1.15, 0]), color="#64748B", stroke_width=6, buff=0)
    l_cond = _pill("2. Condensation", C_SKY, bg="#E0F2FE", font_size=18, pad_x=0.3, pad_y=0.14).move_to(np.array([0.38, 1.72, 0]))

    a_prec = Arrow(np.array([3.15, 0.45, 0]), np.array([3.15, -0.78, 0]), color=C_BLUE, stroke_width=6, buff=0)
    l_prec = _pill("3. Precipitation", C_BLUE, bg="#DBEAFE", font_size=18, pad_x=0.3, pad_y=0.14).move_to(np.array([4.95, -0.18, 0]))

    a_coll = Arrow(np.array([2.25, -2.05, 0]), np.array([0.45, -2.05, 0]), color=C_TEAL, stroke_width=6, buff=0)
    l_coll = _pill("4. Collection", C_TEAL, bg="#CCFBF1", font_size=18, pad_x=0.3, pad_y=0.14).move_to(np.array([1.35, -2.95, 0]))

    scene.play(GrowArrow(a_evap), GrowFromCenter(l_evap), run_time=0.65)
    scene.play(GrowArrow(a_cond), GrowFromCenter(l_cond), run_time=0.65)
    scene.play(GrowArrow(a_prec), GrowFromCenter(l_prec), run_time=0.65)
    scene.play(GrowArrow(a_coll), GrowFromCenter(l_coll), run_time=0.65)
    scene.wait(1.0)


_DEFAULT_PILLARS: dict[str, list[str]] = {
    "mathematics": ["Concept", "Formula", "Proof", "Example"],
    "physics": ["Model", "Forces", "Laws", "Solution"],
    "chemistry": ["Atoms", "Bonds", "Reaction", "Balance"],
    "biology": ["Structure", "Process", "Flow", "Outcome"],
    "computer_science": ["Input", "Algorithm", "State", "Output"],
    "electronics": ["Source", "Signal", "Circuit", "Load"],
    "engineering": ["Design", "Load", "Mechanism", "Output"],
    "environmental_science": ["System", "Cycle", "Impact", "Balance"],
    "geography": ["Source", "Process", "Landform", "Impact"],
    "astronomy": ["Body", "Gravity", "Orbit", "Scale"],
    "general_science": ["Observe", "Model", "Analyze", "Summary"],
}

_SUBJECT_FALLBACK_ICONS: dict[str, list[str]] = {
    "mathematics": ["ruler", "balance_scale", "die", "circle"],
    "physics": ["atom", "magnet", "pendulum", "rocket"],
    "chemistry": ["beaker", "atom", "thermometer", "bulb"],
    "biology": ["leaf", "flower", "tree", "fish"],
    "computer_science": ["keyboard", "cpu", "monitor", "laptop"],
    "electronics": ["battery", "bulb", "cpu", "magnet"],
    "engineering": ["gear", "ruler", "pendulum", "rocket"],
    "environmental_science": ["earth", "tree", "sun", "water_drop"],
    "geography": ["mountain", "cloud", "sun", "earth"],
    "astronomy": ["sun", "planet", "moon", "rocket"],
    "general_science": ["atom", "beaker", "prism", "bulb"],
}


def _build_equation_card(eq_str: str, idx: int, col: str, cw: float, ch: float, fsz: int) -> Any:
    from manim import Circle, RoundedRectangle, Text, VGroup

    box = RoundedRectangle(
        width=cw,
        height=ch,
        corner_radius=0.18,
        color=col,
        stroke_width=3.2,
    ).set_fill("#FFFFFF", opacity=0.98)
    badge_c = Circle(radius=0.22, color=col, stroke_width=0).set_fill(col, opacity=1.0)
    badge_c.move_to(box.get_left() + np.array([0.44, 0, 0]))
    badge_num = Text(str(idx + 1), font_size=15, color="#FFFFFF", weight="BOLD").move_to(badge_c.get_center())
    eq_txt = Text(eq_str, font_size=fsz, color=INK, weight="BOLD")
    max_w = cw - 1.15
    if eq_txt.width > max_w:
        eq_txt.scale_to_fit_width(max_w)
    if eq_txt.height > ch - 0.32:
        eq_txt.scale_to_fit_height(ch - 0.32)
    eq_txt.move_to(box.get_center() + np.array([0.20, 0, 0]))
    return VGroup(box, badge_c, badge_num, eq_txt)


def _tint_for_hex(color_hex: str) -> str:
    return {
        C_BLUE: "#EFF6FF",
        C_GREEN: "#F0FDF4",
        C_AMBER: "#FFFBEB",
        C_VIOLET: "#F5F3FF",
        C_SKY: "#F0F9FF",
        C_TEAL: "#F0FDFA",
        C_RED: "#FEF2F2",
        C_PINK: "#FDF2F8",
    }.get(color_hex, "#F1F5F9")


def _select_universal_objects(plan: UniversalPlan) -> tuple[str, list[str]]:
    """Deterministically select a suitable environment and up to 4 real SVG object IDs."""
    try:
        from engine.visual_mapping.engine import AutomaticVisualObjectEngine

        vp = AutomaticVisualObjectEngine().plan(f"{plan.title}. {plan.raw_prompt}")
        if not vp.supported:
            return "clean_math", []
        ids: list[str] = []
        for obj in vp.selected_objects:
            oid = obj.id
            if oid == "battery" and plan.subject == "biology":
                continue
            if vp.concept == "comparison" and oid in {"circle", "square"}:
                continue
            if oid not in ids and default_registry.find_exact(oid):
                ids.append(oid)
            if len(ids) >= 4:
                break
        env_id = vp.environment if ids else "clean_math"
        return env_id, ids
    except Exception:
        return "clean_math", []


def _play_signature_object_action(scene: Any, oid: str, mob: Any) -> None:
    from engine.actions.choreography import (
        animate_drive,
        animate_fill_level,
        animate_grow,
        animate_launch_rocket,
        animate_pulse_glow,
        animate_rotate_gear,
        animate_swing_pendulum,
        animate_tick_clock,
        animate_tip_scale,
    )

    try:
        if oid == "clock":
            animate_tick_clock(scene, mob, turns=0.5, run_time=0.85)
        elif oid == "balance_scale":
            animate_tip_scale(scene, mob, angle_rad=0.18, run_time=0.55)
        elif oid in {"thermometer", "beaker", "bottle"}:
            animate_fill_level(scene, mob, factor=1.35, run_time=0.6)
        elif oid == "rocket":
            animate_launch_rocket(scene, mob, dy=1.15, run_time=0.95)
        elif oid == "gear":
            animate_rotate_gear(scene, mob, turns=0.65, run_time=0.8)
        elif oid == "pendulum":
            animate_swing_pendulum(scene, mob, angle_rad=0.32, run_time=0.9)
        elif oid in {"car", "bus", "bicycle", "train"}:
            animate_drive(scene, mob, dx=0.9, run_time=0.8)
        elif oid in {"flower", "tree", "leaf"}:
            animate_grow(scene, mob, target_scale=1.12, run_time=0.55)
        elif oid in {"sun", "bulb", "magnet", "prism", "cpu", "traffic_light"}:
            animate_pulse_glow(scene, mob, color=C_AMBER, run_time=0.45)
    except Exception:
        pass


def _scene_universal_explainer(scene: Any, plan: UniversalPlan) -> None:
    """Zero-AI unified visual storyboard using bundled SVGs, environments, equation cards & flow."""
    from manim import (
        Arrow,
        FadeIn,
        GrowArrow,
        GrowFromCenter,
    )
    from engine.actions.choreography import animate_curved_connector, animate_flow_tokens
    from engine.generator.storyboard_fallback import _pick_contextual_icon_id, show_caption
    from engine.visual_mapping.environment_renderer import draw_environment

    theme = SUBJECT_THEMES.get(plan.subject, SUBJECT_THEMES["general_science"])
    accent = theme.accent
    tint = theme.tint_bg
    accents = [accent, C_BLUE, C_GREEN, C_VIOLET]

    raw_eqs = plan.equations or list(plan.metadata.get("equations", []))  # type: ignore[arg-type]
    eqs = [str(e).strip() for e in raw_eqs if str(e).strip()][:4]
    raw_pts = list(plan.metadata.get("key_points", []))  # type: ignore[arg-type]
    pts = [str(p).strip() for p in raw_pts if str(p).strip()][:4]
    pure_bp = bool(plan.metadata.get("pure_boilerplate", False))
    caption = str(plan.metadata.get("caption") or "").strip()

    env_id, matched_ids = _select_universal_objects(plan)
    use_env_backdrop = bool(matched_ids) and env_id not in {"clean_math", "generic"}
    dark_bg = False
    if use_env_backdrop:
        rig = draw_environment(scene, env_id)
        dark_bg = bool(getattr(rig, "is_dark", False))
    else:
        _add_light_grid(scene)

    _light_header(scene, theme.label, plan.title, accent)

    def _play_chips(items: list[str], y: float = -2.05) -> None:
        row_items = items[:3]
        if not row_items:
            return
        xs = np.linspace(-3.6, 3.6, len(row_items)) if len(row_items) > 1 else np.array([0.0])
        for idx, (pt, x) in enumerate(zip(row_items, xs)):
            chip_txt = pt if len(pt) <= 24 else pt[:23].rstrip() + "…"
            chip = _pill(chip_txt, accents[idx % len(accents)], bg="#FFFFFF" if dark_bg else tint, font_size=16, pad_x=0.34, pad_y=0.14)
            chip.move_to(np.array([float(x), y, 0]))
            scene.play(FadeIn(chip, shift=np.array([0, 0.14, 0])), run_time=0.28)

    float_targets: list[Any] = []

    if matched_ids and eqs:
        # Case A: Matched SVG objects on top + Unicode equation cards below.
        obj_ids = matched_ids[:3]
        ox_span = min(7.6, max(2.8, (len(obj_ids) - 1) * 3.0))
        oxs = np.linspace(-ox_span / 2, ox_span / 2, len(obj_ids)) if len(obj_ids) > 1 else np.array([0.0])
        cards_top: list[Any] = []
        for idx, (oid, x) in enumerate(zip(obj_ids, oxs)):
            col = accents[idx % len(accents)]
            mob = default_registry.build(oid, scale=0.76)
            card = make_tinted_icon_card(
                mob,
                label=oid.replace("_", " ").title(),
                accent=col,
                fill=_tint_for_hex(col),
                width=2.1,
                height=1.72,
                dark_bg=dark_bg,
            ).move_to(np.array([float(x), 1.05, 0]))
            scene.play(GrowFromCenter(card), run_time=0.40)
            cards_top.append(card)
            float_targets.append(card)
            if idx == 0:
                animate_sparkle_burst(scene, (float(x), 1.05), color=col, radius=0.82, run_time=0.28)
        for i in range(len(cards_top) - 1):
            animate_curved_connector(
                scene,
                cards_top[i].get_right() + np.array([0.08, 0.12, 0]),
                cards_top[i + 1].get_left() + np.array([-0.08, 0.12, 0]),
                color=accents[i % len(accents)],
                angle=0.24 if i % 2 == 0 else -0.24,
                run_time=0.35,
            )

        eq_show = eqs[:2]
        if len(eq_show) == 1:
            ec = _build_equation_card(eq_show[0], 0, accent, 8.6, 1.15, 28).move_to(np.array([0.0, -1.02, 0]))
            scene.play(GrowFromCenter(ec), run_time=0.46)
        else:
            for idx, (eq_str, cx) in enumerate(zip(eq_show, (-2.9, 2.9))):
                ec = _build_equation_card(eq_str, idx, accents[idx % len(accents)], 5.3, 1.10, 22).move_to(np.array([cx, -1.02, 0]))
                scene.play(GrowFromCenter(ec), run_time=0.42)

        if pts:
            _play_chips(pts, y=-2.15)
        if float_targets:
            animate_idle_float(scene, float_targets[:3], amplitude=0.05, run_time=0.65)

    elif matched_ids:
        # Case B: Matched SVG objects with tinted cards, flow connectors, signature action & chips.
        obj_ids = matched_ids[:4]
        count = len(obj_ids)
        span = min(9.4, max(3.6, (count - 1) * 2.95))
        xs = np.linspace(-span / 2, span / 2, count) if count > 1 else np.array([0.0])
        built: list[tuple[str, Any, Any]] = []
        for idx, (oid, x) in enumerate(zip(obj_ids, xs)):
            col = accents[idx % len(accents)]
            mob = default_registry.build(oid, scale=0.86 if count <= 3 else 0.76)
            card = make_tinted_icon_card(
                mob,
                label=oid.replace("_", " ").title(),
                accent=col,
                fill=_tint_for_hex(col),
                width=2.15 if count <= 3 else 1.92,
                height=1.92 if count <= 3 else 1.78,
                dark_bg=dark_bg,
            ).move_to(np.array([float(x), 0.28, 0]))
            scene.play(GrowFromCenter(card), run_time=0.40)
            built.append((oid, mob, card))
            if oid not in {"car", "bus", "bicycle", "train", "rocket", "balance_scale", "pendulum"}:
                float_targets.append(card)
            if idx == 0:
                animate_sparkle_burst(scene, (float(x), 0.28), color=col, radius=0.90, run_time=0.30)

        for i in range(len(built) - 1):
            if plan.subject == "computer_science":
                animate_flow_tokens(scene, built[i][2].get_right(), built[i + 1][2].get_left(), count=3, color=C_BLUE, run_time=0.50)
            else:
                animate_curved_connector(
                    scene,
                    built[i][2].get_right() + np.array([0.08, 0.16, 0]),
                    built[i + 1][2].get_left() + np.array([-0.08, 0.16, 0]),
                    color=accents[i % len(accents)],
                    angle=0.28 if i % 2 == 0 else -0.28,
                    run_time=0.36,
                )

        _play_signature_object_action(scene, built[0][0], built[0][1])

        if pts:
            _play_chips(pts, y=-1.88)
        if float_targets:
            animate_idle_float(scene, float_targets[:3], amplitude=0.05, run_time=0.65)

    elif eqs:
        # Case C: Equations with no explicit physical object — sharp equation cards + subject icon accent.
        n_eq = len(eqs)
        if n_eq == 1:
            specs = [(0.0, 0.35, 9.2, 1.65, 36)]
        elif n_eq == 2:
            specs = [(0.0, 0.95, 9.2, 1.18, 30), (0.0, -0.55, 9.2, 1.18, 30)]
        elif n_eq == 3:
            specs = [(-3.0, 0.85, 5.4, 1.22, 24), (3.0, 0.85, 5.4, 1.22, 24), (0.0, -0.75, 6.2, 1.22, 26)]
        else:
            specs = [
                (-3.0, 0.85, 5.4, 1.22, 24),
                (3.0, 0.85, 5.4, 1.22, 24),
                (-3.0, -0.75, 5.4, 1.22, 24),
                (3.0, -0.75, 5.4, 1.22, 24),
            ]

        for idx, (eq_str, (cx, cy, cw, ch, fsz)) in enumerate(zip(eqs, specs)):
            col = accents[idx % len(accents)]
            card = _build_equation_card(eq_str, idx, col, cw, ch, fsz).move_to(np.array([cx, cy, 0]))
            scene.play(GrowFromCenter(card), run_time=0.52)

        subj_icons = _SUBJECT_FALLBACK_ICONS.get(plan.subject, _SUBJECT_FALLBACK_ICONS["general_science"])
        corner_icon = load_contextual_icon(subj_icons[0], height=0.66)
        if corner_icon is not None:
            corner_icon.move_to(np.array([5.55, 2.55, 0]))
            scene.play(FadeIn(corner_icon, scale=0.82), run_time=0.28)

        if pts:
            _play_chips(pts, y=-2.05)
    else:
        # Case D: General/abstract topic — subject-themed SVG pillar cards connected by flow arrows.
        labels = (
            _DEFAULT_PILLARS.get(plan.subject, _DEFAULT_PILLARS["general_science"])
            if (pure_bp or not pts)
            else pts[:4]
        )
        icon_pool = _SUBJECT_FALLBACK_ICONS.get(plan.subject, _SUBJECT_FALLBACK_ICONS["general_science"])
        count = len(labels)
        span = min(9.8, max(3.6, (count - 1) * 3.15))
        xs = np.linspace(-span / 2, span / 2, count) if count > 1 else np.array([0.0])

        nodes = []
        for idx, (label, x) in enumerate(zip(labels, xs)):
            col = accents[idx % len(accents)]
            ctx_icon = _pick_contextual_icon_id(label, idx)
            icon_id = ctx_icon if ctx_icon != "bulb" or plan.subject in {"electronics", "general_science"} else icon_pool[idx % len(icon_pool)]
            icon_mob = load_contextual_icon(icon_id, height=0.88) or load_contextual_icon(icon_pool[idx % len(icon_pool)], height=0.88) or default_registry.build("bulb", scale=0.8, with_overlays=False)
            tag_txt = label if len(label) <= 20 else label[:19].rstrip() + "…"
            node = make_tinted_icon_card(
                icon_mob,
                label=tag_txt,
                accent=col,
                fill=_tint_for_hex(col),
                width=2.15 if count <= 3 else 1.92,
                height=1.78,
                dark_bg=dark_bg,
            ).move_to(np.array([float(x), 0.25, 0]))

            scene.play(GrowFromCenter(node), run_time=0.42)
            if idx == 0:
                animate_sparkle_burst(scene, (float(x), 0.25), color=col, radius=0.9, run_time=0.32)
            nodes.append(node)
            if idx > 0:
                arr = Arrow(
                    nodes[idx - 1].get_right(),
                    node.get_left(),
                    buff=0.10,
                    color=col,
                    stroke_width=4,
                    max_tip_length_to_length_ratio=0.22,
                )
                scene.play(GrowArrow(arr), run_time=0.30)
        if nodes:
            animate_idle_float(scene, nodes, amplitude=0.06, run_time=0.70)

    if caption:
        show_caption(scene, caption, run_time=0.35)
    elif plan.simplified_note:
        show_caption(scene, plan.simplified_note, run_time=0.35)

    scene.wait(1.2)


from engine.generator.chemistry_scenes import CHEMISTRY_SCENE_DISPATCH
from engine.generator.physics_scenes import PHYSICS_SCENE_DISPATCH

MULTI_SUBJECT_DISPATCH = {
    "phys_gravity": _scene_phys_gravity,
    "phys_newtons_third_law": _scene_phys_newtons_third_law,
    "phys_electric_circuit": _scene_phys_electric_circuit,
    "chem_atomic_structure": _scene_chem_atomic_structure,
    "chem_water_formation": _scene_chem_water_formation,
    "chem_chemical_bonding": _scene_chem_chemical_bonding,
    "bio_photosynthesis": _scene_bio_photosynthesis,
    "bio_human_heart": _scene_bio_human_heart,
    "cs_binary_addition": _scene_cs_binary_addition,
    "cs_cpu_architecture": _scene_cs_cpu_architecture,
    "geo_water_cycle": _scene_geo_water_cycle,
    "universal_explainer": _scene_universal_explainer,
    **PHYSICS_SCENE_DISPATCH,
    **CHEMISTRY_SCENE_DISPATCH,
}


def play_universal_plan(scene: Any, plan: UniversalPlan) -> bool:
    """Render any bright 2D UniversalPlan across Math, Physics, Chemistry, Biology, CS & Geography."""
    fn = MULTI_SUBJECT_DISPATCH.get(plan.scene_kind)
    if fn is not None:
        if plan.scene_kind != "universal_explainer":
            _add_light_grid(scene)
        fn(scene, plan)
        return True

    # Delegate bright object-based Math/Physics scenes (obj_addition, obj_car_speed_line, etc.)
    if plan.scene_kind.startswith("obj_"):
        from engine.analyzer.script_parser import ParsedScene

        ps = ParsedScene(
            scene_index=0,
            scene_id="universal_1",
            title=plan.title,
            kind=plan.scene_kind,
            raw_text=plan.raw_prompt,
        )
        return play_visual_math_scene(scene, ps)

    return False
