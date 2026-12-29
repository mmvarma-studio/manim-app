"""Universal deterministic multi-scene script parser (zero AI / zero LLMs).

Parses structured Markdown / `# SCENE N:` educational scripts up to 25 scenes
(like the 16-scene MATRICES script), extracting titles, matrices, equations,
bullet points, keywords, and deterministic scene types.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field

MAX_SCRIPT_SCENES = 40

WORDS_PER_SECOND = 2.5
MIN_SCENE_DURATION_SEC = 4.0
MAX_SCENE_DURATION_SEC = 25.0
PROSE_SPLIT_WORD_THRESHOLD = 24
PROSE_SPLIT_SENTENCE_THRESHOLD = 2
MICRO_CAPTION_CHUNK_MAX = 60
TARGET_WORDS_PER_PROSE_SCENE = 20

SCENE_HEADER_RE = re.compile(
    r"^\s*(?:#{0,3}\s*SCENE\s+(\d+)\s*[:\-–]\s*(.+?)|#{1,3}\s*(\d+)\s*[\.\):\-–]\s*(.+?))\s*$",
    re.IGNORECASE | re.MULTILINE,
)

# Fallback for prompts written as numbered bold steps or Step/Part lines:
#   1. **Starting condition:** Show solid ice cubes...
#   Step 1: Starting condition
NUMBERED_STEP_HEADER_RE = re.compile(
    r"^\s*(?:"
    r"(\d+)\s*[\.\)]\s*\*\*([^*:\n]{2,80}?)(?:\s*:)?\*\*\s*:?\s*"
    r"|(?:step|part)\s+(\d+)\s*[:\-–]\s*([^\n]{2,80}?)\s*$"
    r")",
    re.IGNORECASE | re.MULTILINE,
)

# Tier 2: Plain numbered list items (without bold titles) or top-level bullet items
PLAIN_NUMBERED_ITEM_RE = re.compile(r"^\s*(\d+)\s*[\.\)]\s+(.+)$", re.MULTILINE)
PLAIN_BULLET_ITEM_RE = re.compile(r"^\s*[-•*]\s+(.+)$", re.MULTILINE)
DATA_KV_BULLET_RE = re.compile(
    r"^[-•*]\s+[A-Za-z][A-Za-z0-9 ]{0,22}\s*:\s*\d+(?:\.\d+)?(?:\s*(?:°C|°F|%|cm|m|kg|students?))?$",
    re.IGNORECASE,
)
SENTENCE_ABBREV_RE = re.compile(r"\b(?:e\.g|i\.e|vs|dr|mr|mrs|ms|prof|etc|fig|no|approx)\.", re.IGNORECASE)

TRAILING_META_LINE_RE = re.compile(
    r"^\s*(?:use\s+realistic|maintain\s+scientific|generate\s+a\s+complete|include\s+clear\s+educational)\b",
    re.IGNORECASE,
)

QUOTED_TITLE_RE = re.compile(
    r"(?:explaining|about|titled|called|topic\s*:)\s*\*{0,2}[\"“]([^\"”\n]{4,96})[\"”]\*{0,2}",
    re.IGNORECASE,
)

BOILERPLATE_HEADER_RE = re.compile(
    r"^\s*(?:complete|universal|master|comprehensive|detailed|ultimate|full|advanced|system)\s+"
    r"(?:[a-z&/\-]+\s+){0,4}(?:topic\s+)?(?:explanation\s+|lesson\s+|teaching\s+|video\s+|study\s+)?"
    r"(?:prompt|template|instructions?|guide)\b[:\-–\s]*",
    re.IGNORECASE,
)

BOILERPLATE_PERSONA_RE = re.compile(
    r"\b(?:act\s+as|you\s+are|behave\s+as|pretend\s+to\s+be|imagine\s+you\s+are)\s+"
    r"(?:an?|the)\s+(?:highly\s+|very\s+|world[- ]class\s+|seasoned\s+|senior\s+|experienced\s+|expert\s+){0,4}"
    r"[a-z&/\- ]{2,48}?(?:prof(?:essor)?\.?|teacher|tutor|educator|scientist|physicist|mathematician|chemist|biologist|engineer|instructor|lecturer|mentor|specialist|author|writer|explainer|ai|assistant)"
    r"(?:\s+and\s+[a-z&/\- ]{2,40})?"
    r"(?:\s+with\s+[^.!?\n]{2,60})?[.!:,;\-–\s]*",
    re.IGNORECASE,
)

BOILERPLATE_PERSONA_TRAILING_RE = re.compile(
    r"\b(?:act\s+as|you\s+are|behave\s+as|pretend\s+to\s+be|imagine\s+you\s+are)\s+"
    r"(?:an?|the)\s+(?:highly\s+|very\s+|world[- ]class\s+|seasoned\s+|senior\s+|experienced\s+|expert\s+){1,4}"
    r"[a-z&/\- ]{0,40}\s*$",
    re.IGNORECASE,
)

EXPLICIT_TOPIC_RE = re.compile(
    r"(?:^|\n|\.\s*|\s+)(?:lesson\s+topic|topic\s+name|topic|subject\s+topic|concept|title)\s*[:\-–]\s*([^\n.;]{3,90})",
    re.IGNORECASE,
)

META_SECTION_HEADER_RE = re.compile(
    r"^\s*#{1,3}\s*(?:STRICT\s+VISUAL\s+GENERATION\s+RULES|VISUAL\s+GENERATION\s+RULES|"
    r"VISUAL\s+REQUIREMENTS|VIDEO\s+REQUIREMENTS|FINAL\s+OUTPUT|IMPORTANT|OUTPUT)\b",
    re.IGNORECASE | re.MULTILINE,
)

VOICEOVER_LINE_RE = re.compile(
    r"^\s*(?:voice[\s\-]?over|narration)\s*:\s*(.*)$",
    re.IGNORECASE,
)

PARAM_ASSIGN_RE = re.compile(
    r"\b([a-zA-Z])\s*=\s*(-?\d+(?:\.\d+)?)\b"
)

VIDEO_TITLE_RE = re.compile(
    r"^\s*#{1,3}\s*VIDEO\s+TITLE\s*\n+\s*(.+?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)

NAMED_MATRIX_RE = re.compile(
    r"\b([A-Za-z][A-Za-z0-9ᵀ⁻¹\^]*)\s*=\s*(\[\s*(?:\[[^\[\]]+\](?:\s*,\s*\[[^\[\]]+\])*|[^\[\]]+)\s*\])"
)

EQUATION_LINE_RE = re.compile(
    r"^\s*([A-Za-z0-9()ᵀ⁻¹\^+\-*/×÷.,\s]{1,48}=\s*[A-Za-z0-9()ᵀ⁻¹\^+\-*/×÷.,\s\[\]]{1,48})\s*$"
)


@dataclass
class ParsedMatrix:
    name: str
    rows: list[list[str]]


@dataclass
class DataPoint:
    label: str
    value: float
    unit: str = ""


@dataclass
class ParsedScene:
    scene_index: int
    scene_id: str
    title: str
    kind: str
    raw_text: str
    matrices: list[ParsedMatrix] = field(default_factory=list)
    equations: list[str] = field(default_factory=list)
    bullets: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    numbers: list[str] = field(default_factory=list)
    data_points: list[DataPoint] = field(default_factory=list)
    caption: str = ""
    params: dict[str, str] = field(default_factory=dict)
    caption_beats: list[str] = field(default_factory=list)
    estimated_duration_sec: float = MIN_SCENE_DURATION_SEC


@dataclass
class ParsedScript:
    title: str
    is_multi_scene: bool
    scenes: list[ParsedScene] = field(default_factory=list)


def _safe_parse_matrix_literal(raw_literal: str) -> list[list[str]] | None:
    """Safely parse matrix text like `[[1, 2, 3], [4, 5, 6]]` or `[1  2  3]`."""
    cleaned = raw_literal.strip()
    try:
        parsed = ast.literal_eval(cleaned)
        if isinstance(parsed, list) and parsed:
            if all(isinstance(row, list) for row in parsed):
                return [[str(el) for el in row] for row in parsed if row]
            if all(isinstance(el, (int, float)) for el in parsed):
                return [[str(el) for el in parsed]]
    except Exception:
        pass

    # Handle space-separated single row like `[1  2  3]`
    inner = cleaned.strip("[] ")
    if inner and "[" not in inner and "]" not in inner:
        tokens = [t.strip() for t in re.split(r"[\s,]+", inner) if t.strip()]
        if tokens and len(tokens) <= 6 and all(re.match(r"^-?[a-zA-Z0-9]+$", t) for t in tokens):
            return [tokens]
    return None


def _extract_matrices(text: str) -> list[ParsedMatrix]:
    out: list[ParsedMatrix] = []
    for m in NAMED_MATRIX_RE.finditer(text):
        name = m.group(1).strip()
        raw_lit = m.group(2).strip()
        rows = _safe_parse_matrix_literal(raw_lit)
        if rows and len(rows) <= 4 and all(len(r) <= 4 for r in rows):
            out.append(ParsedMatrix(name=name, rows=rows))
    return out


def _extract_bullets(text: str) -> list[str]:
    bullets: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(("- ", "• ", "* ")):
            item = s[2:].strip()
            if item:
                bullets.append(item[:110])
    return bullets[:16]


def _extract_equations(text: str) -> list[str]:
    eqs: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(("#", "-", "•")):
            continue
        if "=" in s and len(s) <= 80 and not s.endswith(":"):
            if re.match(r"^[A-Z]\s*=\s*\[\[", s):
                continue
            eqs.append(s)
    return eqs[:12]


def _extract_data_points(text: str) -> list[DataPoint]:
    """Deterministically parse Markdown tables (`| 8 AM | 20°C |`) or `Label: 8` bullets."""
    points: list[DataPoint] = []
    seen: set[str] = set()

    # 1. Markdown tables
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if len(cells) >= 2 and not all(re.match(r"^[:\- ]+$", c) for c in cells):
                m_val = re.match(r"^(-?\d+(?:\.\d+)?)\s*(°C|°F|%|cm|m|kg|students?)?$", cells[1], re.IGNORECASE)
                if m_val and cells[0].lower() not in {"time", "category", "label", "item", "name", "fruit"}:
                    lbl = cells[0][:20]
                    if lbl not in seen:
                        seen.add(lbl)
                        points.append(DataPoint(label=lbl, value=float(m_val.group(1)), unit=m_val.group(2) or ""))

    if points:
        return points[:10]

    # 2. Bullet key-value pairs like `- Apple: 8 students` or `- Mango: 10`
    kv_re = re.compile(r"^[-•*]\s+([A-Za-z][A-Za-z0-9 ]{0,22})\s*:\s*(\d+(?:\.\d+)?)\s*(°C|°F|%|cm|m|kg|students?)?", re.IGNORECASE)
    for line in text.splitlines():
        m = kv_re.match(line.strip())
        if m:
            lbl = m.group(1).strip()
            if lbl.lower() in {"total", "example", "key", "note"}:
                continue
            if lbl not in seen:
                seen.add(lbl)
                points.append(DataPoint(label=lbl, value=float(m.group(2)), unit=m.group(3) or ""))

    return points[:10]


def split_into_sentences(text: str) -> list[str]:
    """Split prose into sentences without breaking on decimals or common abbreviations."""
    clean = re.sub(r"\s+", " ", text.replace("\n", " ")).strip()
    if not clean:
        return []
    # Protect common abbreviations and decimals from splitting.
    sentinel = "\u0000"
    protected = SENTENCE_ABBREV_RE.sub(lambda m: m.group(0).replace(".", sentinel), clean)
    protected = re.sub(r"(?<=\d)\.(?=\d)", sentinel, protected)
    parts = re.split(r"(?<=[.!?])\s+", protected)
    return [p.replace(sentinel, ".").strip() for p in parts if p.replace(sentinel, ".").strip()]


def chunk_caption_beats(text: str, max_chars: int = MICRO_CAPTION_CHUNK_MAX) -> list[str]:
    """Break text into ordered single-line micro-caption chunks without dropping any words."""
    clean = re.sub(r"^[#\-•*\s]+", "", " ".join(text.replace("\n", " ").split())).strip()
    if not clean:
        return []
    sentences = split_into_sentences(clean) or [clean]
    chunks: list[str] = []
    for sent in sentences:
        if len(sent) <= max_chars:
            chunks.append(sent)
            continue
        # Wrap long sentences cleanly on word boundaries so zero words are dropped.
        words = sent.split()
        cur = ""
        for w in words:
            if not cur:
                cur = w if len(w) <= max_chars else w[:max_chars]
            elif len(cur) + 1 + len(w) <= max_chars:
                cur = f"{cur} {w}"
            else:
                chunks.append(cur)
                cur = w if len(w) <= max_chars else w[:max_chars]
        if cur:
            chunks.append(cur)
    return chunks


def estimate_scene_duration(text: str) -> float:
    """Estimate readable scene duration (~150 WPM / 2.5 wps), clamped to [4s, 25s]."""
    words = len(re.findall(r"\S+", text or ""))
    raw = (words / WORDS_PER_SECOND) + 1.5
    return round(max(MIN_SCENE_DURATION_SEC, min(MAX_SCENE_DURATION_SEC, raw)), 2)


def _derive_block_title(text: str, fallback_idx: int) -> str:
    """Derive a concise scene title from a prose block or list item."""
    clean = re.sub(r"^[#\-•*\d.)\s]+", "", text.splitlines()[0] if text.splitlines() else text).strip()
    clean = clean.strip("*_")
    # Prefer leading "Label: rest" pattern if concise.
    colon_m = re.match(r"^([^:]{3,42}):\s+\S", clean)
    if colon_m:
        return colon_m.group(1).strip()[:64]
    first_sent = (split_into_sentences(clean) or [clean])[0]
    words = first_sent.split()
    if len(words) > 6:
        return " ".join(words[:6]).rstrip(",;:.!?")
    return first_sent.rstrip(",;:.!?") or f"Scene {fallback_idx + 1}"


def _extract_caption(text: str) -> tuple[str, str]:
    """Extract `Voice-over:` / `Narration:` quoted text and return (caption, body_without_vo)."""
    lines = text.splitlines()
    caption_parts: list[str] = []
    kept_lines: list[str] = []
    capturing = False

    for line in lines:
        m = VOICEOVER_LINE_RE.match(line)
        if m:
            rest = m.group(1).strip().strip('"“”\'')
            if rest:
                caption_parts.append(rest)
                capturing = False
            else:
                capturing = True
            continue
        if capturing:
            s = line.strip()
            if not s:
                capturing = False
                continue
            caption_parts.append(s.strip('"“”\''))
            if s.endswith(('"', '”', "'")):
                capturing = False
            continue
        kept_lines.append(line)

    caption = " ".join(p.strip() for p in caption_parts if p.strip()).strip()
    return caption[:2000], "\n".join(kept_lines).strip()


def _extract_params(text: str) -> dict[str, str]:
    """Extract single-letter numeric assignments like `a = 3`, `b = 2`."""
    params: dict[str, str] = {}
    for m in PARAM_ASSIGN_RE.finditer(text):
        key = m.group(1).lower()
        val = m.group(2)
        if key in {"a", "b", "c", "x", "y", "n"}:
            params[key] = val
    return params


def _detect_algebra_identity(text: str) -> str | None:
    """Detect whether the document is about a classic algebraic identity."""
    norm = re.sub(r"\s+", " ", text.lower())
    if re.search(r"\(\s*a\s*\+\s*b\s*\)\s*(?:\(\s*a\s*-\s*b\s*\))", norm):
        return "diff_squares"
    if re.search(r"\(\s*a\s*-\s*b\s*\)\s*(?:²|\^\s*2)", norm):
        return "a_minus_b_sq"
    if re.search(r"\(\s*a\s*\+\s*b\s*\)\s*(?:²|\^\s*2)", norm):
        return "a_plus_b_sq"
    if "algebraic identity" in norm and re.search(r"a²|a\^2", norm) and re.search(r"b²|b\^2", norm):
        return "a_plus_b_sq"
    return None


def _strip_meta_sections(text: str) -> str:
    """Strip trailing meta-instruction sections (rules, requirements, final output)."""
    m = META_SECTION_HEADER_RE.search(text)
    if m and m.start() > 0:
        return text[: m.start()].strip()
    return text


def strip_prompt_boilerplate(text: str) -> tuple[str, str | None, bool]:
    """Strip LLM wrapper headers/persona preambles while preserving real lesson content.

    Returns ``(cleaned_text, explicit_topic, had_boilerplate)``.
    """
    raw = text.strip()
    if not raw:
        return "", None, False

    explicit_topic: str | None = None
    topic_match = EXPLICIT_TOPIC_RE.search(raw)
    if topic_match:
        candidate = topic_match.group(1).strip().strip('"“”\'* ')
        if candidate and not re.match(r"^(?:insert|enter|your|replace|\[|<)", candidate, re.IGNORECASE):
            explicit_topic = candidate[:80]
    if not explicit_topic:
        qm = QUOTED_TITLE_RE.search(raw)
        if qm:
            explicit_topic = qm.group(1).strip().strip('"“”\'* ')[:80]

    had_boilerplate = False
    cleaned = raw

    # Strip leading wrapper title line / prefix (e.g. "COMPLETE MATHEMATICS TOPIC EXPLANATION PROMPT ...")
    m_hdr = BOILERPLATE_HEADER_RE.match(cleaned)
    if m_hdr:
        had_boilerplate = True
        cleaned = cleaned[m_hdr.end() :].lstrip(" :\-–\n")

    # Strip persona preamble (e.g. "Act as an expert Mathematics professor...")
    def _drop_persona(m: re.Match[str]) -> str:
        nonlocal had_boilerplate
        had_boilerplate = True
        return " "

    cleaned = BOILERPLATE_PERSONA_RE.sub(_drop_persona, cleaned)
    cleaned = BOILERPLATE_PERSONA_TRAILING_RE.sub(_drop_persona, cleaned)
    cleaned = re.sub(r"^\s*(?:who|that)\s+(?:specializes|teaches|explains|creates|helps|breaks)[^.!?\n]{0,120}[.!?\n]*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip(" \n:\-–")

    return cleaned, explicit_topic, had_boilerplate


def _classify_algebra_scene(title: str, body: str, scene_index: int) -> str:
    t = title.lower()
    b = body.lower()
    if any(k in t for k in ("opening", "introduce", "problem", "intro")):
        return "alg_opening"
    if "build" in t or ("large square" in t and "divide" not in t):
        return "alg_build_square"
    if "divide" in t or "four region" in t or "split" in t:
        return "alg_divide_regions"
    if "explain" in t and "area" in t:
        return "alg_explain_areas"
    if "combine" in t or ("term" in t and "add" in b):
        return "alg_combine_terms"
    if "numerical" in t or "number" in t or "example" in t or "check" in t:
        return "alg_numeric_example"
    if "garden" in t or "real-world" in t or "application" in t:
        return "alg_garden_app"
    if "recap" in t or "summary" in t or "closing" in t or "final" in t:
        return "alg_recap"
    # Fallback by content hints inside an algebra-identity document
    if "garden" in b:
        return "alg_garden_app"
    if "a × a" in b or "zoom into" in b:
        return "alg_explain_areas"
    if "2ab" in b and "ab + ab" in b:
        return "alg_combine_terms"
    return "generic_explainer"


def _classify_phase_change_step(title_l: str, body_l: str, scene_index: int) -> str:
    combined = f"{title_l} {body_l}"
    if "thermometer" in title_l or ("0°c" in combined and "plateau" in combined) or ("remain at" in combined and "0°c" in combined):
        return "thermometer"
    if "final result" in title_l or "difference between solid" in combined or "comparison" in title_l:
        return "comparison"
    if "starting" in title_l or "initial" in title_l or scene_index == 0:
        return "starting"
    if "heating process" in title_l or "heat-flow" in combined or "heat energy transferring" in combined:
        return "heating"
    if "particle visualization" in title_l or "increase the vibration" in combined:
        return "particles"
    if "melting process" in title_l or "breaking down" in combined:
        return "melting"
    return ("starting", "heating", "particles", "melting", "thermometer", "comparison")[min(scene_index, 5)]


def _classify_scene(
    title: str,
    body: str,
    has_matrices: bool,
    doc_is_matrices: bool = False,
    doc_is_charts: bool = False,
    doc_topic: str | None = None,
    scene_index: int = 0,
    doc_is_phase_change: bool = False,
) -> str:
    # Document-level topic lock prevents isolated keywords from hijacking scenes.
    if doc_topic == "algebra_identity":
        return _classify_algebra_scene(title, body, scene_index)

    t = title.lower()
    b = body.lower()
    combined = f"{t} {b}"

    # Phase change / ice melting multi-scene script
    if doc_is_phase_change:
        return "phys_phase_change"

    # Multi-scene Physics & Chemistry keyword routing
    if re.search(r"\bph\b|\bph scale\b|\bneutralization\b|\bhcl\b|\bnaoh\b", combined):
        return "chem_ph_neutralization"
    if re.search(r"\bstates of matter\b", combined) or (
        re.search(r"\bsolid\b", combined) and re.search(r"\bliquid\b", combined) and re.search(r"\bgas\b", combined)
    ):
        return "chem_states_of_matter"
    if re.search(r"\bbalanc(?:e|ing)\s+(?:chemical\s+)?equation|\bmethane combustion\b|\bch4\b", combined):
        return "chem_equation_balancing"
    if re.search(r"\bperiodic trends?\b|\belectronegativity\b|\batomic radius\b", combined):
        return "chem_periodic_trends"
    if re.search(r"\bexothermic\b|\bendothermic\b|\btypes of(?: chemical)? reactions\b", combined):
        return "chem_reaction_types"
    if re.search(r"\bf\s*=\s*m\s*[×x*]?\s*a\b|\bnewton'?s\s+(?:2nd|second)\b", combined):
        return "phys_newtons_second_law"
    if re.search(r"\bprojectile\b|\bparabolic trajectory\b", combined):
        return "phys_projectile_motion"
    if re.search(r"\bwavelength\b|\bsound wave\b|\btransverse\b|\blongitudinal\b", combined):
        return "phys_waves_sound"
    if re.search(r"\bsnell\b|\brefraction\b|\bconvex lens\b|\bray diagram\b", combined):
        return "phys_optics_refraction"
    if re.search(r"\bpendulum\b", combined) and re.search(r"\benergy\b|\bpe\b|\bke\b", combined):
        return "phys_energy_pendulum"

    # Object-based bright 2D math/school scenes (highest specificity, never hijack matrix scenes)
    is_matrix_ctx = doc_is_matrices or has_matrices or bool(re.search(r"\bmatrix\b|\bmatrices\b", combined))
    if not is_matrix_ctx:
        if re.search(r"\bboys?\b", combined) and re.search(r"\bgirls?\b", combined):
            return "obj_boys_girls_bar"
        if re.search(r"\bcar\b", combined) and re.search(r"\bspeed\b|\bline graph\b", combined):
            return "obj_car_speed_line"
        if re.search(r"\bpizza\b", combined) and re.search(r"\bfraction|\bhalf|\bquarter|\b1/2\b", combined):
            return "obj_pizza_fractions"
        if re.search(r"\bgarden\b", combined) and re.search(r"\barea\b|\bperimeter\b|\b\d+\s*m?\s*[×x*]\s*\d+", combined):
            return "obj_garden_geometry"
        if re.search(r"\bstudent marks\b|\bmarks\b|\bstatistics\b|\baverage\b", t):
            return "obj_student_stats"
        if re.search(r"\bchocolate|\bchildren\b", combined) and re.search(r"\bdivision\b|\bdivid|\bshar|\b÷\b", combined):
            return "obj_division"
        if re.search(r"\bbasket|\bmultiplication\b|\bmultiply\b|\bgroups? of\b|\b×\b", combined) and not re.search(r"\bgraph\b|\bchart\b", t):
            if re.search(r"\bbasket|\bgroups?\b|\bapples?\b|\bmultiplication\b", combined):
                return "obj_multiplication"
        if re.search(r"\bsubtraction\b|\bsubtract\b|\btake away\b|\bremove\b|\bminus\b", t) or (
            re.search(r"\bballs?\b", combined) and re.search(r"\bremove\b|\btake away\b|\bminus\b|−", combined)
        ):
            return "obj_subtraction"
        if re.search(r"\baddition\b|\badding\b", t):
            return "obj_addition"
        if re.search(r"\bfruits?\b", combined) and re.search(r"\bpie chart\b|\bpie\b", t):
            return "obj_fruit_pie"

    # Charts & Graphs family
    if doc_is_charts or bool(re.search(r"\b(bar graph|line graph|pie chart|pictograph|graphs|charts)\b", t)):
        if "summary" in t or "conclusion" in t or "closing" in t:
            return "chart_summary"
        if "interactive" in t or "practice" in t or "quiz" in t:
            return "chart_practice"
        if "reading" in t or "interpreting" in t or "interpret" in t:
            return "chart_interpret"
        if "comparing" in t or "compare" in t:
            return "chart_compare"
        if "pictograph" in t:
            return "chart_pictograph"
        if "pie chart" in t or "pie" in t:
            return "chart_pie"
        if "line graph" in t or "line chart" in t:
            return "chart_line"
        if "horizontal bar" in t:
            return "chart_hbar"
        if "bar graph" in t or "bar chart" in t:
            return "chart_bar"
        if "understanding data" in t or "data table" in t:
            return "chart_data"
        if "intro" in t or "introduction" in t:
            return "chart_intro"

    if is_matrix_ctx:
        if "summary" in t or "conclusion" in t or "closing" in t:
            return "matrix_summary"
        if "practice" in t or "question" in t or "quiz" in t or "exercise" in t:
            return "matrix_practice"
        if "real-world" in t or "application" in t or "practical" in t:
            return "matrix_applications"
        if "inverse" in t:
            return "matrix_inverse"
        if "determinant" in t:
            return "matrix_determinant"
        if "scalar" in t:
            return "matrix_scalar_mult"
        if "transpose" in t:
            return "matrix_transpose"
        if "matrix multiplication" in t or ("multiplication" in t and "scalar" not in t):
            return "matrix_mult"
        if "subtraction" in t:
            return "matrix_subtraction"
        if "addition" in t:
            return "matrix_addition"
        if "equality" in t or "equal" in t:
            return "matrix_equality"
        if "type" in t:
            return "matrix_types"
        if "element" in t or "entry" in t:
            return "matrix_elements"
        if "order" in t or "dimension" in t:
            return "matrix_order"
        if "row" in t and "column" in t:
            return "matrix_rows_cols"
        if "intro" in t or "what are matrices" in t:
            return "matrix_intro"

    if "summary" in t or "conclusion" in t:
        return "generic_summary"
    if "practice" in t or "question" in t:
        return "generic_practice"

    # Delegate unrecognized multi-subject scenes to SubjectRecognitionEngine
    # so multi-topic or long prose prompts reuse real specialist animations.
    if not doc_is_matrices and not doc_is_charts:
        try:
            from engine.subjects.recognition import SubjectRecognitionEngine

            plan = SubjectRecognitionEngine().recognize(f"{title}. {body}")
            if plan.supported and plan.scene_kind not in {"legacy_concept", "unsupported"}:
                return plan.scene_kind
        except Exception:
            pass

    return "generic_explainer"


def _extract_title(text: str) -> str:
    m = VIDEO_TITLE_RE.search(text)
    if m and m.group(1):
        return m.group(1).strip()[:90]
    cleaned, explicit_topic, had_bp = strip_prompt_boilerplate(text)
    if had_bp and explicit_topic:
        return explicit_topic[:90]
    first_heading = re.search(r"^\s*#\s+(.+?)\s*$", cleaned if had_bp and cleaned else text, re.MULTILINE)
    if first_heading and first_heading.group(1):
        t = first_heading.group(1).strip()
        if not re.match(r"scene\s+\d+", t, re.IGNORECASE):
            return t[:90]
    qm = QUOTED_TITLE_RE.search(text)
    if qm and qm.group(1):
        return qm.group(1).strip()[:90]
    src = cleaned if had_bp and cleaned else text
    first_line = next((l.strip() for l in src.splitlines() if l.strip()), "Manim Video")
    return first_line[:64].rstrip(".")


def _strip_trailing_meta_lines(text: str) -> str:
    """Drop trailing prompt-style directive paragraphs (e.g. 'Generate a complete ... MP4')."""
    lines = text.splitlines()
    while lines:
        last = lines[-1].strip()
        if not last or TRAILING_META_LINE_RE.match(last):
            lines.pop()
            continue
        break
    return "\n".join(lines).strip()


def _group_sentences_into_blocks(text: str) -> list[tuple[str, str]]:
    """Group sentences into balanced prose blocks (2-4 scenes for short prose, more for long scripts)."""
    sentences = split_into_sentences(text)
    if len(sentences) < 2:
        return []
    total_words = len(re.findall(r"\S+", text))
    # For a 3-sentence short prose prompt (<= 45 words), split into 2-3 crisp scenes instead of collapsing into 1.
    if len(sentences) == 3 and total_words <= 45:
        blocks_3 = [(_derive_block_title(s, i), s.strip()) for i, s in enumerate(sentences) if s.strip()]
        return blocks_3 if len(blocks_3) >= 2 else []

    blocks: list[tuple[str, str]] = []
    cur_sents: list[str] = []
    cur_words = 0

    for sent in sentences:
        wc = len(re.findall(r"\S+", sent))
        if cur_sents and (cur_words + wc > TARGET_WORDS_PER_PROSE_SCENE and cur_words >= 8 or len(cur_sents) >= 2 and total_words <= 90 or len(cur_sents) >= 3):
            body = " ".join(cur_sents).strip()
            blocks.append((_derive_block_title(body, len(blocks)), body))
            cur_sents = [sent]
            cur_words = wc
        else:
            cur_sents.append(sent)
            cur_words += wc

    if cur_sents:
        body = " ".join(cur_sents).strip()
        blocks.append((_derive_block_title(body, len(blocks)), body))

    # Avoid leaving a tiny orphan 1-sentence fragment if there are 2+ blocks.
    if len(blocks) >= 2 and len(re.findall(r"\S+", blocks[-1][1])) < 6:
        prev_title, prev_body = blocks[-2]
        merged = f"{prev_body} {blocks[-1][1]}".strip()
        if len(re.findall(r"\S+", merged)) <= TARGET_WORDS_PER_PROSE_SCENE + 18:
            blocks[-2] = (prev_title, merged)
            blocks.pop()

    # For concise plain prose (<= 90 words), keep auto-splitting within 2-4 scenes.
    if total_words <= 90 and len(blocks) > 4:
        while len(blocks) > 4:
            prev_title, prev_body = blocks[-2]
            blocks[-2] = (prev_title, f"{prev_body} {blocks[-1][1]}".strip())
            blocks.pop()

    return blocks


def _split_plain_list_items(text: str) -> list[tuple[str, str]]:
    """Tier 2: Split plain numbered lists (1. / 2.) or non-data bullets (- / • / *)."""
    lines = text.splitlines()
    # 2a. Plain numbered list lines
    num_items: list[tuple[int, str]] = []
    for idx, line in enumerate(lines):
        m = re.match(r"^\s*\d+\s*[\.\)]\s+(.+?)\s*$", line)
        if m:
            num_items.append((idx, m.group(1).strip()))
    if len(num_items) >= 2:
        out: list[tuple[str, str]] = []
        for pos, (line_idx, head) in enumerate(num_items):
            end_idx = num_items[pos + 1][0] if pos + 1 < len(num_items) else len(lines)
            cont = "\n".join(l.strip() for l in lines[line_idx + 1 : end_idx] if l.strip())
            body = f"{head}\n{cont}".strip() if cont else head
            out.append((_derive_block_title(head, pos), body))
        return out

    # 2b. Plain bullet list lines (skip pure data key-value chart lists like '- Apple: 8')
    bullet_indices: list[tuple[int, str]] = []
    kv_count = 0
    for idx, line in enumerate(lines):
        s = line.strip()
        if re.match(r"^[-•*]\s+.+", s):
            if DATA_KV_BULLET_RE.match(s):
                kv_count += 1
            bullet_indices.append((idx, re.sub(r"^[-•*]\s+", "", s).strip()))
    if len(bullet_indices) >= 2 and kv_count < len(bullet_indices):
        out = []
        for pos, (line_idx, head) in enumerate(bullet_indices):
            end_idx = bullet_indices[pos + 1][0] if pos + 1 < len(bullet_indices) else len(lines)
            cont = "\n".join(l.strip() for l in lines[line_idx + 1 : end_idx] if l.strip())
            body = f"{head}\n{cont}".strip() if cont else head
            out.append((_derive_block_title(head, pos), body))
        return out

    return []


def _split_paragraphs_and_prose(text: str) -> list[tuple[str, str]]:
    """Tier 3 (blank-line paragraphs) + Tier 4 (grouped sentences for dense prose)."""
    raw_paras = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
    paras = [p for p in raw_paras if not TRAILING_META_LINE_RE.match(p)]
    if not paras:
        return []

    if len(paras) >= 2:
        blocks: list[tuple[str, str]] = []
        for p in paras:
            wc = len(re.findall(r"\S+", p))
            sents = split_into_sentences(p)
            if wc > PROSE_SPLIT_WORD_THRESHOLD or len(sents) > PROSE_SPLIT_SENTENCE_THRESHOLD:
                sub = _group_sentences_into_blocks(p)
                blocks.extend(sub if sub else [(_derive_block_title(p, len(blocks)), p)])
            else:
                blocks.append((_derive_block_title(p, len(blocks)), p))
        return blocks if len(blocks) >= 2 else []

    # Single block: trigger Tier 4 for 3+ sentences or 25+ words.
    single = paras[0]
    wc = len(re.findall(r"\S+", single))
    sents = split_into_sentences(single)
    if wc > PROSE_SPLIT_WORD_THRESHOLD or len(sents) > PROSE_SPLIT_SENTENCE_THRESHOLD:
        grouped = _group_sentences_into_blocks(single)
        return grouped if len(grouped) >= 2 else []
    return []


def _build_parsed_scene(
    *,
    idx: int,
    scene_num: int,
    scene_title: str,
    raw_body: str,
    doc_params: dict[str, str],
    doc_is_matrices: bool,
    doc_is_charts: bool,
    doc_topic: str | None,
    doc_is_phase_change: bool,
) -> ParsedScene:
    caption, body = _extract_caption(raw_body)
    scene_params = dict(doc_params)
    scene_params.update(_extract_params(body))

    matrices = _extract_matrices(body)
    bullets = _extract_bullets(body)
    equations = _extract_equations(body)
    data_points = _extract_data_points(body)
    num_tokens = re.findall(r"\b\d+(?:\.\d+)?\b", body)
    kind = _classify_scene(
        scene_title,
        body,
        bool(matrices),
        doc_is_matrices,
        doc_is_charts,
        doc_topic=doc_topic,
        scene_index=idx,
        doc_is_phase_change=doc_is_phase_change,
    )
    if kind == "phys_phase_change" and doc_is_phase_change:
        scene_params["step_mode"] = _classify_phase_change_step(scene_title.lower(), body.lower(), idx)

    keywords = [b.rstrip(".") for b in bullets] if "summary" in kind else []
    caption_source = caption or body or scene_title
    caption_beats = chunk_caption_beats(caption_source, max_chars=MICRO_CAPTION_CHUNK_MAX)
    est_dur = estimate_scene_duration(caption_source)

    return ParsedScene(
        scene_index=idx,
        scene_id=f"scene_{scene_num}",
        title=scene_title or f"Scene {scene_num}",
        kind=kind,
        raw_text=body,
        matrices=matrices,
        equations=equations,
        bullets=bullets,
        keywords=keywords,
        numbers=num_tokens[:12],
        data_points=data_points,
        caption=caption,
        params=scene_params,
        caption_beats=caption_beats,
        estimated_duration_sec=est_dur,
    )


def _find_scene_matches(text: str) -> list[re.Match[str]]:
    explicit = list(SCENE_HEADER_RE.finditer(text))
    if len(explicit) >= 2:
        return explicit
    step_matches = list(NUMBERED_STEP_HEADER_RE.finditer(text))
    if len(step_matches) >= 2:
        return step_matches
    return explicit


def _split_hierarchical_blocks(text: str) -> list[tuple[int, str, str]]:
    """Return list of (scene_num, scene_title, raw_body) using Tiers 2 -> 3 -> 4."""
    list_blocks = _split_plain_list_items(text)
    if len(list_blocks) >= 2:
        return [(i + 1, t, b) for i, (t, b) in enumerate(list_blocks)]
    prose_blocks = _split_paragraphs_and_prose(text)
    if len(prose_blocks) >= 2:
        return [(i + 1, t, b) for i, (t, b) in enumerate(prose_blocks)]
    return []


def parse_script(prompt: str) -> ParsedScript:
    """Parse a prompt into either a multi-scene ParsedScript or a 1-scene marker."""
    text = prompt.replace("\r\n", "\n").strip()
    text = _strip_meta_sections(text)
    stripped_bp, explicit_topic, had_boilerplate = strip_prompt_boilerplate(text)
    if had_boilerplate and len(re.findall(r"[a-zA-Z0-9]+", stripped_bp)) >= 4:
        text = stripped_bp
    matches = _find_scene_matches(text)

    title = explicit_topic[:90] if (had_boilerplate and explicit_topic) else _extract_title(text)
    algebra_variant = _detect_algebra_identity(text)
    doc_topic = "algebra_identity" if algebra_variant else None
    doc_is_matrices = (not doc_topic) and bool(re.search(r"\bmatrix\b|\bmatrices\b", text, re.IGNORECASE))
    doc_is_charts = (not doc_topic) and bool(
        re.search(r"\b(bar graph|line graph|pie chart|pictograph)\b", text, re.IGNORECASE)
    )
    doc_is_phase_change = (not doc_topic) and bool(
        re.search(r"\bice\b", text, re.IGNORECASE) and re.search(r"\bmelt(?:ing)?\b", text, re.IGNORECASE)
    )
    doc_params = _extract_params(text)
    if algebra_variant:
        doc_params["identity"] = algebra_variant

    scenes: list[ParsedScene] = []

    if len(matches) >= 2:
        selected = matches[:MAX_SCRIPT_SCENES]
        for idx, match in enumerate(selected):
            scene_num_str = match.group(1) or match.group(3) or str(idx + 1)
            scene_title_raw = match.group(2) or match.group(4) or f"Scene {idx + 1}"
            scene_num = int(scene_num_str)
            scene_title = scene_title_raw.strip().rstrip("#*:").strip()[:96]
            start = match.end()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
            raw_body = text[start:end].strip()
            if idx == len(selected) - 1:
                raw_body = _strip_trailing_meta_lines(raw_body)
            scenes.append(
                _build_parsed_scene(
                    idx=idx,
                    scene_num=scene_num,
                    scene_title=scene_title,
                    raw_body=raw_body,
                    doc_params=doc_params,
                    doc_is_matrices=doc_is_matrices,
                    doc_is_charts=doc_is_charts,
                    doc_topic=doc_topic,
                    doc_is_phase_change=doc_is_phase_change,
                )
            )
        return ParsedScript(title=title, is_multi_scene=True, scenes=scenes)

    # Fallback Tiers 2 -> 3 -> 4 for unstructured long prompts.
    global_caption, stripped_text = _extract_caption(text)
    cleaned_body = _strip_trailing_meta_lines(stripped_text)
    hierarchical_blocks = _split_hierarchical_blocks(cleaned_body)
    if len(hierarchical_blocks) >= 2:
        selected_blocks = hierarchical_blocks[:MAX_SCRIPT_SCENES]
        for idx, (scene_num, scene_title, raw_body) in enumerate(selected_blocks):
            body_with_cap = raw_body
            if idx == len(selected_blocks) - 1 and global_caption:
                body_with_cap = f"{raw_body}\nNarration: \"{global_caption}\""
            scenes.append(
                _build_parsed_scene(
                    idx=idx,
                    scene_num=scene_num,
                    scene_title=scene_title,
                    raw_body=body_with_cap,
                    doc_params=doc_params,
                    doc_is_matrices=doc_is_matrices,
                    doc_is_charts=doc_is_charts,
                    doc_topic=doc_topic,
                    doc_is_phase_change=doc_is_phase_change,
                )
            )
        return ParsedScript(title=title, is_multi_scene=True, scenes=scenes)

    return ParsedScript(title=title, is_multi_scene=False, scenes=[])


def count_detected_scenes(prompt: str) -> int:
    text = _strip_meta_sections(prompt.replace("\r\n", "\n").strip())
    matches = _find_scene_matches(text)
    if len(matches) >= 2:
        return min(MAX_SCRIPT_SCENES, len(matches))
    _, stripped_text = _extract_caption(text)
    cleaned_body = _strip_trailing_meta_lines(stripped_text)
    hierarchical_blocks = _split_hierarchical_blocks(cleaned_body)
    if len(hierarchical_blocks) >= 2:
        return min(MAX_SCRIPT_SCENES, len(hierarchical_blocks))
    return 1
