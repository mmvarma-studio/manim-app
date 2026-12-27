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

        plan.checks = checks
        return ScientificValidationResult(ok=len(errors) == 0, checks=checks, errors=errors)
