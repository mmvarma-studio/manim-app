"""Automated tests for the Physics & Chemistry expansion pack."""

from __future__ import annotations

import pytest

from engine.analyzer.script_parser import parse_script
from engine.chemistry.registries import REACTION_REGISTRY, verify_atom_conservation
from engine.generator.multi_subject_scenes import MULTI_SUBJECT_DISPATCH
from engine.subjects.models import UniversalPlan
from engine.subjects.recognition import SubjectRecognitionEngine
from engine.subjects.validator import ScientificCorrectnessValidator


@pytest.mark.parametrize(
    ("prompt", "expected_subject", "expected_kind"),
    [
        ("Why does ice melt when we heat it?", "physics", "phys_phase_change"),
        ("Explain Newton's second law F = m * a using mass and acceleration.", "physics", "phys_newtons_second_law"),
        ("Explain projectile motion and its parabolic trajectory.", "physics", "phys_projectile_motion"),
        ("Explain waves, wavelength, frequency, and sound waves.", "physics", "phys_waves_sound"),
        ("Explain refraction, Snell's law, and convex lens ray diagram.", "physics", "phys_optics_refraction"),
        ("Explain kinetic and potential energy conservation using a pendulum.", "physics", "phys_energy_pendulum"),
        ("Explain states of matter: solid, liquid, and gas.", "chemistry", "chem_states_of_matter"),
        ("Explain acids, bases, pH scale, and neutralization.", "chemistry", "chem_ph_neutralization"),
        ("Explain balancing chemical equation for combustion of methane CH4 + O2.", "chemistry", "chem_equation_balancing"),
        ("Explain periodic table trends: atomic radius and electronegativity.", "chemistry", "chem_periodic_trends"),
        ("Explain types of chemical reactions, exothermic and endothermic.", "chemistry", "chem_reaction_types"),
    ],
)
def test_all_11_new_physics_chemistry_prompts(
    prompt: str, expected_subject: str, expected_kind: str
) -> None:
    engine = SubjectRecognitionEngine()
    validator = ScientificCorrectnessValidator()
    plan = engine.recognize(prompt)
    assert plan.supported is True
    assert plan.subject == expected_subject
    assert plan.scene_kind == expected_kind
    assert expected_kind in MULTI_SUBJECT_DISPATCH

    result = validator.validate(plan)
    assert result.ok is True, f"Validation failed for {expected_kind}: {result.errors}"
    assert len(result.checks) >= 2


def test_new_chemistry_reactions_conserve_atoms() -> None:
    for rxn_id in ("acid_base_neutralization", "methane_combustion", "hydrogen_peroxide_decomp"):
        rxn = REACTION_REGISTRY[rxn_id]
        ok, lhs, rhs = verify_atom_conservation(rxn)
        assert ok is True, f"{rxn_id} not balanced: {lhs} != {rhs}"


def test_validator_rejects_invalid_physics_and_chemistry_params() -> None:
    validator = ScientificCorrectnessValidator()

    bad_f = UniversalPlan(
        supported=True,
        subject="physics",
        concept="newtons_second_law",
        scene_kind="phys_newtons_second_law",
        title="Bad F=ma",
        raw_prompt="bad",
        metadata={"force_n": 12.0, "mass_light_kg": 2.0, "accel_light_ms2": 99.0, "mass_heavy_kg": 6.0, "accel_heavy_ms2": 2.0},
    )
    assert validator.validate(bad_f).ok is False

    bad_wave = UniversalPlan(
        supported=True,
        subject="physics",
        concept="waves_sound",
        scene_kind="phys_waves_sound",
        title="Bad wave",
        raw_prompt="bad",
        metadata={"frequency_hz": 5.0, "wavelength_m": 2.0, "speed_ms": 999.0},
    )
    assert validator.validate(bad_wave).ok is False

    bad_ph = UniversalPlan(
        supported=True,
        subject="chemistry",
        concept="acids_bases_ph",
        scene_kind="chem_ph_neutralization",
        title="Bad pH",
        raw_prompt="bad",
        metadata={"sample_ph": 19.0},
    )
    assert validator.validate(bad_ph).ok is False


def test_6_step_ice_melting_script_routes_to_physics_phase_change_modes() -> None:
    prompt = '''Create a visually attractive 2D/2.5D Manim educational physics animation explaining **"Why Does Ice Melt When We Heat It?"**

1. **Starting condition:** Show solid ice cubes at 0°C.
2. **Heating process:** Show heat energy transferring from the surroundings into the ice.
3. **Particle visualization:** Gradually increase the vibration of the water molecules.
4. **Melting process:** Show the ice structure breaking down and changing into liquid water.
5. **Thermometer:** Display an animated thermometer remaining at approximately 0°C until the ice has melted.
6. **Final result:** Show the completely melted ice becoming liquid water.

Narration:
"When we give heat energy to ice, its particles gain energy."
'''
    script = parse_script(prompt)
    assert script.is_multi_scene is True
    assert len(script.scenes) == 6
    assert [s.kind for s in script.scenes] == ["phys_phase_change"] * 6
    assert [s.params.get("step_mode") for s in script.scenes] == [
        "starting",
        "heating",
        "particles",
        "melting",
        "thermometer",
        "comparison",
    ]
    assert "heat energy to ice" in script.scenes[5].caption.lower()
