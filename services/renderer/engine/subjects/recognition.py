"""Universal SubjectRecognitionEngine (strictly deterministic, zero AI).

Automatically detects the subject, topic, concept, objects, equations, and
scene handler across 11 expandable educational subjects.
"""

from __future__ import annotations

import re

from engine.analyzer.script_parser import strip_prompt_boilerplate
from engine.chemistry.registries import REACTION_REGISTRY, find_element_in_prompt
from engine.subjects.models import SubjectId, UniversalPlan

SUPPORTED_SUBJECTS_SUMMARY = (
    "Mathematics, Physics, Chemistry, Biology, Computer Science, "
    "Electronics, Engineering, Environmental Science, Geography, Astronomy, General Science"
)

SUBJECT_TAXONOMY: dict[SubjectId, tuple[str, ...]] = {
    "mathematics": (
        "mathematics", "math", "maths", "addition", "subtraction", "multiplication",
        "division", "fraction", "fractions", "matrix", "matrices", "graph", "chart",
        "algebra", "geometry", "area", "perimeter", "statistics", "probability",
        "pythagorean", "equation", "equations", "calculus", "derivative", "derivatives",
        "integral", "integrals", "trigonometry", "trigonometric", "polynomial",
        "quadratic", "linear", "logarithm", "limit", "limits", "differential",
        "vector", "vectors", "theorem", "proof", "function", "functions", "eigenvalue",
        "eigenvalues", "sine", "cosine", "tangent", "arithmetic", "number theory",
    ),
    "physics": (
        "physics", "newton", "rocket", "thrust", "force", "forces", "gravity", "speed",
        "velocity", "acceleration", "circuit", "electric", "electricity", "voltage",
        "current", "resistance", "ohm", "magnet", "magnetism", "magnetic", "optics",
        "lens", "mirror", "refraction", "snell", "wave", "waves", "sound wave",
        "wavelength", "frequency", "amplitude", "projectile", "trajectory", "pendulum",
        "kinetic energy", "potential energy", "energy", "momentum", "impulse", "work",
        "power", "friction", "pressure", "buoyancy", "density", "torque", "angular",
        "kinematics", "mechanics", "thermodynamics", "entropy", "electromagnetism",
        "electromagnetic", "quantum", "chromodynamics", "relativity", "coulomb",
        "doppler", "melting", "melt", "ice", "heat", "thermometer", "phase change",
        "motion", "field", "charge",
    ),
    "chemistry": (
        "chemistry", "atom", "atomic", "electron", "proton", "neutron", "molecule",
        "molecules", "water molecule", "h2o", "co2", "ch4", "nh3", "bond", "bonding",
        "ionic", "covalent", "reaction", "chemical", "acid", "acids", "base", "bases",
        "ph", "ph scale", "neutralization", "litmus", "periodic table", "periodic trends",
        "electronegativity", "atomic radius", "stoichiometry", "balance equation",
        "combustion", "exothermic", "endothermic", "states of matter", "solid", "liquid",
        "gas", "beaker", "flask", "molarity", "mole", "oxidation", "reduction",
    ),
    "biology": (
        "biology", "cell", "organelle", "nucleus", "mitochondria", "dna", "rna",
        "photosynthesis", "heart", "blood", "circulatory", "lungs", "brain", "digestive",
        "plant", "roots", "leaf", "chloroplast", "oxygen", "glucose", "mitosis",
        "meiosis", "genetics", "evolution", "enzyme", "neuron", "protein",
    ),
    "computer_science": (
        "computer science", "binary", "cpu", "processor", "ram", "memory", "computer",
        "algorithm", "sorting", "flowchart", "logic gate", "and gate", "or gate",
        "network", "internet", "input", "output", "fetch", "decode", "execute",
        "recursion", "graph theory", "data structure", "hash table", "tree", "stack", "queue",
    ),
    "electronics": ("electronics", "resistor", "capacitor", "transistor", "diode", "led", "microcontroller", "breadboard", "pcb", "voltage divider"),
    "engineering": ("engineering", "bridge", "beam", "gear", "pulley", "lever", "torque", "hydraulic", "engine", "turbine"),
    "environmental_science": ("environmental science", "ecosystem", "pollution", "climate", "renewable", "solar panel", "recycling", "carbon footprint"),
    "geography": ("geography", "water cycle", "evaporation", "condensation", "precipitation", "river", "mountain", "continent", "ocean", "weather"),
    "astronomy": ("astronomy", "solar system", "planet", "planets", "orbit", "earth", "moon", "sun", "galaxy", "star", "eclipse", "black hole"),
    "general_science": ("science", "experiment", "matter", "solid", "liquid", "gas", "energy", "heat", "temperature"),
}

GIBBERISH_RE = re.compile(
    r"^(?:asdf[a-z]*|qwert[a-z]*|zxcv[a-z]*|hjkl[a-z]*|qazwsx[a-z]*|test\d*|lorem ipsum|flurb.*|quux.*|([a-z])\1{2,})$",
    re.IGNORECASE,
)
_KNOWN_MATH_SYMBOLS = set("πΔθλμσφψωΩ∫∑√∂∞αβγ")


def _is_gibberish_prompt(raw: str, tokens: list[str]) -> bool:
    """Return True only for empty, punctuation-only, or obvious keyboard-mash prompts."""
    if any(ch in _KNOWN_MATH_SYMBOLS for ch in raw):
        return False
    if not tokens:
        return True
    if len(tokens) == 1:
        tok = tokens[0]
        if GIBBERISH_RE.match(tok):
            return True
        # Reject repeated 2-char keyboard spam like "ababab" or "xzxzxz"
        if len(tok) >= 6 and len(tok) % 2 == 0 and tok == tok[:2] * (len(tok) // 2):
            return True
        # Reject long vowel-less lowercase keyboard mash unless uppercase acronym (e.g. DNA/CPU/HTTP)
        if (
            len(tok) >= 6
            and tok.isalpha()
            and not raw.strip().isupper()
            and not re.search(r"[aeiouy]", tok, re.IGNORECASE)
        ):
            return True
    return False

_EQ_OP_RE = re.compile(r"\s*(?:=|≈|≤|≥|→|∝)\s*")
_PROSE_STOP_WORDS = frozenset({
    "a", "an", "the", "and", "or", "but", "with", "where", "when", "while",
    "from", "for", "of", "to", "in", "on", "at", "by", "as", "is", "are",
    "was", "were", "using", "show", "explain", "describe", "formula", "equation",
    "topic", "example", "like", "such", "that", "this", "then", "also",
    "calculus", "derivative", "derivatives", "integral", "integrals", "physics",
    "mathematics", "math", "algebra", "geometry", "chemistry", "biology",
})
_MATH_TERM_CHARS = r"[A-Za-z0-9ΔθλμφπσωΩ∫∑√∂()_^\-+′'²³⁴₀₁₂₃₄*/×·÷.]"
_EQ_CHUNK_RE = re.compile(
    rf"({_MATH_TERM_CHARS}+(?:[ \t]+[+\-*/×·÷][ \t]+{_MATH_TERM_CHARS}+)*"
    rf"[ \t]*(?:=|≈|≤|≥|→|∝)[ \t]*"
    rf"{_MATH_TERM_CHARS}+(?:[ \t]+[+\-*/×·÷][ \t]+{_MATH_TERM_CHARS}+)*)"
)
_LEADING_FILLER_RE = re.compile(
    r"^(?:explain|describe|show|teach\s+me|what\s+is|what\s+are|how\s+does|how\s+do|why\s+does|why\s+do|"
    r"create|make|generate|animate|visualize|illustrate)\s+(?:a\s+|an\s+|the\s+)?(?:video\s+(?:about|on|for)\s+)?",
    re.IGNORECASE,
)


def _extract_equations(text: str, limit: int = 4) -> list[str]:
    """Extract readable plain-text / Unicode equations & formulas (no LaTeX required)."""
    found: list[str] = []
    seen: set[str] = set()
    for m in _EQ_CHUNK_RE.finditer(text):
        eq = re.sub(r"\s+", " ", m.group(1)).strip(" .,;:!?\"'")
        if not eq or len(eq) < 3 or len(eq) > 52:
            continue
        parts = _EQ_OP_RE.split(eq, maxsplit=1)
        if len(parts) != 2:
            continue
        lhs, rhs = parts[0].strip(), parts[1].strip()
        if not lhs or not rhs:
            continue
        if lhs.lower() in _PROSE_STOP_WORDS or rhs.lower() in _PROSE_STOP_WORDS:
            continue
        # Convert simple ASCII superscripts for nicer Manim Text rendering
        pretty = (
            eq.replace("^2", "²")
            .replace("^3", "³")
            .replace("^4", "⁴")
            .replace("*", "·")
        )
        key = pretty.lower().replace(" ", "")
        if key not in seen:
            seen.add(key)
            found.append(pretty)
            if len(found) >= limit:
                break
    return found


def _extract_key_points(cleaned: str, limit: int = 4) -> list[str]:
    """Extract up to `limit` short ordered concept phrases for visual storyboard cards."""
    if not cleaned:
        return []
    raw_parts = [p.strip() for p in re.split(r"[\n;]+|(?<=[.!?])\s+", cleaned) if p.strip()]
    points: list[str] = []
    for part in raw_parts:
        s = re.sub(r"^[#\-•*\d.)\s]+", "", part).strip()
        s = _LEADING_FILLER_RE.sub("", s).strip(" .:")
        if len(s) < 4:
            continue
        words = s.split()
        if len(words) > 6:
            s = " ".join(words[:6]).rstrip(",;:")
        if len(s) > 42:
            s = s[:41].rstrip() + "…"
        points.append(s)
        if len(points) >= limit:
            break
    return points


def _derive_clean_title(
    cleaned: str,
    subject: SubjectId,
    explicit_topic: str | None,
    pure_boilerplate: bool,
) -> str:
    if explicit_topic:
        t = explicit_topic.strip().rstrip(".!?")
        return t[:60] if t else "Concept Explainer"
    if not pure_boilerplate and cleaned:
        first_line = next((l.strip() for l in cleaned.splitlines() if l.strip()), cleaned)
        first_line = re.sub(r"^[#\-•*\d.)\s]+", "", first_line).strip()
        first_line = _LEADING_FILLER_RE.sub("", first_line).strip()
        first_line = re.split(r"[.!?]", first_line)[0].strip()
        words = first_line.split()
        if len(words) > 8:
            first_line = " ".join(words[:8])
        if len(first_line) > 58:
            first_line = first_line[:57].rstrip() + "…"
        if first_line:
            return first_line[:1].upper() + first_line[1:]
    label = subject.replace("_", " ").title() if subject != "unknown" else "Educational"
    return f"{label} Topic Overview"


def _has(lower: str, *terms: str) -> bool:
    for t in terms:
        if re.search(rf"\b{re.escape(t)}\b", lower):
            return True
    return False


def _score_subjects(lower: str) -> dict[SubjectId, int]:
    scores: dict[SubjectId, int] = {}
    for subj, kws in SUBJECT_TAXONOMY.items():
        score = sum(2 if " " in kw else 1 for kw in kws if _has(lower, kw))
        if score > 0:
            scores[subj] = score
    return scores


class SubjectRecognitionEngine:
    """Routes any natural-language prompt through one unified deterministic pipeline."""

    def recognize(self, prompt: str) -> UniversalPlan:
        raw = prompt.strip()
        cleaned, explicit_topic, had_boilerplate = strip_prompt_boilerplate(raw)
        match_source = cleaned if (had_boilerplate and cleaned) else raw
        lower_raw = re.sub(r"\s+", " ", raw).lower().strip()
        lower = re.sub(r"\s+", " ", match_source).lower().strip()
        tokens = re.findall(r"[a-z0-9]+", lower_raw)

        if _is_gibberish_prompt(raw, tokens):
            return UniversalPlan(
                supported=False,
                subject="unknown",
                concept="unsupported",
                scene_kind="unsupported",
                title="Unsupported Prompt",
                raw_prompt=raw,
                unsupported_reason=(
                    f"Could not identify an educational topic from '{raw[:60]}'. "
                    f"Supported subjects: {SUPPORTED_SUBJECTS_SUMMARY}."
                ),
            )

        # ---- CHEMISTRY ----
        if _has(lower, "ionic", "covalent") and _has(lower, "bond", "bonding", "bonds", "electron", "transfer", "share", "sharing"):
            return UniversalPlan(
                supported=True,
                subject="chemistry",
                concept="chemical_bonding",
                scene_kind="chem_chemical_bonding",
                title="Ionic & Covalent Bonding",
                raw_prompt=raw,
                objects=["Na", "Cl", "H", "O", "electron"],
                relationships=["electron_transfers_from_Na_to_Cl", "electrons_shared_between_H_and_H"],
                equations=["Na + Cl → Na⁺Cl⁻", "H + H → H₂"],
                simplified_note="Simplified 2D valence electron model (not to nuclear scale).",
                metadata={"reaction_id": "nacl_synthesis", "bonds": ["ionic_nacl", "covalent_h2"]},
            )

        is_phase_change_prompt = _has(
            lower,
            "melt",
            "melting",
            "ice",
            "freeze",
            "freezing",
            "boil",
            "boiling",
            "evaporation",
            "condensation",
            "thermometer",
            "phase change",
        )
        explicit_water_synthesis = _has(lower, "hydrogen", "oxygen", "2h2", "formation", "formed", "synthesis", "reaction")
        if (
            (_has(lower, "water") and _has(lower, "molecule", "molecules", "formed", "formation", "h2o", "hydrogen", "oxygen"))
            or _has(lower, "2h2", "h2o")
        ) and (not is_phase_change_prompt or explicit_water_synthesis):
            rxn = REACTION_REGISTRY["water_formation"]
            return UniversalPlan(
                supported=True,
                subject="chemistry",
                concept="water_formation",
                scene_kind="chem_water_formation",
                title="Formation of Water Molecules (H₂O)",
                raw_prompt=raw,
                objects=["H2", "O2", "H2O"],
                relationships=["reactants_rearrange_to_products", "atoms_conserved"],
                equations=[rxn.equation],
                simplified_note="2D molecular model showing bent 104.5° geometry (not to scale).",
                metadata={"reaction_id": "water_formation"},
            )

        if _has(lower, "atom", "atomic", "atomic structure", "bohr", "proton", "protons", "neutron", "neutrons") and not _has(lower, "periodic table", "periodic trends", "atomic radius", "electronegativity"):
            el = find_element_in_prompt(lower, default="C")
            return UniversalPlan(
                supported=True,
                subject="chemistry",
                concept="atomic_structure",
                scene_kind="chem_atomic_structure",
                title=f"Structure of a {el.name} Atom ({el.symbol})",
                raw_prompt=raw,
                objects=["nucleus", "proton", "neutron", "electron", "shell"],
                relationships=["electrons_in_shells_around_nucleus"],
                equations=[f"Z = {el.atomic_number} (protons), A = {el.mass_number}, N = {el.neutrons}"],
                simplified_note="Simplified Bohr shell diagram (not quantum orbitals, not to scale).",
                metadata={"element_symbol": el.symbol},
            )

        # ---- BIOLOGY ----
        if _has(lower, "photosynthesis", "chloroplast", "chlorophyll"):
            rxn = REACTION_REGISTRY["photosynthesis"]
            return UniversalPlan(
                supported=True,
                subject="biology",
                concept="photosynthesis",
                scene_kind="bio_photosynthesis",
                title="How Photosynthesis Works",
                raw_prompt=raw,
                objects=["sun", "plant", "roots", "leaf", "CO2", "H2O", "O2", "glucose"],
                relationships=["sunlight_hits_leaf", "water_absorbed_by_roots", "co2_enters_leaf", "oxygen_released"],
                equations=[rxn.equation],
                simplified_note="Simplified overall equation; real photosynthesis occurs in light & Calvin cycle stages.",
                metadata={"reaction_id": "photosynthesis"},
            )

        if _has(lower, "heart", "circulatory", "pumps blood", "blood flow", "ventricle", "atrium"):
            return UniversalPlan(
                supported=True,
                subject="biology",
                concept="human_heart",
                scene_kind="bio_human_heart",
                title="How the Human Heart Pumps Blood",
                raw_prompt=raw,
                objects=["heart", "RA", "RV", "LA", "LV", "lungs", "body", "blood"],
                relationships=["body_to_RA_to_RV_to_lungs", "lungs_to_LA_to_LV_to_body"],
                equations=["Deoxygenated → Lungs → Oxygenated → Body"],
                simplified_note="Simplified 4-chamber circulation diagram (conventional blue/red blood coding).",
                metadata={"chambers": ["RA", "RV", "LA", "LV"]},
            )

        # ---- COMPUTER SCIENCE ----
        if _has(lower, "binary") and _has(lower, "addition", "add", "sum", "plus", "arithmetic"):
            # Extract optional binary operands (e.g., 1011 + 0110)
            m = re.search(r"\b([01]{2,6})\s*(?:\+|plus|and)\s*([01]{2,6})\b", lower)
            a_bin, b_bin = (m.group(1), m.group(2)) if m else ("1011", "0110")
            a_val, b_val = int(a_bin, 2), int(b_bin, 2)
            res_bin = bin(a_val + b_val)[2:]
            return UniversalPlan(
                supported=True,
                subject="computer_science",
                concept="binary_addition",
                scene_kind="cs_binary_addition",
                title=f"Binary Addition: {a_bin} + {b_bin}",
                raw_prompt=raw,
                objects=["bit_column", "carry_bit", "sum_bit"],
                relationships=["right_to_left_carry_propagation"],
                equations=[f"{a_bin} + {b_bin} = {res_bin}₂", f"{a_val} + {b_val} = {a_val + b_val}₁₀"],
                metadata={"a_bin": a_bin, "b_bin": b_bin, "result_bin": res_bin, "a_dec": a_val, "b_dec": b_val},
            )

        if _has(lower, "cpu", "processor", "computer processor", "alu", "control unit", "computer architecture"):
            return UniversalPlan(
                supported=True,
                subject="computer_science",
                concept="cpu_architecture",
                scene_kind="cs_cpu_architecture",
                title="How a Computer Processor (CPU) Works",
                raw_prompt=raw,
                objects=["keyboard", "cpu", "control_unit", "alu", "registers", "ram", "monitor"],
                relationships=["input_to_cpu", "cpu_ram_bidirectional", "cpu_to_output"],
                equations=["Fetch → Decode → Execute → Store"],
                simplified_note="Simplified von Neumann architecture diagram.",
            )

        # ---- NEW CHEMISTRY HANDLERS ----
        if _has(lower, "ph", "ph scale", "acid", "acids", "base", "bases", "neutralization", "neutralize", "litmus", "hcl", "naoh"):
            return UniversalPlan(
                supported=True,
                subject="chemistry",
                concept="acids_bases_ph",
                scene_kind="chem_ph_neutralization",
                title="Acids, Bases & the pH Scale",
                raw_prompt=raw,
                objects=["ph_scale", "beaker", "dropper", "HCl", "NaOH", "NaCl", "H2O"],
                relationships=["acid_base_neutralization"],
                equations=["HCl + NaOH → NaCl + H₂O"],
                simplified_note="Universal indicator color bar shows pH 0–14 at 25°C.",
                metadata={"reaction_id": "acid_base_neutralization", "sample_ph": 7.0},
            )

        if _has(lower, "balance equation", "balancing equation", "balancing chemical", "balance chemical", "combustion of methane", "methane combustion", "stoichiometry") or (_has(lower, "ch4", "methane") and _has(lower, "o2", "oxygen", "combustion", "balance")):
            rxn = REACTION_REGISTRY["methane_combustion"]
            return UniversalPlan(
                supported=True,
                subject="chemistry",
                concept="equation_balancing",
                scene_kind="chem_equation_balancing",
                title="Balancing Equations: Methane Combustion",
                raw_prompt=raw,
                objects=["CH4", "O2", "CO2", "H2O"],
                relationships=["reactants_equal_products_atom_counts"],
                equations=[rxn.equation],
                simplified_note="Atom counts conserve mass on both sides of the arrow.",
                metadata={"reaction_id": "methane_combustion"},
            )

        if _has(lower, "periodic table", "periodic trends", "electronegativity", "atomic radius") or (_has(lower, "groups", "periods") and _has(lower, "periodic", "elements")):
            return UniversalPlan(
                supported=True,
                subject="chemistry",
                concept="periodic_trends",
                scene_kind="chem_periodic_trends",
                title="Periodic Trends: Radius & Electronegativity",
                raw_prompt=raw,
                objects=["period_2", "period_3", "trend_arrow"],
                relationships=["radius_decreases_left_to_right", "electronegativity_increases_left_to_right"],
                equations=["Z ↑ across period ⇒ smaller radius, higher EN"],
                simplified_note="Shows main-group Periods 2 & 3 (noble gases excluded from EN).",
            )

        if _has(lower, "exothermic", "endothermic", "types of reactions", "types of chemical reactions", "synthesis reaction", "decomposition reaction", "displacement reaction", "activation energy"):
            return UniversalPlan(
                supported=True,
                subject="chemistry",
                concept="reaction_types",
                scene_kind="chem_reaction_types",
                title="Types of Reactions & Energy Curves",
                raw_prompt=raw,
                objects=["energy_curve", "activation_energy"],
                relationships=["exothermic_releases_heat", "endothermic_absorbs_heat"],
                equations=["ΔH < 0 Exothermic · ΔH > 0 Endothermic"],
                simplified_note="Potential energy profiles are schematic (not to scale).",
                metadata={"exo_dh": -1.0, "endo_dh": 1.0},
            )

        if _has(lower, "states of matter") or (_has(lower, "solid") and _has(lower, "liquid") and _has(lower, "gas")):
            return UniversalPlan(
                supported=True,
                subject="chemistry",
                concept="states_of_matter",
                scene_kind="chem_states_of_matter",
                title="States of Matter: Solid, Liquid & Gas",
                raw_prompt=raw,
                objects=["solid", "liquid", "gas", "particles"],
                relationships=["solid_lt_liquid_lt_gas_kinetic_energy"],
                equations=["Solid → Liquid → Gas (Heat Added)"],
                simplified_note="Schematic particle spacing & motion (not to molecular scale).",
                metadata={"ke_order": ["solid", "liquid", "gas"]},
            )

        # ---- PHYSICS ----
        if _has(lower, "ice", "melt", "melting", "phase change", "melting point", "latent heat") and _has(lower, "heat", "ice", "melt", "melting", "thermometer", "0°c", "liquid", "solid", "phase"):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="phase_change",
                scene_kind="phys_phase_change",
                title="Why Does Ice Melt When We Heat It?",
                raw_prompt=raw,
                objects=["glass", "ice_cube", "heat_arrow", "water_molecules", "thermometer"],
                relationships=["heat_increases_vibration", "temp_constant_at_melting_point"],
                equations=["0°C Melting Point (1 atm) · Heat ≠ Temperature"],
                simplified_note="Pure ice & water remain near 0°C at 1 atm until fully melted.",
                metadata={"melting_point_c": 0.0, "step_mode": "full"},
            )

        if _has(lower, "newton") and (_has(lower, "second", "2nd", "f=ma", "f = ma", "f = m", "mass", "acceleration")):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="newtons_second_law",
                scene_kind="phys_newtons_second_law",
                title="Newton's Second Law: F = m × a",
                raw_prompt=raw,
                objects=["box_light", "box_heavy", "force_arrow"],
                relationships=["inverse_mass_acceleration"],
                equations=["F = m × a", "a = F / m"],
                simplified_note="Simplified frictionless horizontal surface.",
                metadata={
                    "force_n": 12.0,
                    "mass_light_kg": 2.0,
                    "accel_light_ms2": 6.0,
                    "mass_heavy_kg": 6.0,
                    "accel_heavy_ms2": 2.0,
                },
            )

        if _has(lower, "projectile", "parabolic trajectory", "launch angle", "trajectory"):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="projectile_motion",
                scene_kind="phys_projectile_motion",
                title="Projectile Motion: Parabolic Trajectory",
                raw_prompt=raw,
                objects=["ball", "trajectory", "vx_arrow", "vy_arrow"],
                relationships=["constant_vx_gravity_vy"],
                equations=["R = v₀² sin(2θ) / g"],
                simplified_note="Air resistance neglected; uniform gravity g ≈ 9.8 m/s².",
                metadata={"v0_ms": 20.0, "angle_deg": 45.0, "gravity_ms2": 9.8},
            )

        if _has(lower, "wave", "waves", "wavelength", "sound wave", "transverse", "longitudinal", "amplitude") and not _has(lower, "water cycle"):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="waves_sound",
                scene_kind="phys_waves_sound",
                title="Waves & Sound: v = f × λ",
                raw_prompt=raw,
                objects=["transverse_wave", "longitudinal_dots", "wavelength_arrow"],
                relationships=["speed_equals_freq_times_wavelength"],
                equations=["v = f × λ"],
                simplified_note="Schematic sine wave and longitudinal compression model.",
                metadata={"frequency_hz": 2.0, "wavelength_m": 1.5, "speed_ms": 3.0},
            )

        if _has(lower, "optics", "refraction", "snell", "snell's law", "convex lens", "concave lens", "ray diagram", "focal point"):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="optics_refraction",
                scene_kind="phys_optics_refraction",
                title="Refraction (Snell's Law) & Convex Lens",
                raw_prompt=raw,
                objects=["glass_block", "normal_line", "light_ray", "convex_lens"],
                relationships=["bends_toward_normal", "parallel_rays_converge_to_F"],
                equations=["n₁ sin θ₁ = n₂ sin θ₂"],
                simplified_note="Thin-lens paraxial approximation.",
                metadata={"n1": 1.0, "n2": 1.5, "theta1_deg": 45.0},
            )

        if _has(lower, "pendulum") or (_has(lower, "kinetic", "potential") and _has(lower, "energy", "conservation")):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="energy_pendulum",
                scene_kind="phys_energy_pendulum",
                title="Conservation of Energy: Pendulum",
                raw_prompt=raw,
                objects=["pendulum", "pe_bar", "ke_bar"],
                relationships=["pe_plus_ke_constant"],
                equations=["PE + KE = Total Energy"],
                simplified_note="Frictionless ideal pendulum (no air drag).",
                metadata={"total_energy_j": 10.0, "sample_pe_j": 6.0, "sample_ke_j": 4.0},
            )

        if _has(lower, "newton") and (_has(lower, "third", "3rd", "action", "reaction", "rocket")):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="newtons_third_law",
                scene_kind="phys_newtons_third_law",
                title="Newton's Third Law: Rocket Propulsion",
                raw_prompt=raw,
                objects=["rocket", "exhaust_plume", "force_action_vector", "force_reaction_vector"],
                relationships=["exhaust_pushed_down", "rocket_pushed_up_equal_opposite"],
                equations=["F_action = −F_reaction", "Every action has an equal & opposite reaction"],
                metadata={"vectors_opposite": True},
            )

        if _has(lower, "gravity", "gravitational", "free fall", "free-fall") or (_has(lower, "apple") and _has(lower, "fall", "falling", "earth", "newton")):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="gravity",
                scene_kind="phys_gravity",
                title="Gravity: Why Objects Fall Toward Earth",
                raw_prompt=raw,
                objects=["apple", "earth", "force_arrow", "tree", "ball"],
                relationships=["earth_pulls_apple_downward", "gravitational_acceleration_toward_center"],
                equations=["F = m × g", "g ≈ 9.8 m/s²"],
                simplified_note="Air resistance neglected; apple & ball shown larger than Earth scale.",
                metadata={"gravity_m_s2": 9.8, "downward_force": True},
            )

        if _has(lower, "rocket") and _has(lower, "law", "force", "launch", "push", "reaction", "thrust"):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="newtons_third_law",
                scene_kind="phys_newtons_third_law",
                title="Newton's Third Law: Rocket Propulsion",
                raw_prompt=raw,
                objects=["rocket", "exhaust_plume", "force_action_vector", "force_reaction_vector"],
                relationships=["exhaust_pushed_down", "rocket_pushed_up_equal_opposite"],
                equations=["F_action = −F_reaction"],
                metadata={"vectors_opposite": True},
            )

        if _has(lower, "circuit", "electric circuit", "electricity") or (_has(lower, "battery", "bulb") and _has(lower, "switch", "wire", "current", "flow")):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="electric_circuit",
                scene_kind="phys_electric_circuit",
                title="How an Electric Circuit Works",
                raw_prompt=raw,
                objects=["battery", "wire", "switch", "resistor", "bulb", "current_arrows"],
                relationships=["closed_loop_enables_current", "conventional_current_pos_to_neg"],
                equations=["V = I × R (Ohm's Law)"],
                simplified_note="Shows conventional current flow direction (+ to −).",
                metadata={"ohm_voltage": 9, "ohm_resistance": 3, "ohm_current": 3},
            )

        if _has(lower, "car") and _has(lower, "speed", "velocity", "distance", "time", "line graph"):
            return UniversalPlan(
                supported=True,
                subject="physics",
                concept="car_speed_time",
                scene_kind="obj_car_speed_line",
                title="Car Speed Over Time (km/h)",
                raw_prompt=raw,
                objects=["car", "wheels", "road", "line_graph"],
                relationships=["car_moves_on_road", "speed_plotted_against_time"],
                equations=["Speed = Distance ÷ Time"],
            )

        # ---- GEOGRAPHY / EARTH SCIENCE ----
        if _has(lower, "water cycle", "evaporation", "condensation", "precipitation"):
            return UniversalPlan(
                supported=True,
                subject="geography",
                concept="water_cycle",
                scene_kind="geo_water_cycle",
                title="The Water Cycle",
                raw_prompt=raw,
                objects=["sun", "water", "vapor", "cloud", "rain", "river"],
                relationships=["evaporation_up", "condensation_in_cloud", "precipitation_down", "collection_return"],
                equations=["Evaporation → Condensation → Precipitation → Collection"],
                metadata={"stages": ["Evaporation", "Condensation", "Precipitation", "Collection"]},
            )

        # ---- MATHEMATICS (delegating cleanly to bright obj_* builders!) ----
        if _has(lower, "boys", "boy") and _has(lower, "girls", "girl"):
            return UniversalPlan(
                supported=True,
                subject="mathematics",
                concept="comparison_bar_graph",
                scene_kind="obj_boys_girls_bar",
                title="Boys vs Girls Comparison Bar Graph",
                raw_prompt=raw,
                objects=["boy", "girl", "bar_graph"],
                relationships=["count_groups_to_bar_heights"],
                equations=["10 − 6 = 4"],
            )

        if _has(lower, "addition", "add", "plus", "sum") and not _has(lower, "matrix", "matrices", "binary"):
            return UniversalPlan(
                supported=True,
                subject="mathematics",
                concept="addition",
                scene_kind="obj_addition",
                title="Understanding Addition Using Apples",
                raw_prompt=raw,
                objects=["apple"],
                relationships=["combine_groups", "count_total"],
                equations=["2 + 2 = 4"],
            )

        if _has(lower, "subtraction", "subtract", "minus", "remove", "take away") and not _has(lower, "matrix", "matrices"):
            return UniversalPlan(
                supported=True,
                subject="mathematics",
                concept="subtraction",
                scene_kind="obj_subtraction",
                title="Understanding Subtraction",
                raw_prompt=raw,
                objects=["ball"],
                relationships=["remove_from_group", "count_remaining"],
                equations=["5 − 2 = 3"],
            )

        if _has(lower, "multiplication", "multiply", "times", "groups of") and not _has(lower, "matrix", "matrices"):
            return UniversalPlan(
                supported=True,
                subject="mathematics",
                concept="multiplication",
                scene_kind="obj_multiplication",
                title="Understanding Multiplication",
                raw_prompt=raw,
                objects=["basket", "apple"],
                relationships=["equal_groups"],
                equations=["3 × 4 = 12"],
            )

        if _has(lower, "division", "divide", "divided", "share", "sharing"):
            return UniversalPlan(
                supported=True,
                subject="mathematics",
                concept="division",
                scene_kind="obj_division",
                title="Understanding Division by Fair Sharing",
                raw_prompt=raw,
                objects=["chocolate", "child"],
                relationships=["equal_distribution"],
                equations=["12 ÷ 3 = 4"],
            )

        if _has(lower, "pizza") and _has(lower, "fraction", "fractions", "half", "quarter"):
            return UniversalPlan(
                supported=True,
                subject="mathematics",
                concept="fractions",
                scene_kind="obj_pizza_fractions",
                title="Understanding Fractions with Pizza",
                raw_prompt=raw,
                objects=["pizza"],
                relationships=["divide_into_equal_parts"],
                equations=["1/2 = 2/4 = 50%"],
            )

        if _has(lower, "garden") and _has(lower, "area", "perimeter"):
            return UniversalPlan(
                supported=True,
                subject="mathematics",
                concept="area_and_perimeter",
                scene_kind="obj_garden_geometry",
                title="Garden Area & Perimeter",
                raw_prompt=raw,
                objects=["rectangle", "tree"],
                relationships=["perimeter_traces_boundary", "area_fills_interior"],
                equations=["A = L × W", "P = 2(L + W)"],
            )

        # ---- Check if it matches one of the existing fallback concept_scenes cleanly ----
        if _has(lower, "pythagorean", "pythagoras", "hypotenuse", "triangle", "circle", "square", "bounce", "bouncing", "human walking", "walk", "matrix", "matrices", "bar graph", "line graph", "pie chart", "pictograph"):
            scores = _score_subjects(lower)
            best: SubjectId = max(scores, key=lambda k: scores[k]) if scores else "general_science"
            return UniversalPlan(
                supported=True,
                subject=best,
                concept="legacy_concept",
                scene_kind="legacy_concept",
                title=raw[:64].rstrip("."),
                raw_prompt=raw,
            )

        # ---- Universal Zero-AI Explainer fallback for any valid non-gibberish prompt ----
        scores = _score_subjects(lower) or _score_subjects(lower_raw)
        detected: SubjectId = max(scores, key=lambda k: scores[k]) if scores else "general_science"
        cleaned_tokens = re.findall(r"[a-z0-9]+", lower) if had_boilerplate else tokens
        pure_boilerplate = bool(had_boilerplate and len(cleaned_tokens) < 3 and not explicit_topic)

        equations = _extract_equations(match_source if not pure_boilerplate else "")
        key_points = _extract_key_points(cleaned if (had_boilerplate and not pure_boilerplate) else ("" if pure_boilerplate else raw))
        title = _derive_clean_title(cleaned if had_boilerplate else raw, detected, explicit_topic, pure_boilerplate)
        caption = (
            "Add a specific topic or equation for a tailored animation."
            if pure_boilerplate
            else (equations[0] if equations else (key_points[0] if key_points else title))
        )

        return UniversalPlan(
            supported=True,
            subject=detected,
            concept="universal_explainer",
            scene_kind="universal_explainer",
            title=title,
            raw_prompt=raw,
            objects=["equation_card", "concept_node"] if equations else ["concept_node"],
            relationships=["visual_concept_breakdown"],
            equations=equations,
            simplified_note="Generated via Zero-AI universal explainer (Unicode equation cards & visual storyboard).",
            metadata={
                "equations": equations,
                "key_points": key_points,
                "stripped_boilerplate": had_boilerplate,
                "pure_boilerplate": pure_boilerplate,
                "explicit_topic": explicit_topic,
                "caption": caption,
            },
        )
