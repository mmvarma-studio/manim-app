"""Unit/integration test for the non-Docker Cloud Worker daemon lifecycle."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import worker_daemon  # noqa: E402


def test_worker_daemon_claim_upload_complete_and_fail_retry(tmp_path: Path, monkeypatch) -> None:
    events: list[tuple[str, dict]] = []
    uploads: list[tuple[str, str]] = []

    def fake_http_json(url: str, api_key: str, payload: dict, timeout: int = 30) -> dict:
        assert api_key == "test-worker-secret"
        path = "/" + url.split("://", 1)[1].split("/", 1)[1]
        events.append((path, payload))
        return {"ok": True, "cancelRequested": False}

    def fake_http_upload(url: str, api_key: str, file_path: Path, content_type: str, timeout: int = 120) -> dict:
        assert api_key == "test-worker-secret"
        assert file_path.is_file() and file_path.stat().st_size > 0
        key = "v2/" + url.split("/upload/")[1]
        uploads.append((key, content_type))
        return {"ok": True, "storageKey": key}

    def fake_render(dsl, out_video: Path, cache_dir: Path, work_dir: Path, narration_wavs=None):
        out_video.parent.mkdir(parents=True, exist_ok=True)
        out_video.write_bytes(b"\x00\x00\x00\x18ftypmp42")
        tp = work_dir / "thumbnail.png"
        tp.parent.mkdir(parents=True, exist_ok=True)
        tp.write_bytes(b"\x89PNG\r\n\x1a\n")
        vp = work_dir / "subtitles.vtt"
        vp.write_text("WEBVTT\n", encoding="utf-8")
        return {
            "videoPath": str(out_video),
            "thumbnailPath": str(tp),
            "vttPath": str(vp),
            "durationSec": 4.0,
            "sizeBytes": 12,
            "scenesRendered": len(dsl.scenes),
        }

    monkeypatch.setattr(worker_daemon, "_http_json", fake_http_json)
    monkeypatch.setattr(worker_daemon, "_http_upload", fake_http_upload)
    monkeypatch.setattr(worker_daemon, "render_dsl_v2_to_video", fake_render)

    job = {
        "id": "job_mock_1",
        "payloadJson": json.dumps({"prompt": "Explain 2 + 2 using apples.", "preset": "480p15"}),
    }
    res = worker_daemon.process_claimed_job(
        "https://example.invalid", "test-worker-secret", "worker-test", job, tmp_path / "cache"
    )
    assert res["ok"] is True, f"res={res} events={events}"
    assert any(p == "/api/worker/complete" for p, _ in events)
    assert any(k.endswith(".mp4") for k, _ in uploads)
    assert any(k.endswith("thumbnail.png") for k, _ in uploads)
    assert any(k.endswith("subtitles.vtt") for k, _ in uploads)

    # Verify custom Python is hard-disabled on cloud workers
    import os
    assert os.environ.get("ALLOW_CUSTOM_PYTHON") == "false"

    # Verify retryable failure classification hits /api/worker/fail
    def fail_render(*args, **kwargs):
        raise RuntimeError("Out of memory while rendering")

    monkeypatch.setattr(worker_daemon, "render_dsl_v2_to_video", fail_render)
    events.clear()
    res_fail = worker_daemon.process_claimed_job(
        "https://example.invalid", "test-worker-secret", "worker-test", job, tmp_path / "cache"
    )
    assert res_fail["ok"] is False
    assert res_fail["errorCode"] == "OUT_OF_MEMORY"
    fail_evt = [p for p in events if p[0] == "/api/worker/fail"][0]
    assert fail_evt[1]["retryable"] is True
