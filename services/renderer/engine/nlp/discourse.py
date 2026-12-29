"""Deterministic multi-sentence discourse, sequence, quantity & verb-frame analyzer.

Strictly zero-AI: parses the ENTIRE prompt (no truncation), preserving sentence order,
discourse markers, natural-language quantities, action-object roles, stationary
qualifiers, comparisons, vectors, lifecycle stages, and beginning/ending conditions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# Ordered English number words (0..99 + fraction/multiplier helpers)
_EN_ONES: dict[str, int] = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
_EN_TENS: dict[str, int] = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_TE_NUMS: dict[str, int] = {
    "సున్నా": 0, "ఒక": 1, "ఒకటి": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5,
    "ఆరు": 6, "ఏడు": 7, "ఎనిమిది": 8, "తొమ్మిది": 9, "పది": 10,
}

_SEQUENCE_PATTERNS: list[tuple[str, str]] = [
    (r"\b(?:first|initially|at first|begin(?:ning)? by|start(?:ing)? with)\b", "first"),
    (r"\b(?:meanwhile|simultaneously|at the same time|while)\b", "meanwhile"),
    (r"\b(?:after that|afterwards|subsequently|following that)\b", "after_that"),
    (r"\b(?:then|next|second|secondly)\b", "then"),
    (r"\b(?:third|thirdly)\b", "third"),
    (r"\b(?:before)\b", "before"),
    (r"\b(?:after)\b", "after"),
    (r"\b(?:finally|lastly|in the end|in conclusion|ultimately)\b", "finally"),
    (r"\b(?:compare|comparison|versus|\bvs\.?\b)\b", "compare"),
    (r"\b(?:therefore|thus|hence|so that|why)\b", "explain_why"),
    (r"\b(?:show|display|demonstrate|illustrate|visualize|animate)\b", "show"),
    (r"\b(?:explain|describe|teach)\b", "explain"),
]

_ACTION_VERB_PATTERNS: list[tuple[str, str]] = [
    ("orbit_around", r"\b(?:mov(?:e|es|ing)|go(?:es|ing)?|travel(?:s|ing)?|driv(?:e|es|ing)|circl(?:e|es|ing)|orbit(?:s|ing)?|rotat(?:e|es|ing))\s+(?:around|round|about)\b"),
    ("curved_path", r"\b(?:curved path|curve|arc|circular path|loop|bend(?:ing)? path|trajectory)\b"),
    ("fall_toward", r"\b(?:fall(?:s|ing)?|drop(?:s|ping)?|pulled)\s+(?:toward|towards|down|to)\b|\bfree[\s-]fall\b"),
    ("approach", r"\b(?:approach(?:es|ing)?|move(?:s|ing)?\s+toward|towards|head(?:s|ing)?\s+toward)\b"),
    ("collide", r"\b(?:collid(?:e|es|ing)|collision|crash(?:es|ing)?|bump(?:s|ing)?|hit(?:s|ting)?)\b"),
    ("partition_geometry", r"\b(?:divid(?:e|ed|es|ing)|split(?:s|ting)?|cut|partition(?:ed|s|ing)?)\s+(?:the\s+|a\s+)?(?:square|rectangle|shape|circle|figure|area)?\s*(?:into)\s+(?:two|three|four|five|six|2|3|4|5|6)\s+(?:part|parts|region|regions|section|sections|piece|pieces|equal)\b"),
    ("add_group", r"\b(?:add(?:s|ed|ing)?|plus|introduce|put together|combine|combining|join|merge|more)\b"),
    ("subtract_group", r"\b(?:subtract(?:s|ed|ing)?|minus|remove(?:s|d|ing)?|take away|less)\b"),
    ("count", r"\b(?:count(?:s|ed|ing)?|total|how many)\b"),
    ("derive", r"\b(?:deriv(?:e|es|ed|ing|ation)|prov(?:e|es|ed|ing)|proof|expand(?:s|ed|ing)?|simplif(?:y|ies|ied))\b"),
    ("bond", r"\b(?:bond(?:s|ed|ing)?|form(?:s|ed|ing)?\s+(?:a\s+)?(?:water|h2o|molecule|molecules|bond)|shar(?:e|es|ing)\s+electron|covalent|ionic)\b"),
    ("heat_particle", r"\b(?:hot\s+(?:and\s+)?cold\s+water|cold\s+(?:and\s+)?hot\s+water|particle(?:s)?\s+(?:move|movement|motion|speed|vibrat)|kinetic\s+energy\s+of\s+particles|hot\s+water|cold\s+water)\b"),
    ("heat", r"\b(?:heat(?:s|ed|ing)?|warm(?:s|ed|ing)?|hot(?:ter)?|boil(?:s|ed|ing)?)\b"),
    ("cool", r"\b(?:cool(?:s|ed|ing)?|cold(?:er)?|freez(?:e|es|ing)|ice)\b"),
    ("germinate_grow", r"\b(?:germinat(?:e|es|ed|ion|ing)|seed(?:s)?\s+(?:grow|grows|growing|develop|sprout)|sprout(?:s|ed|ing)?|roots?\b.*\bstem\b|\bstem\b.*\bleaves?\b|development of the plant)\b"),
    ("plant_water", r"\b(?:child|kid|boy|girl)\s+.*\b(?:plant|planting|water|watering)\b"),
    ("compare", r"\b(?:compar(?:e|es|ed|ing|ison)|versus|\bvs\.?\b|difference between|more than|less than|higher|lower)\b"),
    ("rotate", r"\b(?:rotat(?:e|es|ed|ing)|spin(?:s|ning)?|turn(?:s|ing)?)\b"),
    ("expand", r"\b(?:expand(?:s|ed|ing)?|grow(?:s|ing)?\s+larger|enlarge)\b"),
    ("contract", r"\b(?:contract(?:s|ed|ing)?|shrink(?:s|ing)?|compress(?:es|ed|ing)?)\b"),
    ("transform", r"\b(?:transform(?:s|ed|ing)?|convert(?:s|ed|ing)?|chang(?:e|es|ing)\s+(?:into|direction))\b"),
    ("increase", r"\b(?:increas(?:e|es|ed|ing)|ris(?:e|es|ing)|faster|speed(?:s|ing)?\s+up)\b"),
    ("decrease", r"\b(?:decreas(?:e|es|ed|ing)|slow(?:s|ed|ing)?\s+down|drop(?:s|ping)?)\b"),
    ("show_vectors", r"\b(?:arrow|arrows|vector|vectors|force arrow|velocity vector|acceleration vector|gravitational attraction)\b"),
    ("animate_chart", r"\b(?:bar chart|bar graph|grouped bar|line graph|line chart|pie chart|histogram|plot|animated chart|chart)\b"),
    ("continue_forward", r"\b(?:continu(?:e|es|ing)\s+forward|move(?:s|ing)?\s+forward|keep(?:s|ing)?\s+moving)\b"),
]

_VECTOR_PATTERNS: list[tuple[str, str]] = [
    ("gravity_force", r"\b(?:gravitational\s+(?:force|attraction)|gravity\s+(?:force|arrow)|force\s+arrow[s]?|weight\s+vector)\b"),
    ("velocity", r"\bvelocity(?:\s+vector[s]?|\s+arrow[s]?)?\b"),
    ("acceleration", r"\bacceleration(?:\s+vector[s]?|\s+arrow[s]?)?\b"),
    ("force", r"\bforce(?:\s+vector[s]?|\s+arrow[s]?)?\b"),
    ("normal", r"\bnormal\s+force\b"),
    ("friction", r"\bfriction(?:\s+force)?\b"),
]

_STATIONARY_RE = re.compile(r"\b(?:stationary|still|fixed|resting|at\s+rest|unmoving)\s+(?:[a-z]+\s+)?([a-z]+)\b", re.IGNORECASE)
_COUNT_ENTITY_RE = re.compile(
    r"\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|"
    r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|\d+)"
    r"(?:[\s-]+(one|two|three|four|five|six|seven|eight|nine))?"
    r"\s+(?:more\s+|additional\s+|extra\s+|new\s+|red\s+|blue\s+|green\s+|yellow\s+|orange\s+|purple\s+|pink\s+|black\s+|white\s+|small\s+|big\s+|large\s+)?"
    r"([a-zA-Z\u0C00-\u0C7F]+)\b",
    re.IGNORECASE,
)

_COUNTABLE_SKIP = frozenset({
    "part", "parts", "region", "regions", "section", "sections", "scene", "scenes",
    "step", "steps", "way", "ways", "reason", "reasons", "time", "times", "dimension",
    "dimensions", "dimensional", "degree", "degrees", "percent", "second", "seconds",
    "minute", "minutes", "hour", "hours", "meter", "meters", "cm", "kg", "classroom",
    "classrooms", "room", "rooms", "group", "groups", "example", "examples", "type",
    "types", "law", "laws", "thing", "things", "answer", "result",
})

_DOMAIN_RULES: dict[str, list[tuple[str, int]]] = {
    "mathematics": [
        ("add", 2), ("addition", 4), ("subtract", 3), ("subtraction", 4), ("multiply", 3),
        ("multiplication", 4), ("divide", 2), ("division", 3), ("fraction", 4), ("count", 2),
        ("counting", 3), ("sum", 2), ("equation", 2), ("formula", 2), ("number line", 4),
        ("matrix", 4), ("matrices", 4), ("apple", 1), ("answer is", 2), ("plus", 2),
    ],
    "algebra": [
        ("(a+b)", 6), ("(a-b)", 6), ("a+b", 4), ("a^2", 4), ("a²", 4), ("2ab", 5),
        ("b^2", 4), ("b²", 4), ("algebra", 5), ("quadratic", 5), ("polynomial", 5),
        ("factor", 3), ("expand", 2), ("derive", 3), ("geometric square", 5),
    ],
    "calculus": [
        ("derivative", 5), ("differentiation", 5), ("integral", 5), ("integration", 5),
        ("limit", 3), ("calculus", 5), ("tangent line", 4), ("riemann", 5),
    ],
    "statistics": [
        ("bar chart", 6), ("bar graph", 6), ("grouped bar", 6), ("line graph", 5),
        ("line chart", 5), ("pie chart", 5), ("histogram", 5), ("compare", 2),
        ("chart", 4), ("graph", 3), ("classroom", 3), ("classrooms", 4), ("mean", 2),
        ("average", 3), ("median", 3), ("probability", 5), ("data", 2),
    ],
    "physics": [
        ("gravity", 6), ("gravitational", 6), ("free fall", 5), ("force arrow", 5),
        ("force arrows", 5), ("fall toward", 4), ("falling towards", 5), ("falling toward", 5),
        ("velocity", 5), ("acceleration", 5), ("vector", 3), ("vectors", 4),
        ("curved path", 6), ("moving around", 5), ("stationary", 4), ("motion", 4),
        ("speed", 3), ("momentum", 5), ("collision", 5), ("pendulum", 5), ("spring", 4),
        ("magnet", 5), ("light ray", 5), ("refraction", 5), ("circuit", 5), ("voltage", 4),
        ("temperature", 5), ("hot and cold", 6), ("particle movement", 6),
        ("particles move", 6), ("thermometer", 5), ("kinetic energy", 5), ("rocket", 4),
        ("newton", 4), ("projectile", 5), ("wave", 3), ("pressure", 3),
    ],
    "chemistry": [
        ("water molecule", 8), ("h2o", 7), ("molecule", 5), ("molecular structure", 7),
        ("hydrogen atom", 7), ("hydrogen atoms", 7), ("oxygen atom", 7), ("oxygen atoms", 7),
        ("carbon atom", 6), ("atom", 4), ("atoms", 4), ("electron", 5), ("proton", 5),
        ("neutron", 5), ("bond", 4), ("bonds", 4), ("covalent", 6), ("ionic", 6),
        ("chemical", 5), ("reaction", 4), ("acid", 4), ("base", 4), ("ph scale", 6),
        ("periodic table", 6), ("stoichiometry", 6), ("co2", 4),
    ],
    "biology": [
        ("seed grows", 7), ("seed", 4), ("germination", 8), ("germinate", 7),
        ("roots", 4), ("stem", 5), ("leaves", 4), ("development of the plant", 7),
        ("grows into a plant", 7), ("photosynthesis", 8), ("chloroplast", 7),
        ("chlorophyll", 6), ("cell", 4), ("organelle", 6), ("dna", 6), ("heart", 5),
        ("blood", 4), ("lungs", 5), ("food chain", 6), ("biology", 5),
    ],
    "engineering": [
        ("gear", 4), ("gears", 4), ("pulley", 5), ("lever", 4), ("bridge", 4),
        ("beam", 4), ("torque", 4), ("hydraulic", 5), ("turbine", 5), ("circuit board", 5),
        ("engineering", 5), ("machine", 3),
    ],
    "computer_science": [
        ("algorithm", 6), ("sorting", 5), ("bubble sort", 6), ("binary tree", 6),
        ("binary addition", 6), ("cpu", 5), ("processor", 5), ("ram", 3), ("hash table", 6),
        ("graph theory", 6), ("network", 3), ("stack", 3), ("queue", 3), ("recursion", 5),
        ("data structure", 6), ("flowchart", 5), ("logic gate", 6), ("computer", 4),
    ],
    "geography": [
        ("water cycle", 7), ("evaporation", 6), ("condensation", 6), ("precipitation", 6),
        ("river", 3), ("mountain", 3), ("continent", 5), ("climate", 4), ("map", 3),
        ("ocean", 3), ("tectonic", 6), ("geography", 5),
    ],
    "economics": [
        ("supply and demand", 8), ("demand curve", 6), ("supply curve", 6),
        ("equilibrium price", 7), ("inflation", 6), ("gdp", 6), ("market", 3),
        ("price", 3), ("profit", 4), ("budget", 4), ("economics", 6), ("economy", 5),
    ],
    "astronomy": [
        ("solar system", 7), ("planet", 4), ("planets", 4), ("orbit", 5), ("galaxy", 6),
        ("eclipse", 6), ("black hole", 6), ("moon", 3), ("astronomy", 5),
    ],
}


@dataclass
class QuantityMention:
    word: str
    value: int
    entity_raw: str
    role: str = "initial"  # initial | added | removed | total | count
    op: str | None = None
    clause_index: int = 0


@dataclass
class DiscourseClause:
    index: int
    text: str
    marker: str | None = None
    parallel: bool = False
    actions: list[str] = field(default_factory=list)
    quantities: list[QuantityMention] = field(default_factory=list)
    vectors: list[str] = field(default_factory=list)
    stationary_objects: list[str] = field(default_factory=list)
    is_explanation: bool = False
    is_summary: bool = False


@dataclass
class MotionSpec:
    kind: str  # "curved_around" | "free_fall" | "collision_1d" | "linear" | "projectile"
    mover: str = "car"
    anchor: str | None = None
    anchor_stationary: bool = False
    show_path: bool = True
    show_velocity: bool = False
    show_acceleration: bool = False
    show_force: bool = False
    continues_forward: bool = False


@dataclass
class ComparisonSpec:
    chart_type: str  # "grouped_bar" | "bar" | "line" | "pie"
    series_labels: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    values_by_series: dict[str, list[float]] = field(default_factory=dict)
    illustrative: bool = False
    explain_comparison: bool = False


@dataclass
class DiscourseAnalysis:
    full_prompt: str
    clauses: list[DiscourseClause] = field(default_factory=list)
    domains: list[str] = field(default_factory=list)
    domain_scores: dict[str, int] = field(default_factory=dict)
    mixed_domains: bool = False
    sequence_markers: list[str] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    quantities: list[QuantityMention] = field(default_factory=list)
    requested_vectors: list[str] = field(default_factory=list)
    stationary_objects: list[str] = field(default_factory=list)
    explanation_goals: list[str] = field(default_factory=list)
    requested_labels: list[str] = field(default_factory=list)
    motion_spec: MotionSpec | None = None
    comparison_spec: ComparisonSpec | None = None
    lifecycle_stages: list[str] = field(default_factory=list)
    begin_condition: str | None = None
    end_condition: str | None = None
    wants_3d: bool = False
    wants_thermal_particles: bool = False
    wants_geometry_partition: int | None = None
    has_water_molecule: bool = False
    has_gravity: bool = False
    has_word_arithmetic: dict[str, Any] | None = None


def parse_number_word(word: str, second: str | None = None) -> int | None:
    """Convert English/Telugu number words or digits to an integer."""
    w = word.strip().lower()
    if w.isdigit():
        return int(w)
    if w in _EN_ONES:
        return _EN_ONES[w]
    if w in _EN_TENS:
        base = _EN_TENS[w]
        if second and second.lower() in _EN_ONES and _EN_ONES[second.lower()] < 10:
            return base + _EN_ONES[second.lower()]
        return base
    if w in _TE_NUMS:
        return _TE_NUMS[w]
    return None


def _singularize(word: str) -> str:
    w = word.lower().strip()
    if len(w) <= 3:
        return w
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith(("oes", "xes", "ches", "shes", "sses")):
        return w[:-2]
    if w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def split_clauses(text: str) -> list[str]:
    """Split full prompt into ordered meaningful sentences/clauses with zero truncation."""
    cleaned = re.sub(r"\r\n?", "\n", text).strip()
    if not cleaned:
        return []
    # Split on sentence punctuation, newlines, semicolons — keep math expressions intact
    parts: list[str] = []
    for line in cleaned.split("\n"):
        line = line.strip()
        if not line:
            continue
        segs = re.split(r"(?<=[.!?])\s+|;\s+", line)
        for seg in segs:
            s = seg.strip(" \t")
            if not s:
                continue
            # Further split on explicit sequence transition words preceded by comma
            sub_segs = re.split(
                r",\s+(?=(?:then|next|after that|afterwards|meanwhile|finally|and then|and finally)\b)",
                s,
                flags=re.IGNORECASE,
            )
            for sub in sub_segs:
                st = sub.strip(" ,")
                if st:
                    parts.append(st)
    return parts


def _score_domains(lower: str) -> dict[str, int]:
    scores: dict[str, int] = {}
    for domain, rules in _DOMAIN_RULES.items():
        sc = 0
        for phrase, weight in rules:
            if " " in phrase or "(" in phrase or "^" in phrase or "²" in phrase:
                if phrase in lower:
                    sc += weight
            else:
                if re.search(rf"\b{re.escape(phrase)}\b", lower):
                    sc += weight
        if sc > 0:
            scores[domain] = sc
    # Context boosts/penalties to eliminate cross-domain hijacks
    if re.search(r"\bwater molecule\b|\bhydrogen atom|\boxygen atom|\bh2o\b", lower):
        scores["chemistry"] = scores.get("chemistry", 0) + 10
        scores.pop("geography", None)
    if re.search(r"\bhot\s+(?:and\s+)?cold\s+water\b|\bparticle(?:s)?\s+(?:move|movement|motion)\b", lower):
        scores["physics"] = scores.get("physics", 0) + 10
    if re.search(r"\bseed\b.*\b(?:germinat|roots?|stem|leaves?|plant)\b", lower):
        scores["biology"] = scores.get("biology", 0) + 10
    if re.search(r"\b\(?\s*[a-z]\s*[+\-]\s*[a-z]\s*\)?\s*(?:\^2|²)", lower):
        scores["algebra"] = scores.get("algebra", 0) + 10
    if re.search(r"\bdivid(?:e|ed|ing)\b.*\b(?:square|rectangle|circle|shape|area)\b|\b(?:square|rectangle|shape)\b.*\bdivid(?:e|ed|ing)\b", lower):
        if "algebra" in scores:
            scores["mathematics"] = max(0, scores.get("mathematics", 0) - 3)
    return dict(sorted(scores.items(), key=lambda kv: kv[1], reverse=True))


def _extract_word_arithmetic(clauses: list[DiscourseClause], lower: str) -> dict[str, Any] | None:
    """Understand natural-language arithmetic like 'two apples and add three more apples... answer is five'."""
    # Never trigger arithmetic addition if an algebraic formula like (a+b)^2 is present
    if re.search(r"\(\s*[a-z]\s*[+\-]\s*[a-z]\s*\)\s*(?:\^2|²)", lower):
        return None
    if not re.search(r"\b(?:add|plus|addition|sum|combine|more|subtract|minus|remove|take away|total)\b", lower):
        return None
    # Gather countable noun quantities (ignore "four parts" / "three classrooms")
    entity_groups: dict[str, list[QuantityMention]] = {}
    for c in clauses:
        for q in c.quantities:
            if q.entity_raw in _COUNTABLE_SKIP:
                continue
            if 1 <= q.value <= 20:
                entity_groups.setdefault(q.entity_raw, []).append(q)
    # Pick the dominant counted entity appearing >= 2 times with distinct roles
    best_item: str | None = None
    best_list: list[QuantityMention] = []
    for ent, qs in entity_groups.items():
        if len(qs) >= 2 and len(qs) > len(best_list):
            best_item = ent
            best_list = qs
    if not best_item or len(best_list) < 2:
        return None
    # Avoid hijacking chemistry H2O ("two hydrogen atoms and one oxygen atom")
    if best_item in {"atom", "hydrogen", "oxygen", "carbon", "electron", "proton", "neutron", "molecule"}:
        return None
    # Avoid hijacking grouped bar chart prompts
    if re.search(r"\b(?:bar chart|bar graph|line graph|pie chart|classroom|classrooms)\b", lower):
        return None
    lhs = best_list[0].value
    rhs = best_list[1].value
    op = "-" if re.search(r"\b(?:subtract|minus|remove|take away)\b", lower) and not re.search(r"\b(?:add|plus|more)\b", lower) else "+"
    result = lhs + rhs if op == "+" else max(0, lhs - rhs)
    # Check if prompt states expected answer (e.g. "answer is five" / "= 5")
    stated_m = re.search(r"\b(?:answer|result|total|sum)\s+is\s+(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|\d+)\b", lower)
    stated = parse_number_word(stated_m.group(1)) if stated_m else None
    return {
        "lhs": lhs,
        "rhs": rhs,
        "op": op,
        "result": result,
        "stated": stated,
        "item": best_item,
        "expression": f"{lhs} {op} {rhs} = {result}",
        "explainWhy": bool(re.search(r"\b(?:explain why|why|reason)\b", lower)),
        "countAll": bool(re.search(r"\bcount\b", lower)),
    }


def _extract_motion_spec(lower: str, actions: list[str], vectors: list[str], stationary: list[str]) -> MotionSpec | None:
    has_curved = "orbit_around" in actions or "curved_path" in actions or bool(re.search(r"\b(?:around|curved|arc|circular)\b", lower))
    has_fall = "fall_toward" in actions or bool(re.search(r"\b(?:gravity|gravitational|free[\s-]fall)\b", lower))
    has_car = bool(re.search(r"\bcar\b", lower))
    has_ball = bool(re.search(r"\bball\b", lower))
    has_collision = "collide" in actions and not has_curved

    if has_car and (has_curved or (has_ball and stationary)):
        return MotionSpec(
            kind="curved_around",
            mover="car",
            anchor="ball" if has_ball else None,
            anchor_stationary=("ball" in stationary) or ("stationary ball" in lower),
            show_path=True,
            show_velocity=("velocity" in vectors) or ("velocity" in lower),
            show_acceleration=("acceleration" in vectors) or ("acceleration" in lower),
            show_force=("force" in vectors) or ("gravity_force" in vectors),
            continues_forward=("continue_forward" in actions) or bool(re.search(r"\bcontinu(?:e|ing)\s+forward\b", lower)),
        )
    if has_fall and not has_car:
        falling_obj = "apple" if "apple" in lower else ("ball" if has_ball else "apple")
        return MotionSpec(
            kind="free_fall",
            mover=falling_obj,
            anchor="earth" if "earth" in lower else None,
            anchor_stationary=True,
            show_path=True,
            show_velocity="velocity" in vectors,
            show_acceleration="acceleration" in vectors,
            show_force=True,
        )
    if has_collision:
        return MotionSpec(
            kind="collision_1d",
            mover="car" if has_car else "ball",
            anchor="ball" if has_ball else "box",
            anchor_stationary=bool(stationary),
            show_path=True,
            show_velocity="velocity" in vectors,
            show_acceleration="acceleration" in vectors,
            show_force="force" in vectors,
        )
    if re.search(r"\bprojectile|parabolic trajectory|launch angle\b", lower):
        return MotionSpec(
            kind="projectile",
            mover="ball",
            show_path=True,
            show_velocity=True,
            show_acceleration=True,
            show_force=True,
        )
    return None


def _extract_comparison_spec(lower: str, chart_data: dict[str, float] | None = None) -> ComparisonSpec | None:
    is_bar = bool(re.search(r"\b(?:bar chart|bar graph|grouped bar)\b", lower))
    is_line = bool(re.search(r"\b(?:line graph|line chart)\b", lower))
    is_pie = bool(re.search(r"\b(?:pie chart)\b", lower))
    wants_chart = is_bar or is_line or is_pie or bool(re.search(r"\bchart|graph\b", lower))
    if not wants_chart:
        return None
    explain_cmp = bool(re.search(r"\b(?:explain|compar|difference|most|least|higher|lower)\b", lower))

    # Multi-series boys & girls across N classrooms
    if re.search(r"\bboys?\b", lower) and re.search(r"\bgirls?\b", lower):
        n_rooms = 1
        rm_m = re.search(r"\b(two|three|four|five|six|\d+)\s+(?:classroom|classrooms|class|classes|room|rooms|section|sections)\b", lower)
        if rm_m:
            parsed = parse_number_word(rm_m.group(1))
            if parsed and 1 <= parsed <= 6:
                n_rooms = parsed
        if n_rooms >= 2:
            cats = [f"Class {i + 1}" for i in range(n_rooms)]
            # Deterministic varied illustrative datasets clearly disclosed to the user
            boy_defaults = [18, 14, 21, 16, 19, 15][:n_rooms]
            girl_defaults = [15, 20, 17, 19, 16, 22][:n_rooms]
            return ComparisonSpec(
                chart_type="grouped_bar",
                series_labels=["Boys", "Girls"],
                categories=cats,
                values_by_series={"Boys": [float(v) for v in boy_defaults], "Girls": [float(v) for v in girl_defaults]},
                illustrative=True,
                explain_comparison=explain_cmp,
            )
        return ComparisonSpec(
            chart_type="bar",
            series_labels=["Count"],
            categories=["Boys", "Girls"],
            values_by_series={"Count": [10.0, 6.0]},
            illustrative=True,
            explain_comparison=explain_cmp,
        )

    if chart_data and len(chart_data) >= 2:
        ctype = "line" if is_line else ("pie" if is_pie else "bar")
        return ComparisonSpec(
            chart_type=ctype,
            series_labels=["Value"],
            categories=list(chart_data.keys()),
            values_by_series={"Value": [float(v) for v in chart_data.values()]},
            illustrative=False,
            explain_comparison=explain_cmp,
        )
    return None


def _extract_lifecycle_stages(lower: str) -> list[str]:
    if not re.search(r"\b(?:seed|germinat|sprout|roots?|stem|leaves?|plant)\b", lower):
        return []
    ordered_candidates = [
        ("seed", r"\bseed\b"),
        ("germination", r"\bgerminat(?:e|es|ed|ing|ion)\b"),
        ("roots", r"\broots?\b"),
        ("stem", r"\bstem\b"),
        ("leaves", r"\blea(?:f|ves)\b"),
        ("flowering", r"\bflowers?|bloom\b"),
        ("plant", r"\b(?:mature|full|development of the)\s+plant\b|\bgrows into a plant\b"),
    ]
    stages: list[str] = []
    for name, pat in ordered_candidates:
        if re.search(pat, lower):
            stages.append(name)
    if "germination" in stages or ("seed" in stages and ("roots" in stages or "stem" in stages or "leaves" in stages)):
        for core in ("seed", "germination", "roots", "stem", "leaves", "plant"):
            if core not in stages:
                stages.append(core)
        # Canonical biological growth order
        rank = {"seed": 0, "germination": 1, "roots": 2, "stem": 3, "leaves": 4, "flowering": 5, "plant": 6}
        stages = sorted(set(stages), key=lambda s: rank.get(s, 99))
        return stages
    return []


def analyze_discourse(prompt: str, chart_data: dict[str, float] | None = None) -> DiscourseAnalysis:
    """Perform complete deterministic discourse analysis across every sentence in `prompt`."""
    raw = prompt.strip()
    lower = raw.lower()
    raw_clauses = split_clauses(raw)
    clauses: list[DiscourseClause] = []
    all_actions: list[str] = []
    all_quantities: list[QuantityMention] = []
    all_vectors: list[str] = []
    all_stationary: list[str] = []
    all_markers: list[str] = []
    explanation_goals: list[str] = []

    for idx, ctext in enumerate(raw_clauses):
        clow = ctext.lower()
        marker: str | None = None
        parallel = False
        for pat, label in _SEQUENCE_PATTERNS:
            if re.search(pat, clow):
                if marker is None:
                    marker = label
                if label == "meanwhile":
                    parallel = True
                if label not in all_markers:
                    all_markers.append(label)

        c_actions: list[str] = []
        for name, pat in _ACTION_VERB_PATTERNS:
            if re.search(pat, clow):
                c_actions.append(name)
                if name not in all_actions:
                    all_actions.append(name)

        c_vectors: list[str] = []
        for name, pat in _VECTOR_PATTERNS:
            if re.search(pat, clow):
                c_vectors.append(name)
                if name not in all_vectors:
                    all_vectors.append(name)

        c_stat: list[str] = []
        for m in _STATIONARY_RE.finditer(clow):
            obj = _singularize(m.group(1))
            if obj not in {"and", "or", "the", "a", "on", "in"}:
                c_stat.append(obj)
                if obj not in all_stationary:
                    all_stationary.append(obj)

        c_quants: list[QuantityMention] = []
        for m in _COUNT_ENTITY_RE.finditer(ctext):
            val = parse_number_word(m.group(1), m.group(2))
            if val is None:
                continue
            ent = _singularize(m.group(3))
            span_ctx = clow[max(0, m.start() - 16): m.end() + 12]
            role = "initial"
            op: str | None = None
            if re.search(r"\b(?:add|plus|more|additional|extra|introduce)\b", span_ctx):
                role = "added"
                op = "+"
            elif re.search(r"\b(?:remove|subtract|minus|take away)\b", span_ctx):
                role = "removed"
                op = "-"
            elif re.search(r"\b(?:answer|total|all)\b", span_ctx):
                role = "total"
            qm = QuantityMention(word=m.group(0), value=val, entity_raw=ent, role=role, op=op, clause_index=idx)
            c_quants.append(qm)
            all_quantities.append(qm)

        is_exp = bool(re.search(r"\b(?:explain|why|how|because|show how|derive|describe)\b", clow))
        is_sum = bool(re.search(r"\b(?:finally|summary|summarize|in conclusion|overall)\b", clow))
        if is_exp:
            explanation_goals.append(ctext)

        clauses.append(
            DiscourseClause(
                index=idx,
                text=ctext,
                marker=marker,
                parallel=parallel,
                actions=c_actions,
                quantities=c_quants,
                vectors=c_vectors,
                stationary_objects=c_stat,
                is_explanation=is_exp,
                is_summary=is_sum,
            )
        )

    domain_scores = _score_domains(lower)
    top_score = max(domain_scores.values()) if domain_scores else 0
    active_domains = [d for d, s in domain_scores.items() if s >= max(3, int(top_score * 0.45))]
    if not active_domains:
        active_domains = [next(iter(domain_scores))] if domain_scores else ["general_science"]

    # Geometry partition count (e.g. "divided into four parts")
    part_count: int | None = None
    pm = re.search(r"\b(?:divid(?:e|ed|ing)|split|partition(?:ed)?)\s+into\s+(two|three|four|five|six|\d+)\s+(?:part|parts|region|regions|section|sections|piece|pieces)\b", lower)
    if pm:
        part_count = parse_number_word(pm.group(1))

    # Extract explicit requested labels (quoted phrases or "label X")
    req_labels: list[str] = []
    for lm in re.finditer(r"['\"]([^'\"]{1,40})['\"]", raw):
        req_labels.append(lm.group(1).strip())
    for lm in re.finditer(r"\bshow(?:ing)?\s+(?:the\s+)?(values?|labels?|bonds?|atoms?|roots?|stem|leaves?|force arrows?|velocity|acceleration|equation|formula)\b", lower):
        lbl = lm.group(1).strip()
        if lbl not in req_labels:
            req_labels.append(lbl)

    word_arith = _extract_word_arithmetic(clauses, lower)
    motion_spec = _extract_motion_spec(lower, all_actions, all_vectors, all_stationary)
    comparison_spec = _extract_comparison_spec(lower, chart_data=chart_data)
    lifecycle = _extract_lifecycle_stages(lower)

    has_thermal_particles = bool(
        re.search(r"\b(?:temperature|hot|cold)\b", lower)
        and re.search(r"\b(?:water|liquid|particles?|molecules?)\b", lower)
        and not re.search(r"\bwater molecule\b|\bhydrogen\b|\boxygen\b|\bh2o\b", lower)
    )
    has_water_mol = bool(
        re.search(r"\bwater molecule\b|\bh2o\b", lower)
        or (re.search(r"\bhydrogen\b", lower) and re.search(r"\boxygen\b", lower) and re.search(r"\b(?:atom|bond|molecule|form|water)\b", lower))
    )
    has_gravity = bool(re.search(r"\b(?:gravity|gravitational|free[\s-]fall)\b", lower))
    wants_3d = bool(re.search(r"\b(?:3d|three[\s-]dimensional|sphere|cube|cylinder|helix)\b", lower))

    begin_cond = clauses[0].text if clauses else None
    end_cond = clauses[-1].text if len(clauses) >= 2 else None

    return DiscourseAnalysis(
        full_prompt=raw,
        clauses=clauses,
        domains=active_domains,
        domain_scores=domain_scores,
        mixed_domains=len(active_domains) >= 2,
        sequence_markers=all_markers,
        actions=all_actions,
        quantities=all_quantities,
        requested_vectors=all_vectors,
        stationary_objects=all_stationary,
        explanation_goals=explanation_goals,
        requested_labels=req_labels,
        motion_spec=motion_spec,
        comparison_spec=comparison_spec,
        lifecycle_stages=lifecycle,
        begin_condition=begin_cond,
        end_condition=end_cond,
        wants_3d=wants_3d,
        wants_thermal_particles=has_thermal_particles,
        wants_geometry_partition=part_count,
        has_water_molecule=has_water_mol,
        has_gravity=has_gravity,
        has_word_arithmetic=word_arith,
    )
