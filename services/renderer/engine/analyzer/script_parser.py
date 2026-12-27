"""Universal deterministic multi-scene script parser (zero AI / zero LLMs).

Parses structured Markdown / `# SCENE N:` educational scripts up to 25 scenes
(like the 16-scene MATRICES script), extracting titles, matrices, equations,
bullet points, keywords, and deterministic scene types.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field

MAX_SCRIPT_SCENES = 25

SCENE_HEADER_RE = re.compile(
    r"^\s*(?:#{0,3}\s*SCENE\s+(\d+)\s*[:\-–]\s*(.+?)|#{1,3}\s*(\d+)\s*[\.\):\-–]\s*(.+?))\s*$",
    re.IGNORECASE | re.MULTILINE,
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
    return caption[:260], "\n".join(kept_lines).strip()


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


def _classify_scene(
    title: str,
    body: str,
    has_matrices: bool,
    doc_is_matrices: bool = False,
    doc_is_charts: bool = False,
    doc_topic: str | None = None,
    scene_index: int = 0,
) -> str:
    # Document-level topic lock prevents isolated keywords from hijacking scenes.
    if doc_topic == "algebra_identity":
        return _classify_algebra_scene(title, body, scene_index)

    t = title.lower()
    b = body.lower()
    combined = f"{t} {b}"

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
    return "generic_explainer"


def _extract_title(text: str) -> str:
    m = VIDEO_TITLE_RE.search(text)
    if m and m.group(1):
        return m.group(1).strip()[:90]
    first_heading = re.search(r"^\s*#\s+(.+?)\s*$", text, re.MULTILINE)
    if first_heading and first_heading.group(1):
        t = first_heading.group(1).strip()
        if not re.match(r"scene\s+\d+", t, re.IGNORECASE):
            return t[:90]
    first_line = next((l.strip() for l in text.splitlines() if l.strip()), "Manim Video")
    return first_line[:64].rstrip(".")


def parse_script(prompt: str) -> ParsedScript:
    """Parse a prompt into either a multi-scene ParsedScript or a 1-scene marker."""
    text = prompt.replace("\r\n", "\n").strip()
    text = _strip_meta_sections(text)
    matches = list(SCENE_HEADER_RE.finditer(text))

    if len(matches) < 2:
        return ParsedScript(title=_extract_title(text), is_multi_scene=False, scenes=[])

    title = _extract_title(text)
    algebra_variant = _detect_algebra_identity(text)
    doc_topic = "algebra_identity" if algebra_variant else None
    doc_is_matrices = (not doc_topic) and bool(re.search(r"\bmatrix\b|\bmatrices\b", text, re.IGNORECASE))
    doc_is_charts = (not doc_topic) and bool(
        re.search(r"\b(bar graph|line graph|pie chart|pictograph)\b", text, re.IGNORECASE)
    )
    doc_params = _extract_params(text)
    if algebra_variant:
        doc_params["identity"] = algebra_variant

    scenes: list[ParsedScene] = []

    for idx, match in enumerate(matches[:MAX_SCRIPT_SCENES]):
        scene_num_str = match.group(1) or match.group(3) or str(idx + 1)
        scene_title_raw = match.group(2) or match.group(4) or f"Scene {idx + 1}"
        scene_num = int(scene_num_str)
        scene_title = scene_title_raw.strip().rstrip("#").strip()[:96]
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        raw_body = text[start:end].strip()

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
        )

        # Keep clean keywords for summary scenes
        keywords = [b.rstrip(".") for b in bullets] if "summary" in kind else []

        scenes.append(
            ParsedScene(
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
            )
        )

    return ParsedScript(title=title, is_multi_scene=True, scenes=scenes)


def count_detected_scenes(prompt: str) -> int:
    text = _strip_meta_sections(prompt.replace("\r\n", "\n").strip())
    matches = list(SCENE_HEADER_RE.finditer(text))
    return min(MAX_SCRIPT_SCENES, len(matches)) if len(matches) >= 2 else 1
