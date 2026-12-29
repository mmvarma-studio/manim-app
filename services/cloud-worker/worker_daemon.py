"""Non-Docker Linux Cloud Worker Daemon for Universal Animation Ecosystem.

Polls the hosted web app's durable D1/SQLite lease queue (`/api/worker/claim`),
executes the shared deterministic `services/renderer` engine (strictly no-AI,
custom Python HARD-DISABLED), uploads MP4/thumbnail/subtitles to R2 via the
worker upload endpoint, and handles heartbeats, cancellations, and safe retries.
"""

from __future__ import annotations

import json
import os
import signal
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

# Hard-enforce zero custom Python execution on shared cloud workers
os.environ["ALLOW_CUSTOM_PYTHON"] = "false"

RENDERER_ROOT = Path(__file__).resolve().parents[1] / "renderer"
if str(RENDERER_ROOT) not in sys.path:
    sys.path.insert(0, str(RENDERER_ROOT))

from engine.ir.dsl_v2 import SceneDslV2
from engine.planner.universal_planner import plan_prompt_to_dsl_v2
from engine.renderer.dsl_v2_renderer import render_dsl_v2_to_video
from engine.telemetry import classify_error, collect_system_metrics
from engine.tts import synthesize_narration_wav

_STOP = threading.Event()


def _handle_sig(_sig: int, _frame: Any) -> None:
    _STOP.set()


def _http_json(url: str, api_key: str, payload: dict[str, Any], timeout: int = 30) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-Worker-Api-Key": api_key,
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_upload(url: str, api_key: str, file_path: Path, content_type: str, timeout: int = 120) -> dict[str, Any]:
    body = file_path.read_bytes()
    req = urllib.request.Request(
        url,
        data=body,
        method="PUT",
        headers={
            "Content-Type": content_type,
            "X-Worker-Api-Key": api_key,
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def process_claimed_job(
    base_url: str,
    api_key: str,
    worker_id: str,
    job: dict[str, Any],
    cache_dir: Path,
) -> dict[str, Any]:
    job_id = str(job["id"])
    cancel_flag = threading.Event()
    stop_hb = threading.Event()

    def _heartbeat_loop() -> None:
        while not stop_hb.wait(20.0):
            try:
                hb = _http_json(
                    f"{base_url}/api/worker/heartbeat",
                    api_key,
                    {"jobId": job_id, "workerId": worker_id, "status": "rendering"},
                    timeout=15,
                )
                if hb.get("cancelRequested"):
                    cancel_flag.set()
            except Exception:
                pass

    hb_thread = threading.Thread(target=_heartbeat_loop, daemon=True)
    hb_thread.start()
    t0 = time.monotonic()

    try:
        raw_payload = json.loads(job.get("payloadJson") or job.get("payload_json") or "{}")
        if "dsl" in raw_payload and isinstance(raw_payload["dsl"], dict):
            dsl = SceneDslV2.model_validate(raw_payload["dsl"])
        else:
            prompt = str(raw_payload.get("prompt", "")).strip()
            preset = str(raw_payload.get("preset", "1080p30"))
            width, height, fps = (854, 480, 15) if preset == "480p15" else ((1280, 720, 30) if preset == "720p30" else (1920, 1080, 30))
            dsl = plan_prompt_to_dsl_v2(prompt, export_profile={"width": width, "height": height, "fps": fps})

        with tempfile.TemporaryDirectory(prefix=f"cloud_job_{job_id}_") as tmp:
            work_dir = Path(tmp)
            out_video = work_dir / f"{job_id}.{dsl.exportProfile.format}"
            narration_wavs: list[tuple[float, Path]] = []
            if raw_payload.get("synthesizeTts"):
                offset = 0.0
                for idx, sc in enumerate(dsl.scenes):
                    if sc.narration.strip():
                        wp = work_dir / f"tts_{idx:02d}.wav"
                        synthesize_narration_wav(sc.narration, wp, language=dsl.language, fallback_duration_sec=sc.durationSec)
                        narration_wavs.append((offset, wp))
                    offset += sc.durationSec

            if cancel_flag.is_set():
                raise RuntimeError("Job cancelled before render started.")

            res = render_dsl_v2_to_video(dsl, out_video, cache_dir=cache_dir, work_dir=work_dir / "render", narration_wavs=narration_wavs)

            # Upload video, thumbnail, subtitles
            video_upload = _http_upload(
                f"{base_url}/api/worker/upload/{job_id}/{out_video.name}",
                api_key,
                out_video,
                "video/mp4" if out_video.suffix == ".mp4" else "application/octet-stream",
            )
            thumb_key = None
            if res.get("thumbnailPath"):
                tp = Path(res["thumbnailPath"])
                if tp.is_file():
                    tu = _http_upload(f"{base_url}/api/worker/upload/{job_id}/thumbnail.png", api_key, tp, "image/png")
                    thumb_key = tu.get("storageKey")
            sub_key = None
            if res.get("vttPath"):
                sp = Path(res["vttPath"])
                if sp.is_file():
                    su = _http_upload(f"{base_url}/api/worker/upload/{job_id}/subtitles.vtt", api_key, sp, "text/vtt")
                    sub_key = su.get("storageKey")

        render_time = max(0.01, time.monotonic() - t0)
        metrics = collect_system_metrics(cache_dir)
        result_payload = {
            "storageKey": video_upload.get("storageKey"),
            "thumbnailKey": thumb_key,
            "subtitlesKey": sub_key,
            "durationSec": res.get("durationSec"),
            "sizeBytes": res.get("sizeBytes"),
            "scenesRendered": res.get("scenesRendered"),
            "renderTimeSec": round(render_time, 2),
        }
        _http_json(
            f"{base_url}/api/worker/complete",
            api_key,
            {
                "jobId": job_id,
                "result": result_payload,
                "peakRamMb": round(float(metrics.get("ramUsedGb", 0.0)) * 1024, 1),
                "renderSpeedFps": round((float(res.get("durationSec") or 1.0) * dsl.exportProfile.fps) / render_time, 2),
            },
        )
        return {"ok": True, "jobId": job_id, "result": result_payload}
    except Exception as exc:
        classified = classify_error(exc)
        _http_json(
            f"{base_url}/api/worker/fail",
            api_key,
            {
                "jobId": job_id,
                "errorCode": classified.code,
                "errorMessage": f"{classified.message} | Recovery: {classified.recovery}",
                "retryable": classified.retryable,
            },
        )
        return {"ok": False, "jobId": job_id, "errorCode": classified.code}
    finally:
        stop_hb.set()


def run_forever() -> None:
    base_url = os.environ["CLOUD_WEB_BASE_URL"].rstrip("/")
    api_key = os.environ["WORKER_API_KEY"].strip()
    worker_id = os.environ.get("WORKER_ID", f"linux-worker-{os.getpid()}")
    poll_sec = max(2.0, float(os.environ.get("POLL_INTERVAL_SEC", "5")))
    cache_dir = Path(os.environ.get("WORKER_CACHE_DIR", "/var/lib/manim-worker/scene_cache"))
    cache_dir.mkdir(parents=True, exist_ok=True)

    signal.signal(signal.SIGTERM, _handle_sig)
    signal.signal(signal.SIGINT, _handle_sig)

    print(f"[cloud-worker] Started {worker_id} polling {base_url} (no-AI, ALLOW_CUSTOM_PYTHON=false)")
    while not _STOP.is_set():
        try:
            resp = _http_json(f"{base_url}/api/worker/claim", api_key, {"workerId": worker_id})
            job = resp.get("job")
            if job:
                print(f"[cloud-worker] Claimed job {job.get('id')}")
                outcome = process_claimed_job(base_url, api_key, worker_id, job, cache_dir)
                print(f"[cloud-worker] Finished job {job.get('id')} -> ok={outcome.get('ok')}")
                continue
        except urllib.error.HTTPError as exc:
            print(f"[cloud-worker] HTTP error {exc.code}: {exc.reason}")
        except Exception as exc:
            print(f"[cloud-worker] Poll error: {exc}")
        _STOP.wait(poll_sec)


if __name__ == "__main__":
    run_forever()
