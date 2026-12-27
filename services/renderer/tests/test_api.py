"""FastAPI endpoint tests for health, validation, auth, and safe IDs."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

IR_DIR = Path(__file__).resolve().parents[1] / "storage" / "milestone_ir"
client = TestClient(app)


def test_health_endpoint() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["ffmpegAvailable"] is True
    assert "maxConcurrentRenders" in body


def test_rejects_invalid_scene_ir() -> None:
    res = client.post("/render/jobs", json={"jobId": "bad_1", "sceneIR": {"version": "9.9"}})
    assert res.status_code == 422


def test_rejects_path_traversal_job_id() -> None:
    res = client.get("/render/jobs/..%2Fsecret")
    assert res.status_code in {400, 404}


def test_api_key_enforcement(monkeypatch) -> None:
    monkeypatch.setenv("RENDERER_API_KEY", "test-secret-key")
    sample = json.loads((IR_DIR / "01_blue_circle.json").read_text(encoding="utf-8"))
    res_no_key = client.post("/render/jobs", json={"jobId": "auth_check_1", "sceneIR": sample})
    assert res_no_key.status_code == 401
    res_bad_key = client.post(
        "/render/jobs",
        json={"jobId": "auth_check_1", "sceneIR": sample},
        headers={"X-Renderer-Api-Key": "wrong"},
    )
    assert res_bad_key.status_code == 401
