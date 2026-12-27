"""Pytest verification suite for the Universal Multi-Subject Text-to-Manim Engine."""

from __future__ import annotations

import pytest

from engine.chemistry.registries import (
    ELEMENT_REGISTRY,
    REACTION_REGISTRY,
    ReactionSpec,
    verify_atom_conservation,
)
from engine.generator.multi_subject_scenes import MULTI_SUBJECT_DISPATCH
from engine.subjects.recognition import SubjectRecognitionEngine
from engine.subjects.validator import ScientificCorrectnessValidator

MANDATORY_12 = [
    ("Explain addition using apples.", "mathematics", "obj_addition"),
    ("Explain Newton's third law using a rocket.", "physics", "phys_newtons_third_law"),
    ("How does an electric circuit work?", "physics", "phys_electric_circuit"),
    ("Explain the structure of an atom.", "chemistry", "chem_atomic_structure"),
    ("How are water molecules formed?", "chemistry", "chem_water_formation"),
    ("Explain photosynthesis.", "biology", "bio_photosynthesis"),
    ("Show how the human heart pumps blood.", "biology", "bio_human_heart"),
    ("Explain binary addition.", "computer_science", "cs_binary_addition"),
    ("Explain how a car's speed changes over time.", "physics", "obj_car_speed_line"),
    ("Explain ionic and covalent bonding.", "chemistry", "chem_chemical_bonding"),
    ("Show the water cycle.", "geography", "geo_water_cycle"),
    ("Explain the working of a computer processor.", "computer_science", "cs_cpu_architecture"),
]


@pytest.mark.parametrize(("prompt", "expected_subject", "expected_kind"), MANDATORY_12)
def test_all_12_mandatory_prompts_route_and_validate(
    prompt: str, expected_subject: str, expected_kind: str
) -> None:
    engine = SubjectRecognitionEngine()
    validator = ScientificCorrectnessValidator()

    plan = engine.recognize(prompt)
    assert plan.supported is True, f"Failed on: {prompt}"
    assert plan.subject == expected_subject
    assert plan.scene_kind == expected_kind

    val = validator.validate(plan)
    assert val.ok is True, f"Validation failed on '{prompt}': {val.errors}"
    assert len(val.checks) >= 1

    # Ensure renderer handler exists for every non-obj kind
    if not expected_kind.startswith("obj_"):
        assert expected_kind in MULTI_SUBJECT_DISPATCH


def test_all_registered_chemistry_reactions_conserve_atoms() -> None:
    for rxn_id, rxn in REACTION_REGISTRY.items():
        balanced, lhs, rhs = verify_atom_conservation(rxn)
        assert balanced is True, f"Reaction {rxn_id} unbalanced: {lhs} != {rhs}"


def test_unbalanced_reaction_is_rejected() -> None:
    bad = ReactionSpec(
        id="bad_water",
        name="Broken water",
        equation="H2 + O2 -> H2O",
        reactants=((1, "H2"), (1, "O2")),
        products=((1, "H2O"),),
    )
    balanced, lhs, rhs = verify_atom_conservation(bad)
    assert balanced is False
    assert lhs == {"H": 2, "O": 2}
    assert rhs == {"H": 2, "O": 1}


def test_element_registry_shell_and_mass_consistency() -> None:
    for sym, el in ELEMENT_REGISTRY.items():
        assert sum(el.shells) == el.atomic_number, f"{sym} shells mismatch"
        assert el.mass_number >= el.atomic_number, f"{sym} mass < Z"


def test_binary_addition_validator_catches_mismatch() -> None:
    engine = SubjectRecognitionEngine()
    validator = ScientificCorrectnessValidator()
    plan = engine.recognize("Explain binary addition of 1011 + 0110")
    assert plan.metadata["result_bin"] == "10001"
    assert validator.validate(plan).ok is True

    # Corrupt result and verify validator blocks it
    plan.metadata["result_bin"] = "10000"
    res = validator.validate(plan)
    assert res.ok is False
    assert any("Binary addition mismatch" in e for e in res.errors)


def test_unsupported_and_gibberish_prompts_fail_honestly() -> None:
    engine = SubjectRecognitionEngine()
    validator = ScientificCorrectnessValidator()

    for bad_prompt in ("asdfgh", "   ", "Explain quantum chromodynamics lattice renormalization"):
        plan = engine.recognize(bad_prompt)
        assert plan.supported is False
        assert plan.unsupported_reason
        assert validator.validate(plan).ok is False
