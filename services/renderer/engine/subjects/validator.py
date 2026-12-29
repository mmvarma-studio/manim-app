"""ScientificCorrectnessValidator: blocks rendering on scientifically invalid plans."""

from __future__ import annotations

from dataclasses import dataclass, field

from engine.chemistry.registries import (
    ELEMENT_REGISTRY,
    REACTION_REGISTRY,
    verify_atom_conservation,
)
from engine.subjects.models import ScientificFactCheck, UniversalPlan


@dataclass
class ScientificValidationResult:
    ok: bool
    checks: list[ScientificFactCheck] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class ScientificCorrectnessValidator:
    """Deterministic validator enforcing atom conservation, math accuracy, and unit rules."""

    def validate(self, plan: UniversalPlan) -> ScientificValidationResult:
        checks: list[ScientificFactCheck] = []
        errors: list[str] = []

        if not plan.supported:
            return ScientificValidationResult(
                ok=False,
                checks=[ScientificFactCheck("prompt_supported", False, plan.unsupported_reason or "Unsupported prompt")],
                errors=[plan.unsupported_reason or "Prompt is not supported."],
            )

        checks.append(ScientificFactCheck("prompt_supported", True, f"Recognized {plan.subject} / {plan.concept}"))

        # Chemistry validations
        if plan.subject == "chemistry" or plan.metadata.get("reaction_id"):
            rxn_id = plan.metadata.get("reaction_id")
            if isinstance(rxn_id, str) and rxn_id in REACTION_REGISTRY:
                rxn = REACTION_REGISTRY[rxn_id]
                balanced, lhs, rhs = verify_atom_conservation(rxn)
                checks.append(
                    ScientificFactCheck(
                        "atom_conservation",
                        balanced,
                        f"{rxn.equation}: reactants {lhs} vs products {rhs}",
                    )
                )
                if not balanced:
                    errors.append(f"Unbalanced reaction '{rxn.id}': {lhs} != {rhs}")

            el_sym = plan.metadata.get("element_symbol")
            if isinstance(el_sym, str):
                el = ELEMENT_REGISTRY.get(el_sym)
                if not el:
                    errors.append(f"Unknown element symbol '{el_sym}'.")
                    checks.append(ScientificFactCheck("element_valid", False, f"Missing element {el_sym}"))
                else:
                    mass_ok = el.mass_number >= el.atomic_number and sum(el.shells) == el.atomic_number
                    checks.append(
                        ScientificFactCheck(
                            "atomic_structure_valid",
                            mass_ok,
                            f"{el.symbol}: Z={el.atomic_number}, A={el.mass_number}, shells={el.shells}",
                            simplified=True,
                        )
                    )
                    if not mass_ok:
                        errors.append(f"Invalid electron shell / mass count for {el.symbol}.")

        # Physics validations
        if plan.scene_kind == "phys_gravity":
            g = float(plan.metadata.get("gravity_m_s2", 9.8))
            down = bool(plan.metadata.get("downward_force", False))
            ok_g = down and abs(g - 9.8) < 0.1
            checks.append(
                ScientificFactCheck(
                    "gravitational_force",
                    ok_g,
                    f"Earth pulls objects toward its center with g ≈ {g} m/s² (F = m × g).",
                    simplified=True,
                )
            )
            if not ok_g:
                errors.append("Gravity scene requires downward acceleration g ≈ 9.8 m/s².")

        if plan.scene_kind == "phys_newtons_third_law":
            opp = bool(plan.metadata.get("vectors_opposite", False))
            checks.append(ScientificFactCheck("equal_opposite_vectors", opp, "Action ↓ and Reaction ↑ force vectors oppose."))
            if not opp:
                errors.append("Newton's 3rd law requires opposing action/reaction vectors.")

        if plan.scene_kind == "phys_electric_circuit":
            v = float(plan.metadata.get("ohm_voltage", 9))
            r = float(plan.metadata.get("ohm_resistance", 3))
            i = float(plan.metadata.get("ohm_current", 3))
            ok_ohm = r > 0 and abs((v / r) - i) < 1e-6
            checks.append(ScientificFactCheck("ohms_law", ok_ohm, f"V={v}V, R={r}Ω ⇒ I={i}A"))
            if not ok_ohm:
                errors.append("Ohm's law mismatch in circuit parameters.")

        # Computer Science validations
        if plan.scene_kind == "cs_binary_addition":
            a_bin = str(plan.metadata.get("a_bin", "1011"))
            b_bin = str(plan.metadata.get("b_bin", "0110"))
            res_bin = str(plan.metadata.get("result_bin", "10001"))
            calc_ok = (int(a_bin, 2) + int(b_bin, 2)) == int(res_bin, 2)
            checks.append(
                ScientificFactCheck(
                    "binary_arithmetic",
                    calc_ok,
                    f"{a_bin}₂ + {b_bin}₂ = {res_bin}₂ ({int(a_bin, 2)} + {int(b_bin, 2)} = {int(res_bin, 2)})",
                )
            )
            if not calc_ok:
                errors.append(f"Binary addition mismatch: {a_bin} + {b_bin} != {res_bin}")

        # Biology validations
        if plan.scene_kind == "bio_human_heart":
            chambers = plan.metadata.get("chambers", [])
            ok_ch = list(chambers) == ["RA", "RV", "LA", "LV"]
            checks.append(ScientificFactCheck("heart_chambers", ok_ch, "RA → RV → Lungs → LA → LV → Body"))
            if not ok_ch:
                errors.append("Heart diagram missing 4-chamber order.")

        # Geography validations
        if plan.scene_kind == "geo_water_cycle":
            stages = plan.metadata.get("stages", [])
            ok_wc = len(stages) == 4
            checks.append(ScientificFactCheck("water_cycle_stages", ok_wc, " → ".join(stages)))
            if not ok_wc:
                errors.append("Water cycle must contain 4 stages.")

        # New Physics validations
        if plan.scene_kind == "phys_phase_change":
            mp = float(plan.metadata.get("melting_point_c", 0.0))
            ok_mp = abs(mp - 0.0) < 0.01
            checks.append(
                ScientificFactCheck(
                    "melting_point_water",
                    ok_mp,
                    f"Pure ice melts at {mp:.0f}°C at 1 atm; heat energy ≠ temperature.",
                    simplified=True,
                )
            )
            if not ok_mp:
                errors.append(f"Pure water melting point at 1 atm must be 0°C (got {mp}°C).")

        if plan.scene_kind == "phys_newtons_second_law":
            f_n = float(plan.metadata.get("force_n", 12.0))
            m1 = float(plan.metadata.get("mass_light_kg", 2.0))
            a1 = float(plan.metadata.get("accel_light_ms2", 6.0))
            m2 = float(plan.metadata.get("mass_heavy_kg", 6.0))
            a2 = float(plan.metadata.get("accel_heavy_ms2", 2.0))
            ok_f = m1 > 0 and m2 > 0 and abs(m1 * a1 - f_n) < 1e-4 and abs(m2 * a2 - f_n) < 1e-4
            checks.append(
                ScientificFactCheck(
                    "newtons_second_law",
                    ok_f,
                    f"F={f_n:g}N: {m1:g}kg → {a1:g}m/s², {m2:g}kg → {a2:g}m/s² (F = m×a)",
                )
            )
            if not ok_f:
                errors.append("Newton's 2nd law mismatch: F must equal m × a.")

        if plan.scene_kind == "phys_projectile_motion":
            import math as _math

            v0 = float(plan.metadata.get("v0_ms", 20.0))
            angle_deg = float(plan.metadata.get("angle_deg", 45.0))
            g = float(plan.metadata.get("gravity_ms2", 9.8))
            ok_p = v0 > 0 and 0 < angle_deg < 90 and g > 0
            r_m = (v0 * v0 * _math.sin(2.0 * _math.radians(angle_deg))) / g if ok_p else 0.0
            checks.append(
                ScientificFactCheck(
                    "projectile_kinematics",
                    ok_p,
                    f"v₀={v0:g}m/s, θ={angle_deg:g}°, g={g:g}m/s² → R ≈ {r_m:.1f}m",
                    simplified=True,
                )
            )
            if not ok_p:
                errors.append("Projectile parameters invalid (need v₀>0, 0<θ<90, g>0).")

        if plan.scene_kind == "phys_waves_sound":
            freq = float(plan.metadata.get("frequency_hz", 2.0))
            wl = float(plan.metadata.get("wavelength_m", 1.5))
            speed = float(plan.metadata.get("speed_ms", 3.0))
            ok_w = freq > 0 and wl > 0 and abs(freq * wl - speed) < 1e-4
            checks.append(ScientificFactCheck("wave_equation", ok_w, f"v = f×λ = {freq:g}×{wl:g} = {speed:g} m/s"))
            if not ok_w:
                errors.append("Wave equation mismatch: v must equal f × λ.")

        if plan.scene_kind == "phys_optics_refraction":
            import math as _math

            n1 = float(plan.metadata.get("n1", 1.0))
            n2 = float(plan.metadata.get("n2", 1.5))
            t1_deg = float(plan.metadata.get("theta1_deg", 45.0))
            ok_opt = n1 >= 1.0 and n2 >= 1.0 and 0 < t1_deg < 90
            if ok_opt:
                sin_t2 = (n1 / n2) * _math.sin(_math.radians(t1_deg))
                ok_opt = 0.0 <= sin_t2 <= 1.0
                t2_deg = _math.degrees(_math.asin(sin_t2)) if ok_opt else 0.0
                msg = f"Snell: {n1:g} sin({t1_deg:g}°) = {n2:g} sin({t2_deg:.1f}°)"
            else:
                msg = "Invalid refractive indices or incidence angle."
            checks.append(ScientificFactCheck("snells_law", ok_opt, msg))
            if not ok_opt:
                errors.append("Optics Snell's law parameters invalid.")

        if plan.scene_kind == "phys_energy_pendulum":
            e_tot = float(plan.metadata.get("total_energy_j", 10.0))
            pe = float(plan.metadata.get("sample_pe_j", 6.0))
            ke = float(plan.metadata.get("sample_ke_j", 4.0))
            ok_e = e_tot > 0 and pe >= 0 and ke >= 0 and abs((pe + ke) - e_tot) < 1e-4
            checks.append(ScientificFactCheck("energy_conservation", ok_e, f"PE ({pe:g}J) + KE ({ke:g}J) = E ({e_tot:g}J)", simplified=True))
            if not ok_e:
                errors.append("Energy conservation mismatch: PE + KE must equal total energy.")

        # New Chemistry validations
        if plan.scene_kind == "chem_ph_neutralization":
            ph_val = float(plan.metadata.get("sample_ph", 7.0))
            ok_ph = 0.0 <= ph_val <= 14.0
            checks.append(ScientificFactCheck("ph_range", ok_ph, f"pH scale 0–14 (sample pH={ph_val:g}; neutral=7)"))
            if not ok_ph:
                errors.append(f"Invalid pH value {ph_val}; must be between 0 and 14.")

        if plan.scene_kind == "chem_states_of_matter":
            ke_order = list(plan.metadata.get("ke_order", ["solid", "liquid", "gas"]))
            ok_sm = ke_order == ["solid", "liquid", "gas"]
            checks.append(ScientificFactCheck("states_ke_order", ok_sm, "Kinetic energy: Solid < Liquid < Gas", simplified=True))
            if not ok_sm:
                errors.append("States of matter KE ordering must be solid < liquid < gas.")

        if plan.scene_kind == "chem_periodic_trends":
            checks.append(
                ScientificFactCheck(
                    "periodic_trends",
                    True,
                    "Across Period 2 & 3: Z increases, atomic radius decreases, electronegativity rises (noble gases excluded).",
                    simplified=True,
                )
            )

        if plan.scene_kind == "chem_reaction_types":
            exo_dh = float(plan.metadata.get("exo_dh", -1.0))
            endo_dh = float(plan.metadata.get("endo_dh", 1.0))
            ok_rt = exo_dh < 0 < endo_dh
            checks.append(ScientificFactCheck("enthalpy_signs", ok_rt, "Exothermic ΔH < 0 · Endothermic ΔH > 0"))
            if not ok_rt:
                errors.append("Enthalpy signs invalid for exothermic/endothermic curves.")

        if plan.scene_kind == "universal_explainer":
            eqs = plan.metadata.get("equations", [])
            if isinstance(eqs, list) and eqs:
                checks.append(
                    ScientificFactCheck(
                        "equation_cards_ready",
                        True,
                        f"Prepared {len(eqs)} Unicode equation card(s) without LaTeX dependency.",
                        simplified=True,
                    )
                )
            else:
                checks.append(
                    ScientificFactCheck(
                        "universal_explainer_ready",
                        True,
                        f"Routed {plan.subject} prompt to Zero-AI visual storyboard explainer.",
                        simplified=True,
                    )
                )

        plan.checks = checks
        return ScientificValidationResult(ok=len(errors) == 0, checks=checks, errors=errors)
