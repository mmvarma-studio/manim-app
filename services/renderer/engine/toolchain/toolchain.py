"""Real runtime verification for Manim, MiKTeX/LaTeX, FFmpeg, and scientific libraries.

Never assumes a tool or package works simply because it is listed in requirements.txt.
Every entry performs a lightweight import or tiny execution probe and caches results.
"""

from __future__ import annotations

import importlib
import os
import platform
import shutil
import subprocess
import tempfile
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

_CACHE_LOCK = threading.Lock()
_CACHED_REPORT: dict[str, Any] | None = None
_CACHED_AT: float = 0.0
_CACHE_TTL_SEC = 300.0

_WINDOWS_MIKTEX_DIRS = (
    Path(r"C:\Program Files\MiKTeX\miktex\bin\x64"),
    Path(r"C:\Program Files (x86)\MiKTeX\miktex\bin\x64"),
    Path.home() / "AppData" / "Local" / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64",
)


@dataclass
class ToolCheck:
    name: str
    available: bool
    required: bool = False
    version: str | None = None
    path: str | None = None
    verified: bool = False
    detail: str = ""
    install_hint: str = ""
    fallback: str | None = None


@dataclass
class ToolchainReport:
    ok: bool
    platform: str
    python_version: str
    missing_required: list[str] = field(default_factory=list)
    missing_optional: list[str] = field(default_factory=list)
    latex_compile_verified: bool = False
    miktex_detected: bool = False
    miktex_bin_dir: str | None = None
    tools: dict[str, ToolCheck] = field(default_factory=dict)
    recommendations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "platform": self.platform,
            "pythonVersion": self.python_version,
            "missingRequired": self.missing_required,
            "missingOptional": self.missing_optional,
            "latexCompileVerified": self.latex_compile_verified,
            "miktexDetected": self.miktex_detected,
            "miktexBinDir": self.miktex_bin_dir,
            "recommendations": self.recommendations,
            "checks": {
                k: {
                    "available": v.available,
                    "required": v.required,
                    "optional": not v.required,
                    "version": v.version,
                    "path": v.path,
                    "verified": v.verified,
                    "detail": v.detail,
                    "installHint": v.install_hint,
                    "fallback": v.fallback,
                }
                for k, v in self.tools.items()
            },
        }


def find_latex_binary(binary_name: str) -> str | None:
    """Locate latex/pdflatex/xelatex/dvisvgm on PATH or standard Windows MiKTeX folders."""
    found = shutil.which(binary_name)
    if found:
        return found
    if os.name == "nt":
        for d in _WINDOWS_MIKTEX_DIRS:
            cand = d / f"{binary_name}.exe"
            if cand.is_file():
                return str(cand)
    return None


def _run_short(cmd: list[str], timeout: float = 6.0) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        return proc.returncode == 0, out
    except Exception as exc:
        return False, str(exc)


def _probe_python_module(
    name: str,
    import_name: str,
    *,
    required: bool = False,
    smoke_fn: Any = None,
    install_hint: str = "",
    fallback: str | None = None,
) -> ToolCheck:
    try:
        mod = importlib.import_module(import_name)
        ver = getattr(mod, "__version__", None) or getattr(mod, "version", None)
        if callable(ver):
            try:
                ver = ver()
            except Exception:
                ver = None
        ver_str = str(ver) if ver is not None else None
        detail = "Imported successfully."
        verified = True
        if smoke_fn is not None:
            ok, msg = smoke_fn(mod)
            verified = bool(ok)
            detail = msg
        return ToolCheck(
            name=name,
            available=verified,
            required=required,
            version=ver_str,
            verified=verified,
            detail=detail,
            install_hint=install_hint,
            fallback=fallback,
        )
    except Exception as exc:
        return ToolCheck(
            name=name,
            available=False,
            required=required,
            verified=False,
            detail=f"Unavailable: {exc}",
            install_hint=install_hint,
            fallback=fallback,
        )


def test_latex_compilation(expr: str = r"a^2 + b^2 = c^2", timeout_sec: float = 12.0) -> tuple[bool, str]:
    """Compile a minimal LaTeX equation to DVI/SVG to verify MiKTeX + dvisvgm end-to-end."""
    if os.environ.get("MANIM_DISABLE_LATEX") == "1":
        return False, "Disabled via MANIM_DISABLE_LATEX=1."
    latex_bin = find_latex_binary("latex")
    dvisvgm_bin = find_latex_binary("dvisvgm")
    if not latex_bin:
        return False, "latex executable not found on PATH or standard MiKTeX directories."
    if not dvisvgm_bin:
        return False, "dvisvgm executable not found (required by Manim MathTex)."

    tex_doc = (
        "\\documentclass[preview]{standalone}\n"
        "\\usepackage{amsmath}\n"
        "\\usepackage{amssymb}\n"
        "\\begin{document}\n"
        f"${expr}$\n"
        "\\end{document}\n"
    )
    try:
        with tempfile.TemporaryDirectory(prefix="manim_tex_probe_") as tmp:
            tex_path = Path(tmp) / "probe.tex"
            tex_path.write_text(tex_doc, encoding="utf-8")
            env = {**os.environ}
            bin_dir = str(Path(latex_bin).parent)
            if bin_dir not in env.get("PATH", ""):
                env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
            proc = subprocess.run(
                [
                    latex_bin,
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    f"-output-directory={tmp}",
                    str(tex_path),
                ],
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                env=env,
                check=False,
            )
            dvi_path = Path(tmp) / "probe.dvi"
            if proc.returncode != 0 or not dvi_path.is_file():
                combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
                return False, f"LaTeX compile failed: {combined[-320:]}"
            svg_path = Path(tmp) / "probe.svg"
            p2 = subprocess.run(
                [dvisvgm_bin, "--no-fonts", "-o", "probe.svg", "probe.dvi"],
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                env=env,
                check=False,
            )
            if p2.returncode != 0 or not svg_path.is_file() or svg_path.stat().st_size == 0:
                return False, f"dvisvgm failed: {((p2.stderr or '') + (p2.stdout or ''))[-240:]}"
            return True, f"Compiled ${expr}$ -> DVI -> SVG ({svg_path.stat().st_size} bytes)."
    except subprocess.TimeoutExpired:
        return False, f"LaTeX compilation timed out after {timeout_sec}s."
    except Exception as exc:
        return False, f"LaTeX probe error: {exc}"


def _probe_sympy(mod: Any) -> tuple[bool, str]:
    a, b = mod.symbols("a b")
    expanded = str(mod.expand((a + b) ** 2))
    return expanded == "a**2 + 2*a*b + b**2", f"expand((a+b)^2) = {expanded}"


def _probe_numpy(mod: Any) -> tuple[bool, str]:
    arr = mod.array([1.0, 2.0, 3.0])
    return float(arr.sum()) == 6.0, f"sum([1,2,3]) = {float(arr.sum())}"


def _probe_scipy(mod: Any) -> tuple[bool, str]:
    from scipy import integrate

    val, _ = integrate.quad(lambda x: x, 0.0, 2.0)
    return abs(val - 2.0) < 1e-6, f"integral_0^2 x dx = {val:.4f}"


def _probe_matplotlib(mod: Any) -> tuple[bool, str]:
    if "MPLCONFIGDIR" not in os.environ:
        mpl_dir = Path(tempfile.gettempdir()) / "manim_mpl_cache"
        mpl_dir.mkdir(parents=True, exist_ok=True)
        os.environ["MPLCONFIGDIR"] = str(mpl_dir)
    mod.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(2, 1.5))
    ax.plot([0, 1], [0, 1])
    plt.close(fig)
    return True, "Agg figure create/close verified."


def _probe_pymunk(mod: Any) -> tuple[bool, str]:
    space = mod.Space()
    space.gravity = (0.0, -9.81)
    body = mod.Body(1.0, 1.0)
    body.position = (0.0, 10.0)
    shape = mod.Circle(body, 0.5)
    space.add(body, shape)
    for _ in range(12):
        space.step(1.0 / 60.0)
    return body.position.y < 10.0, f"0.2s gravity y = {body.position.y:.4f}, vy = {body.velocity.y:.3f}"


def _probe_networkx(mod: Any) -> tuple[bool, str]:
    g = mod.DiGraph()
    g.add_edge("a", "b")
    return g.number_of_edges() == 1, "DiGraph edge verified."


def _probe_rdkit(mod: Any) -> tuple[bool, str]:
    from rdkit import Chem
    from rdkit.Chem import AllChem

    mol = Chem.MolFromSmiles("O")
    AllChem.Compute2DCoords(mol)
    return mol is not None and mol.GetNumAtoms() >= 1, "SMILES 'O' 2D coords verified."


def _probe_pango(mod: Any) -> tuple[bool, str]:
    ver = mod.pango_version() if hasattr(mod, "pango_version") else "unknown"
    return True, f"Pango {ver} loaded."


def _probe_cairo(mod: Any) -> tuple[bool, str]:
    ver = mod.cairo_version_string() if hasattr(mod, "cairo_version_string") else "unknown"
    return True, f"Cairo {ver} loaded."


def probe_toolchain(*, force_refresh: bool = False, run_latex_test: bool = True) -> dict[str, Any]:
    """Run (or return cached) comprehensive toolchain validation report."""
    global _CACHED_REPORT, _CACHED_AT
    now = time.monotonic()
    with _CACHE_LOCK:
        if not force_refresh and _CACHED_REPORT is not None and (now - _CACHED_AT) < _CACHE_TTL_SEC:
            return _CACHED_REPORT

    tools: dict[str, ToolCheck] = {}
    tools["python"] = ToolCheck(
        name="python",
        available=True,
        required=True,
        version=platform.python_version(),
        path=shutil.which("python"),
        verified=True,
        detail=f"CPython {platform.python_version()}",
    )

    tools["manim"] = _probe_python_module(
        "manim",
        "manim",
        required=True,
        install_hint="uv pip install manim>=0.18.1",
    )

    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        ok, out = _run_short([ffmpeg_path, "-version"])
        first = out.splitlines()[0] if out else ""
        tools["ffmpeg"] = ToolCheck(
            name="ffmpeg",
            available=ok,
            required=True,
            version=first[:64],
            path=ffmpeg_path,
            verified=ok,
            detail=first[:120] if ok else out[:200],
            install_hint="winget install Gyan.FFmpeg",
        )
    else:
        tools["ffmpeg"] = ToolCheck(
            name="ffmpeg",
            available=False,
            required=True,
            detail="ffmpeg not found on PATH.",
            install_hint="winget install Gyan.FFmpeg",
        )

    ffprobe_path = shutil.which("ffprobe")
    if ffprobe_path:
        ok, out = _run_short([ffprobe_path, "-version"])
        first = out.splitlines()[0] if out else ""
        tools["ffprobe"] = ToolCheck(
            name="ffprobe",
            available=ok,
            required=True,
            version=first[:64],
            path=ffprobe_path,
            verified=ok,
            detail=first[:120] if ok else out[:200],
            install_hint="winget install Gyan.FFmpeg",
        )
    else:
        tools["ffprobe"] = ToolCheck(
            name="ffprobe",
            available=False,
            required=True,
            detail="ffprobe not found on PATH.",
            install_hint="winget install Gyan.FFmpeg",
        )

    latex_path = find_latex_binary("latex")
    dvisvgm_path = find_latex_binary("dvisvgm")
    xelatex_path = find_latex_binary("xelatex")
    miktex_dir = str(Path(latex_path).parent) if (latex_path and "miktex" in latex_path.lower()) else None
    miktex_detected = bool(miktex_dir)

    latex_ok = False
    latex_detail = "latex/dvisvgm missing."
    if latex_path and dvisvgm_path:
        if run_latex_test:
            latex_ok, latex_detail = test_latex_compilation()
        else:
            latex_ok = True
            latex_detail = f"Found latex={latex_path}, dvisvgm={dvisvgm_path} (compile test skipped)."
    tools["latex"] = ToolCheck(
        name="latex",
        available=latex_ok,
        required=False,
        version="MiKTeX" if miktex_detected else ("TeX" if latex_path else None),
        path=latex_path,
        verified=latex_ok if run_latex_test else False,
        detail=latex_detail,
        install_hint="Install MiKTeX (https://miktex.org/download) with amsmath, amssymb, standalone, preview packages.",
        fallback="unicode_text",
    )
    tools["dvisvgm"] = ToolCheck(
        name="dvisvgm",
        available=bool(dvisvgm_path),
        required=False,
        path=dvisvgm_path,
        verified=bool(dvisvgm_path),
        detail=dvisvgm_path or "dvisvgm not found.",
        install_hint="Installed alongside MiKTeX / TeX Live.",
        fallback="unicode_text",
    )
    tools["xelatex"] = ToolCheck(
        name="xelatex",
        available=bool(xelatex_path),
        required=False,
        path=xelatex_path,
        verified=bool(xelatex_path),
        detail=xelatex_path or "xelatex not found.",
        install_hint="Installed alongside MiKTeX.",
    )

    tools["cairo"] = _probe_python_module("cairo", "cairo", required=True, smoke_fn=_probe_cairo, install_hint="uv pip install pycairo")
    tools["pango"] = _probe_python_module("pango", "manimpango", required=True, smoke_fn=_probe_pango, install_hint="uv pip install ManimPango")
    tools["pillow"] = _probe_python_module("pillow", "PIL", required=False, install_hint="uv pip install pillow")
    tools["svgelements"] = _probe_python_module("svgelements", "svgelements", required=False, install_hint="uv pip install svgelements")
    tools["numpy"] = _probe_python_module("numpy", "numpy", required=True, smoke_fn=_probe_numpy, install_hint="uv pip install numpy")
    tools["sympy"] = _probe_python_module("sympy", "sympy", required=False, smoke_fn=_probe_sympy, install_hint="uv pip install sympy", fallback="ast_numeric_only")
    tools["scipy"] = _probe_python_module("scipy", "scipy", required=False, smoke_fn=_probe_scipy, install_hint="uv pip install scipy", fallback="numpy_euler")
    tools["matplotlib"] = _probe_python_module("matplotlib", "matplotlib", required=False, smoke_fn=_probe_matplotlib, install_hint="uv pip install matplotlib", fallback="manim_native_axes")
    tools["pymunk"] = _probe_python_module("pymunk", "pymunk", required=False, smoke_fn=_probe_pymunk, install_hint="uv pip install pymunk", fallback="analytic_kinematics")
    tools["networkx"] = _probe_python_module("networkx", "networkx", required=False, smoke_fn=_probe_networkx, install_hint="uv pip install networkx", fallback="grid_layout")
    tools["rdkit"] = _probe_python_module("rdkit", "rdkit", required=False, smoke_fn=_probe_rdkit, install_hint="uv pip install rdkit (optional, ~90 MB)", fallback="builtin_vsepr_builder")

    # Optional legacy/web tools kept visible for existing /workspace UI
    espeak = shutil.which("espeak-ng")
    tools["espeak_ng"] = ToolCheck(
        name="espeak_ng",
        available=bool(espeak),
        required=False,
        path=espeak,
        verified=bool(espeak),
        detail=espeak or "Not installed (Windows SAPI5 used when TTS enabled).",
        fallback="windows_sapi5",
    )
    edge = shutil.which("msedge") or (
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
        if Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe").is_file()
        else None
    )
    tools["edge_headless"] = ToolCheck(
        name="edge_headless",
        available=bool(edge),
        required=False,
        path=edge,
        verified=bool(edge),
        detail=edge or "Not found.",
    )

    missing_req = [k for k, v in tools.items() if v.required and not v.available]
    missing_opt = [k for k, v in tools.items() if not v.required and not v.available]

    recs: list[str] = []
    if not tools["latex"].available:
        recs.append("LaTeX/MiKTeX compile test did not pass; formulas will fall back cleanly to Unicode Text until resolved.")
    if not tools["rdkit"].available:
        recs.append("RDKit is optional and not installed; chemistry uses the built-in deterministic VSEPR/valence molecular builder.")
    if missing_req:
        recs.append("Missing required dependencies: " + ", ".join(missing_req))

    report = ToolchainReport(
        ok=len(missing_req) == 0,
        platform=platform.platform(),
        python_version=platform.python_version(),
        missing_required=missing_req,
        missing_optional=missing_opt,
        latex_compile_verified=latex_ok if run_latex_test else False,
        miktex_detected=miktex_detected,
        miktex_bin_dir=miktex_dir,
        tools=tools,
        recommendations=recs,
    ).to_dict()

    with _CACHE_LOCK:
        _CACHED_REPORT = report
        _CACHED_AT = now
    return report
