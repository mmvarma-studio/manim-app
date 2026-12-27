"""CLI runner to render and ffprobe-verify the 5 milestone prompts end-to-end."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.encoder import probe_video
from app.runner import render_scene_to_mp4
from app.scene_ir import SceneIR

IR_DIR = ROOT / "storage" / "milestone_ir"
OUT_DIR = ROOT / "storage" / "milestone"


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ir_files = sorted(IR_DIR.glob("*.json"))
    if not ir_files:
        print(f"No SceneIR JSON files found in {IR_DIR}", file=sys.stderr)
        return 1

    results = []
    for ir_file in ir_files:
        slug = ir_file.stem
        raw = json.loads(ir_file.read_text(encoding="utf-8"))
        scene_ir = SceneIR.model_validate(raw)
        out_mp4 = OUT_DIR / f"{slug}.mp4"
        print(f"[RENDER] {slug}: {scene_ir.prompt!r} ...", flush=True)
        render_scene_to_mp4(f"milestone_{slug}", scene_ir, out_mp4, timeout_sec=180)
        info = probe_video(out_mp4)
        results.append((slug, info))
        print(
            f"  [OK] {out_mp4.name} | {info['codec']} {info['pix_fmt']} "
            f"{info['width']}x{info['height']} @ {info['fps']}fps | "
            f"{info['duration_sec']}s | {info['size_bytes']} bytes",
            flush=True,
        )

    print(f"\nAll {len(results)} milestone MP4 videos rendered and verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
