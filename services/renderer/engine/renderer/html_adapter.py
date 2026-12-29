"""Self-contained deterministic HTML/CSS/SVG scene renderer adapter (optional Edge/Playwright capture)."""

from __future__ import annotations

import html
import json
import shutil
import subprocess
from pathlib import Path

from engine.ir.dsl_v2 import SceneV2
from engine.nlp.knowledge_loader import get_knowledge_base


def detect_browser_capture_backend() -> str | None:
    """Detect optional headless browser capture runtime (no mandatory Chromium bloat)."""
    import importlib.util

    if importlib.util.find_spec("playwright") is not None:
        return "playwright"
    edge_candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for cand in edge_candidates:
        if cand and Path(cand).is_file():
            return "edge_headless"
    return None


def build_scene_html_document(scene: SceneV2, width: int = 1280, height: int = 720) -> str:
    """Generate a deterministic self-contained HTML/CSS/SVG scene supporting window.__seekTo(tSec)."""
    kb = get_knowledge_base()
    env = kb.environments_by_id.get(scene.environment) or kb.environments_by_id.get("clean_math") or {}
    sky_top = env.get("skyTop", "#F8FAFC")
    sky_bottom = env.get("skyBottom", "#E2E8F0")
    text_color = env.get("textColor", "#0F172A")
    ground_color = env.get("groundColor", "#94A3B8")

    payload = json.dumps(scene.model_dump(mode="json"), ensure_ascii=False)
    title_safe = html.escape(scene.title)

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{title_safe}</title>
<style>
  html, body {{
    margin: 0; padding: 0; width: {width}px; height: {height}px; overflow: hidden;
    font-family: "Noto Sans Telugu", "Noto Sans", system-ui, sans-serif;
    background: linear-gradient(180deg, {sky_top} 0%, {sky_bottom} 100%);
    color: {text_color};
  }}
  #stage {{ position: relative; width: 100%; height: 100%; }}
  #ground {{ position: absolute; left: 0; right: 0; bottom: 0; height: 18%; background: {ground_color}; }}
  #title {{ position: absolute; top: 28px; left: 40px; right: 40px; text-align: center; font-size: {max(22, int(height * 0.048))}px; font-weight: 700; }}
  #caption {{ position: absolute; bottom: 22px; left: 60px; right: 60px; text-align: center; font-size: {max(16, int(height * 0.028))}px; background: rgba(15,23,42,0.72); color: #fff; padding: 8px 16px; border-radius: 10px; }}
  .actor {{ position: absolute; transform-origin: center center; display: flex; flex-direction: column; align-items: center; justify-content: center; }}
  .badge {{ padding: 6px 12px; border-radius: 999px; background: rgba(255,255,255,0.92); color: #0F172A; font-size: 15px; font-weight: 600; box-shadow: 0 2px 8px rgba(0,0,0,0.12); }}
</style>
</head>
<body>
<div id="stage">
  <div id="ground"></div>
  <div id="title">{title_safe}</div>
  <div id="actors"></div>
  <div id="caption"></div>
</div>
<script>
const SCENE = {payload};
const W = {width}, H = {height};
const actorsEl = document.getElementById("actors");
const captionEl = document.getElementById("caption");
function toPx(pos) {{
  return [W * 0.5 + (pos[0] / 7.1) * (W * 0.45), H * 0.52 - (pos[1] / 4.0) * (H * 0.42)];
}}
const nodes = SCENE.objects.map((o) => {{
  const el = document.createElement("div");
  el.className = "actor";
  const dot = document.createElement("div");
  dot.style.width = Math.max(36, Math.round(54 * (o.transform.scale || 1))) + "px";
  dot.style.height = dot.style.width;
  dot.style.borderRadius = o.assetId === "square" || o.assetId === "box" ? "10px" : "50%";
  dot.style.background = o.color || "#3B82F6";
  dot.style.border = "3px solid rgba(15,23,42,0.18)";
  el.appendChild(dot);
  if (o.label) {{
    const lbl = document.createElement("div");
    lbl.className = "badge";
    lbl.style.marginTop = "6px";
    lbl.textContent = o.label;
    el.appendChild(lbl);
  }}
  actorsEl.appendChild(el);
  return {{ o, el }};
}});
window.__seekTo = function(tSec) {{
  const p = Math.max(0, Math.min(1, tSec / Math.max(0.1, SCENE.durationSec || 3)));
  for (const {{ o, el }} of nodes) {{
    const [px, py] = toPx(o.transform.position || [0,0,0]);
    const fade = Math.min(1, Math.max(0, (tSec - (o.visibleFromSec || 0)) / 0.5));
    const bob = Math.sin(p * Math.PI * 2) * 4;
    el.style.left = px + "px";
    el.style.top = (py + bob) + "px";
    el.style.opacity = String(fade * (o.transform.opacity ?? 1));
    el.style.transform = `translate(-50%, -50%) rotate(${{o.transform.rotationDeg || 0}}deg)`;
  }}
  const cue = (SCENE.subtitles || []).find((s) => tSec >= s.startSec && tSec <= s.endSec);
  captionEl.textContent = cue ? cue.text : (SCENE.narration || "");
  captionEl.style.display = captionEl.textContent ? "block" : "none";
}};
window.__seekTo(0);
</script>
</body>
</html>
"""


def render_html_scene_if_available(
    scene: SceneV2,
    out_mp4: Path,
    work_dir: Path,
    *,
    width: int = 1280,
    height: int = 720,
    fps: int = 30,
) -> tuple[bool, str]:
    """Capture HTML/CSS/JS scene frames via Playwright if installed, else return clean fallback signal."""
    backend = detect_browser_capture_backend()
    html_path = work_dir / f"{scene.id}.html"
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(build_scene_html_document(scene, width=width, height=height), encoding="utf-8")

    if backend != "playwright":
        return False, f"HTML adapter wrote {html_path.name}; Playwright not installed — routing to Manim/SVG low-RAM adapter."

    try:
        from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]
    except Exception:
        return False, "Playwright unavailable — routing to Manim/SVG low-RAM adapter."

    frames_dir = work_dir / f"frames_{scene.id}"
    frames_dir.mkdir(parents=True, exist_ok=True)
    total_frames = max(1, int(round(scene.durationSec * fps)))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        page.goto(html_path.resolve().as_uri())
        for i in range(total_frames):
            page.evaluate(f"window.__seekTo({i / fps:.4f})")
            page.screenshot(path=str(frames_dir / f"f_{i:05d}.png"))
        browser.close()

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False, "FFmpeg missing."
    proc = subprocess.run(
        [
            ffmpeg, "-y",
            "-framerate", str(fps),
            "-i", str(frames_dir / "f_%05d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(out_mp4),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    return (proc.returncode == 0 and out_mp4.is_file()), proc.stderr[-400:] if proc.returncode != 0 else "playwright_ok"
