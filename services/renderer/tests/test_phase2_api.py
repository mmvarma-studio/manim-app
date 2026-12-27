"""Phase 2 tests for /api/* routes, 10-stage lifecycle, auth, and safe IDs."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_api_generate_rejects_empty_prompt() -> None:
    res = client.post("/api/generate", json={"prompt": ""})
    assert res.status_code == 422


def test_api_generate_rejects_unsafe_job_id() -> None:
    res = client.post("/api/generate", json={"prompt": "blue circle", "jobId": "../bad"})
    assert res.status_code == 400


def test_api_jobs_not_found() -> None:
    assert client.get("/api/jobs/nonexistent_job").status_code == 404
    assert client.get("/api/jobs/nonexistent_job/scenes").status_code == 404
    assert client.post("/api/jobs/nonexistent_job/cancel").status_code == 404
    assert client.post("/api/scenes/nonexistent_scene/regenerate").status_code == 404
    assert client.get("/api/videos/nonexistent_video").status_code == 404


def test_api_key_protection_on_phase2_routes(monkeypatch) -> None:
    monkeypatch.setenv("MANIM_SERVICE_API_KEY", "phase2-secret")
    res = client.post("/api/generate", json={"prompt": "Create a blue circle"})
    assert res.status_code == 401
