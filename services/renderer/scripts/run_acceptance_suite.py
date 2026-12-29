"""Runs all 9 mandatory acceptance test prompts end-to-end to real H.264 MP4s."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.planner.universal_planner import plan_prompt_to_dsl_v2
from engine.renderer.composer import probe_media
from engine.renderer.dsl_v2_renderer import render_dsl_v2_to_video

ACCEPTANCE_CASES = [
    ("01_math_apples_2plus2", "Explain 2 + 2 using two groups of apples. Show two apples, introduce two more, combine them, count all four and explain the answer.", (1920, 1080, 30)),
    ("02_algebra_a_plus_b_sq", "Explain (a+b)² using a visual square-area demonstration. Show the component areas and derive a² + 2ab + b².", (854, 480, 15)),
    ("03_physics_car_ball", "Show a car moving toward a ball. Explain position, velocity, acceleration and collision using appropriate visual movement.", (854, 480, 15)),
    ("04_gravity_earth", "Explain gravity by showing an object falling toward Earth. Demonstrate the direction of gravitational force.", (854, 480, 15)),
    ("05_chemistry_water_h2o", "Explain how water molecules are formed, showing hydrogen and oxygen atoms and the bonds between them.", (854, 480, 15)),
    ("06_biology_photosynthesis", "Explain photosynthesis using a plant, sunlight, water entering the roots, carbon dioxide and oxygen release.", (854, 480, 15)),
    ("07_graphs_boys_girls", "Compare the number of boys and girls using a clear animated bar chart with labels and values.", (854, 480, 15)),
    ("08_temperature_thermometer", "Explain temperature using a thermometer and show how the reading changes when an object heats up and cools down.", (854, 480, 15)),
    ("09_story_child_tree", "Create a short animated story about a child planting a tree, watering it and watching it grow.", (854, 480, 15)),
]


def main() -> int:
    out_root = ROOT / "generated" / "acceptance_v2"
    cache_dir = ROOT / "generated" / "scene_cache"
    out_root.mkdir(parents=True, exist_ok=True)
    examples_dir = ROOT.parents[1] / "examples"
    examples_dir.mkdir(parents=True, exist_ok=True)

    results = []
    failed = 0
    for slug, prompt, (w, h, fps) in ACCEPTANCE_CASES:
        t0 = time.monotonic()
        print(f"\n=== [{slug}] {w}x{h}@{fps}fps ===")
        try:
            dsl = plan_prompt_to_dsl_v2(prompt, export_profile={"width": w, "height": h, "fps": fps, "format": "mp4"})
            # Save reusable native example project file (.manimproj.json)
            (examples_dir / f"{slug}.manimproj.json").write_text(
                json.dumps(dsl.model_dump(mode="json"), indent=2, ensure_ascii=False), encoding="utf-8"
            )
            out_mp4 = out_root / f"{slug}.mp4"
            res = render_dsl_v2_to_video(dsl, out_mp4, cache_dir=cache_dir, work_dir=out_root / f"work_{slug}")
            probe = probe_media(out_mp4)
            vstreams = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
            astreams = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"]
            elapsed = round(time.monotonic() - t0, 2)
            ok = bool(out_mp4.is_file() and out_mp4.stat().st_size > 5000 and vstreams and dsl.validation.ok)
            entry = {
                "slug": slug,
                "ok": ok,
                "conceptId": dsl.conceptId,
                "validationOk": dsl.validation.ok,
                "fidelity": dsl.validation.fidelity,
                "scenesRendered": res["scenesRendered"],
                "sceneErrors": res["sceneErrors"],
                "videoPath": str(out_mp4),
                "thumbnailPath": res.get("thumbnailPath"),
                "width": vstreams[0].get("width") if vstreams else 0,
                "height": vstreams[0].get("height") if vstreams else 0,
                "videoCodec": vstreams[0].get("codec_name") if vstreams else None,
                "hasAudio": bool(astreams),
                "durationSec": res["durationSec"],
                "sizeBytes": res["sizeBytes"],
                "elapsedSec": elapsed,
            }
            print(f"  -> ok={ok} codec={entry['videoCodec']} {entry['width']}x{entry['height']} dur={entry['durationSec']}s audio={entry['hasAudio']} size={entry['sizeBytes']}B ({elapsed}s)")
            results.append(entry)
            if not ok:
                failed += 1
        except Exception as exc:
            failed += 1
            print(f"  -> FAILED: {exc}")
            results.append({"slug": slug, "ok": False, "error": str(exc)})

    report_path = out_root / "acceptance_report.json"
    report_path.write_text(json.dumps({"passed": len(results) - failed, "failed": failed, "results": results}, indent=2), encoding="utf-8")
    print(f"\nAcceptance Report -> {report_path} ({len(results) - failed}/{len(results)} passed)")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
