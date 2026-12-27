"""Universal SubjectRecognitionEngine (strictly deterministic, zero AI).

Automatically detects the subject, topic, concept, objects, equations, and
scene handler across 11 expandable educational subjects.
"""

from __future__ import annotations

import re

from engine.chemistry.registries import REACTION_REGISTRY, find_element_in_prompt
from engine.subjects.models import SubjectId, UniversalPlan

SUPPORTED_SUBJECTS_SUMMARY = (
    "Mathematics, Physics, Chemistry, Biology, Computer Science, "
    "Electronics, Engineering, Environmental Science, Geography, Astronomy, General Science"
)

SUBJECT_TAXONOMY: dict[SubjectId, tuple[str, ...]] = {
    "mathematics": ("addition", "subtraction", "multiplication", "division", "fraction", "fractions", "matrix", "matrices", "graph", "chart", "algebra", "geometry", "area", "perimeter", "statistics", "probability", "pythagorean", "equation"),
    "physics": ("newton", "rocket", "thrust", "force", "gravity", "speed", "velocity", "acceleration", "circuit", "electric", "electricity", "voltage", "current", "resistance", "ohm", "magnet", "magnetism", "optics", "lens", "mirror", "wave", "waves", "motion"),
    "chemistry": ("atom", "atomic", "electron", "proton", "neutron", "molecule", "molecules", "water molecule", "h2o", "co2", "ch4", "nh3", "bond", "bonding", "ionic", "covalent", "reaction", "chemical", "acid", "base", "ph", "periodic table", "beaker", "flask"),
    "biology": ("cell", "organelle", "nucleus", "mitochondria", "dna", "photosynthesis", "heart", "blood", "circulatory", "lungs", "brain", "digestive", "plant", "roots", "leaf", "chloroplast", "oxygen", "glucose"),
    "computer_science": ("binary", "cpu", "processor", "ram", "memory", "computer", "algorithm", "sorting", "flowchart", "logic gate", "and gate", "or gate", "network", "internet", "input", "output", "fetch", "decode", "execute"),
    "electronics": ("resistor", "capacitor", "transistor", "diode", "led", "microcontroller", "breadboard", "pcb", "voltage divider"),
    "engineering": ("bridge", "beam", "gear", "pulley", "lever", "torque", "hydraulic", "engine", "turbine"),
    "environmental_science": ("ecosystem", "pollution", "climate", "renewable", "solar panel", "recycling", "carbon footprint"),
    "geography": ("water cycle", "evaporation", "condensation", "precipitation", "river", "mountain", "continent", "ocean", "weather"),
    "astronomy": ("solar system", "planet", "planets", "orbit", "earth", "moon", "sun", "galaxy", "star", "eclipse"),
    "general_science": ("experiment", "matter", "solid", "liquid", "gas", "energy", "heat", "temperature"),
}

GIBBERISH_RE = re.compile(r"^(?:[a-z]{1,2}|asdf+|qwerty|zxcv|test\d*|lorem ipsum|flurb.*|quux.*)$", re.IGNORECASE)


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
        lower = re.sub(r"\s+", " ", raw).lower().strip()
        tokens = re.findall(r"[a-z0-9]+", lower)

        if not tokens or (len(tokens) == 1 and GIBBERISH_RE.match(tokens[0])):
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

        if (_has(lower, "water") and _has(lower, "molecule", "molecules", "formed", "formation", "h2o", "hydrogen", "oxygen")) or _has(lower, "2h2", "h2o"):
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

        if _has(lower, "atom", "atomic", "atomic structure", "bohr", "proton", "protons", "neutron", "neutrons"):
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

        # ---- PHYSICS ----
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

        # ---- Honest rejection for unsupported/ambiguous prompts ----
        scores = _score_subjects(lower)
        detected = max(scores, key=lambda k: scores[k]) if scores else "unknown"
        return UniversalPlan(
            supported=False,
            subject=detected,
            concept="unsupported",
            scene_kind="unsupported",
            title="Topic Not Yet Supported",
            raw_prompt=raw,
            unsupported_reason=(
                f"Detected subject '{detected}', but no verified visual demonstration template matches "
                f"'{raw[:80]}' yet. Try topics like addition with apples, Newton's third law with a rocket, "
                "electric circuit, atom structure, water molecule formation (2H₂ + O₂ → 2H₂O), "
                "ionic/covalent bonding, photosynthesis, human heart, binary addition, car speed graph, "
                "water cycle, or CPU architecture."
            ),
        )
