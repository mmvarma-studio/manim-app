"""AutomaticVisualObjectEngine: deterministic prompt -> object -> action -> VisualPlanIR."""

from __future__ import annotations

import re
from dataclasses import dataclass

from engine.action_registry.mappings import select_compatible_actions
from engine.ir.visual_plan import (
    PlannedVisualSceneIR,
    RelationshipIR,
    SelectedObjectIR,
    SubtitleSegmentIR,
    VisualPlanIR,
)
from engine.object_registry.composer import AutomaticObjectComposer
from engine.object_registry.registry import ObjectMetadata, ObjectRegistry, default_registry
from engine.scene_planner.layout import LayoutEngine
from engine.visual_mapping.environments import select_environment

WORD_NUMBERS: dict[str, int] = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
}

# Concept -> (topic, default_object_ids)
CONCEPT_DEFAULTS: dict[str, tuple[str, list[str]]] = {
    "addition": ("Mathematics", ["apple"]),
    "subtraction": ("Mathematics", ["ball"]),
    "multiplication": ("Mathematics", ["basket", "apple"]),
    "division": ("Mathematics", ["chocolate", "child"]),
    "fractions": ("Mathematics", ["pizza"]),
    "area": ("Mathematics", ["rectangle"]),
    "perimeter": ("Mathematics", ["rectangle"]),
    "bar_graph": ("Data Handling", ["boy", "girl"]),
    "line_graph": ("Data Handling", ["car"]),
    "pie_chart": ("Data Handling", ["apple", "banana", "orange", "mango"]),
    "pictograph": ("Data Handling", ["apple", "banana", "orange"]),
    "probability": ("Mathematics", ["die"]),
    "speed": ("Physics", ["car"]),
    "motion": ("Physics", ["car"]),
    "gravity": ("Physics", ["ball"]),
    "water_cycle": ("Geography", ["sun", "cloud"]),
    "solar_system": ("Science", ["sun", "planet"]),
    "photosynthesis": ("Biology", ["sun", "tree"]),
    "computer_processing": ("Computer Science", ["keyboard", "cpu", "monitor"]),
    "electricity": ("Physics", ["battery", "bulb"]),
    "classroom": ("Education", ["teacher", "student", "desk"]),
    "time": ("Mathematics", ["clock"]),
    "measurement": ("Mathematics", ["ruler", "balance_scale"]),
    "balance": ("Mathematics", ["balance_scale"]),
    "temperature": ("Science", ["thermometer", "beaker"]),
    "magnetism": ("Physics", ["magnet"]),
    "optics": ("Physics", ["prism", "sun"]),
    "mechanics": ("Engineering", ["gear", "pendulum"]),
    "chemistry_lab": ("Chemistry", ["beaker", "thermometer"]),
    "travel": ("Everyday", ["airplane", "train"]),
    "weather": ("Geography", ["sun", "cloud", "umbrella", "water_drop"]),
    "finance": ("Mathematics", ["coin", "basket"]),
    "nature_life": ("Biology", ["flower", "leaf", "bird"]),
    "communication": ("Technology", ["phone", "laptop"]),
    "safety": ("Everyday", ["traffic_light", "car"]),
    "comparison": ("General", ["circle", "square"]),
}

NON_MEANINGFUL_PATTERNS = re.compile(
    r"^(?:asdf[a-z]*|qwert[a-z]*|zxcv[a-z]*|hjkl[a-z]*|test123|flurb.*|quux.*|([a-z])\1{2,})$",
    re.IGNORECASE,
)


def _has_word(lower: str, words: tuple[str, ...]) -> bool:
    return any(re.search(rf"\b{re.escape(w)}\b", lower) for w in words)


def _extract_quantities(lower: str) -> list[int]:
    out: list[int] = []
    for tok in re.findall(
        r"\b(\d{1,2}|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b",
        lower,
    ):
        val = int(tok) if tok.isdigit() else WORD_NUMBERS[tok]
        if 1 <= val <= 24:
            out.append(val)
    return out


def _detect_concept(lower: str) -> str:
    if _has_word(lower, ("thermometer", "temperature", "heat", "boiling", "freezing")):
        return "temperature"
    if _has_word(lower, ("magnet", "magnetic", "magnetism")):
        return "magnetism"
    if _has_word(lower, ("prism", "rainbow", "spectrum", "refraction")):
        return "optics"
    if _has_word(lower, ("gear", "gears", "pendulum", "machine", "engine")):
        return "mechanics"
    if _has_word(lower, ("beaker", "chemistry", "chemical", "experiment", "lab")):
        return "chemistry_lab"
    if _has_word(lower, ("clock", "time", "hour", "minute", "schedule")):
        return "time"
    if _has_word(lower, ("balance", "weigh", "weight", "scale", "heavy", "light")):
        return "balance"
    if _has_word(lower, ("ruler", "length", "measure", "measurement")):
        return "measurement"
    if _has_word(lower, ("rocket", "spaceship", "launch", "astronaut")):
        return "solar_system"
    if _has_word(lower, ("airplane", "plane", "flight", "train", "boat", "travel", "journey")):
        return "travel"
    if _has_word(lower, ("weather", "rain", "umbrella", "storm")):
        return "weather"
    if _has_word(lower, ("coin", "money", "price", "cost", "shop", "buy", "sell")):
        return "finance"
    if _has_word(lower, ("flower", "leaf", "bird", "fish", "nature", "animal")):
        return "nature_life"
    if _has_word(lower, ("traffic light", "stoplight", "signal", "safety")):
        return "safety"
    if _has_word(lower, ("phone", "laptop", "message", "email", "internet")):
        return "communication"
    if _has_word(lower, ("water cycle", "evaporation", "condensation")):
        return "water_cycle"
    if _has_word(lower, ("solar system", "orbit", "planets", "planet")):
        return "solar_system"
    if _has_word(lower, ("photosynthesis",)):
        return "photosynthesis"
    if _has_word(lower, ("computer", "cpu", "keyboard", "monitor")):
        return "computer_processing"
    if _has_word(lower, ("electricity", "circuit", "battery", "bulb")):
        return "electricity"
    if _has_word(lower, ("probability", "dice", "die", "coin")):
        return "probability"
    if _has_word(lower, ("bar graph", "bar chart")):
        return "bar_graph"
    if _has_word(lower, ("line graph", "line chart")):
        return "line_graph"
    if _has_word(lower, ("pie chart",)):
        return "pie_chart"
    if _has_word(lower, ("pictograph",)):
        return "pictograph"
    if _has_word(lower, ("fraction", "fractions", "one-half", "half", "quarter")):
        return "fractions"
    if _has_word(lower, ("division", "divide", "divided", "share", "shared", "sharing")):
        return "division"
    if _has_word(lower, ("multiplication", "multiply", "times")):
        return "multiplication"
    if _has_word(lower, ("subtraction", "subtract", "minus", "take away", "remove")):
        return "subtraction"
    if _has_word(lower, ("addition", "add", "plus", "combine", "sum")):
        return "addition"
    if _has_word(lower, ("gravity", "falling", "falls", "drop")):
        return "gravity"
    if _has_word(lower, ("area",)):
        return "area"
    if _has_word(lower, ("perimeter",)):
        return "perimeter"
    if _has_word(lower, ("speed",)):
        return "speed"
    if _has_word(lower, ("classroom",)) or (_has_word(lower, ("teacher",)) and _has_word(lower, ("student", "students"))):
        return "classroom"
    if _has_word(lower, ("move", "moves", "moving", "drive", "driving")):
        return "motion"
    if _has_word(lower, ("compare", "comparison", "versus", "vs")):
        return "comparison"
    return "general"


@dataclass
class ScoredCandidate:
    meta: ObjectMetadata
    source: str
    score: int
    reasons: list[str]
    quantity: int = 1


class AutomaticVisualObjectEngine:
    """Deterministic prompt understanding -> object scoring -> composer -> layout -> VisualPlanIR."""

    def __init__(self, registry: ObjectRegistry | None = None) -> None:
        self.registry = registry or default_registry
        self.composer = AutomaticObjectComposer(self.registry)
        self.layout = LayoutEngine()

    def _find_explicit_objects(self, lower: str) -> list[ScoredCandidate]:
        found: dict[str, ScoredCandidate] = {}
        tokens = re.findall(r"[a-z]+", lower)
        quantities = _extract_quantities(lower)

        for idx, tok in enumerate(tokens):
            meta = self.registry.find_by_synonym(tok)
            if not meta:
                continue
            # Look for quantity immediately preceding token (e.g., "twelve chocolates")
            qty = 1
            if idx > 0 and tokens[idx - 1] in WORD_NUMBERS:
                qty = max(1, min(24, WORD_NUMBERS[tokens[idx - 1]]))
            elif idx > 0 and tokens[idx - 1].isdigit():
                qty = max(1, min(24, int(tokens[idx - 1])))
            elif tok.endswith("s") and quantities and meta.id in {"chocolate", "child", "boy", "girl"}:
                qty = quantities[0]

            if meta.id not in found:
                source = "explicit" if tok == meta.id or tok == f"{meta.id}s" else "synonym"
                score = 100 if source == "explicit" else 70
                if meta.creation_method == "procedural":
                    score += 15
                found[meta.id] = ScoredCandidate(
                    meta=meta,
                    source=source,
                    score=score,
                    reasons=[f"Mentioned in prompt as '{tok}'", f"Registered ({meta.creation_method})"],
                    quantity=qty,
                )

        # Also attempt composing missing explicit nouns from known blueprints (e.g., truck, train, garden)
        for tok in tokens:
            if tok in found or self.registry.find_by_synonym(tok):
                continue
            comp = self.composer.compose(tok)
            if comp.ok and comp.object_meta and comp.object_meta.id not in found:
                m = comp.object_meta
                found[m.id] = ScoredCandidate(
                    meta=m,
                    source="composed",
                    score=85,
                    reasons=[f"Composed automatically for '{tok}'", comp.reason],
                    quantity=1,
                )

        return list(found.values())

    def plan(self, prompt: str) -> VisualPlanIR:
        raw = prompt.strip()
        lower = raw.lower()
        words = re.findall(r"[a-z0-9]+", lower)

        if not words or (len(words) == 1 and NON_MEANINGFUL_PATTERNS.match(words[0])):
            return VisualPlanIR(
                supported=False,
                unsupported_reason="Prompt is empty or too ambiguous to select meaningful educational objects.",
                prompt=raw,
                topic="Unknown",
                concept="unsupported",
                warnings=["Please describe a concept, object, or comparison (e.g. 'Explain addition using bananas')."],
            )

        concept = _detect_concept(lower)
        topic, default_ids = CONCEPT_DEFAULTS.get(concept, ("General", []))
        explicit_words = set(words)

        # 1. Score explicit objects mentioned by user (highest priority!)
        candidates = self._find_explicit_objects(lower)
        selected_ids = {c.meta.id for c in candidates}

        # 2. Fill missing concept-required objects (e.g., addition without explicit object -> apple)
        if not candidates or concept in {"bar_graph", "classroom", "computer_processing", "water_cycle", "solar_system", "division"}:
            for def_id in default_ids:
                if def_id in selected_ids:
                    continue
                meta = self.registry.find_exact(def_id)
                if meta:
                    candidates.append(
                        ScoredCandidate(
                            meta=meta,
                            source="concept_default",
                            score=40 + (15 if meta.creation_method == "procedural" else 8),
                            reasons=[f"Selected automatically for concept '{concept}'"],
                            quantity=1,
                        )
                    )
                    selected_ids.add(def_id)

        # 3. Special quantity extraction for well-known division/comparison phrasing
        quantities = _extract_quantities(lower)
        if concept == "division" and len(quantities) >= 2:
            for c in candidates:
                if c.meta.id == "chocolate":
                    c.quantity = quantities[0]
                elif c.meta.id == "child":
                    c.quantity = quantities[1]
        if concept == "bar_graph" and len(quantities) >= 2:
            boys_m = re.search(r"(\d+|ten|six|five|eight)\s+boys?", lower)
            girls_m = re.search(r"(\d+|ten|six|five|eight)\s+girls?", lower)
            for c in candidates:
                if c.meta.id == "boy" and boys_m:
                    val = boys_m.group(1)
                    c.quantity = int(val) if val.isdigit() else WORD_NUMBERS.get(val, 10)
                if c.meta.id == "girl" and girls_m:
                    val = girls_m.group(1)
                    c.quantity = int(val) if val.isdigit() else WORD_NUMBERS.get(val, 6)

        # 4. Select Environment
        env = select_environment(concept, explicit_words)

        # 5. If still zero meaningful objects, return honest unsupported response
        if not candidates:
            return VisualPlanIR(
                supported=False,
                unsupported_reason=f"Could not map '{raw[:80]}' to any reliable visual object or concept.",
                prompt=raw,
                topic=topic,
                concept=concept,
                environment=env.id,
                warnings=["Try naming an object or educational topic such as addition, gravity, bicycle, solar system, or bar graph."],
            )

        # 6. Rank candidates & compute non-overlapping positions via LayoutEngine
        candidates.sort(key=lambda c: c.score, reverse=True)
        selected_ir: list[SelectedObjectIR] = []

        if len(candidates) == 2 and all(c.quantity == 1 for c in candidates):
            pair_pos = self.layout.place_pair()
            for cand, pos in zip(candidates, pair_pos):
                actions = select_compatible_actions(cand.meta.available_actions, concept)
                selected_ir.append(
                    SelectedObjectIR(
                        id=cand.meta.id,
                        type=cand.meta.id,
                        category=cand.meta.category,
                        quantity=cand.quantity,
                        color=cand.meta.default_color,
                        source=cand.source,  # type: ignore[arg-type]
                        score=cand.score,
                        reasons=cand.reasons,
                        available_actions=actions,
                        positions=[pos],
                    )
                )
        else:
            row_positions = self.layout.place_row(len(candidates))
            for cand, base_pos in zip(candidates, row_positions):
                actions = select_compatible_actions(cand.meta.available_actions, concept)
                if cand.quantity > 1:
                    positions = self.layout.place_grid(
                        min(cand.quantity, 12),
                        center=(base_pos[0], 0.15),
                        max_cols=4,
                    )
                else:
                    positions = [base_pos]
                selected_ir.append(
                    SelectedObjectIR(
                        id=cand.meta.id,
                        type=cand.meta.id,
                        category=cand.meta.category,
                        quantity=cand.quantity,
                        color=cand.meta.default_color,
                        source=cand.source,  # type: ignore[arg-type]
                        score=cand.score,
                        reasons=cand.reasons,
                        available_actions=actions,
                        positions=positions,
                    )
                )

        # 7. Infer semantic relationships
        relationships: list[RelationshipIR] = []
        ids_present = [o.id for o in selected_ir]
        if concept == "division" and "chocolate" in ids_present and "child" in ids_present:
            relationships.append(
                RelationshipIR(
                    source="chocolate",
                    relation="distributed_among",
                    target="child",
                    description="Chocolates are divided equally among children.",
                )
            )
        if concept == "solar_system" and "sun" in ids_present and "planet" in ids_present:
            relationships.append(
                RelationshipIR(source="planet", relation="orbits", target="sun", description="Planets orbit around the Sun.")
            )
        if concept == "bar_graph" and "boy" in ids_present and "girl" in ids_present:
            relationships.append(
                RelationshipIR(source="boy", relation="compared_with", target="girl", description="Groups are counted and compared as bars.")
            )
        if concept == "computer_processing" and "keyboard" in ids_present and "cpu" in ids_present:
            relationships.append(
                RelationshipIR(source="keyboard", relation="connected_to", target="cpu", description="Input flows from keyboard to CPU.")
            )
        if concept == "computer_processing" and "cpu" in ids_present and "monitor" in ids_present:
            relationships.append(
                RelationshipIR(source="cpu", relation="connected_to", target="monitor", description="Processed output flows from CPU to monitor.")
            )
        if len(selected_ir) >= 2 and not relationships:
            relationships.append(
                RelationshipIR(
                    source=selected_ir[0].id,
                    relation="beside",
                    target=selected_ir[1].id,
                    description=f"{selected_ir[0].id} and {selected_ir[1].id} appear together for comparison.",
                )
            )

        # 8. Build ordered scene plan with narration & subtitle timing
        obj_names = ", ".join(o.id for o in selected_ir)
        scenes = [
            PlannedVisualSceneIR(
                id="scene_1",
                type="introduce_objects",
                title=f"Introduce {obj_names}",
                objects=[o.id for o in selected_ir],
                actions=["appear"],
                duration_sec=2.5,
                narration=f"Let's understand {concept.replace('_', ' ')} using {obj_names}.",
                subtitles=[SubtitleSegmentIR(start_sec=0.0, end_sec=2.5, text=f"Introducing: {obj_names}")],
            ),
            PlannedVisualSceneIR(
                id="scene_2",
                type=f"demonstrate_{concept}",
                title=f"Demonstrate {concept.replace('_', ' ').title()}",
                objects=[o.id for o in selected_ir],
                actions=selected_ir[0].available_actions,
                duration_sec=4.0,
                narration=f"Watch how {obj_names} demonstrate {concept.replace('_', ' ')}.",
                subtitles=[SubtitleSegmentIR(start_sec=0.0, end_sec=4.0, text=f"Demonstrating {concept.replace('_', ' ')}")],
            ),
            PlannedVisualSceneIR(
                id="scene_3",
                type="summary",
                title="Summary",
                objects=[o.id for o in selected_ir],
                actions=["highlight"],
                duration_sec=2.5,
                narration=f"Summary of {concept.replace('_', ' ')}.",
                subtitles=[SubtitleSegmentIR(start_sec=0.0, end_sec=2.5, text="Key takeaway summarized")],
            ),
        ]

        return VisualPlanIR(
            supported=True,
            prompt=raw,
            topic=topic,
            concept=concept,
            visual_style="2d_cartoon",
            environment=env.id,
            selected_objects=selected_ir,
            relationships=relationships,
            scenes=scenes,
        )
