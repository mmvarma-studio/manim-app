"""GitHub Actions CLI entrypoint for rendering a single Manim Studio job and uploading to R2."""

from __future__ import annotations

import argparse
import os
import sys
import time
from urllib.parse import urlencode

import httpx

from app.schemas.api import GenerateRequest
from app.workers.job_manager import job_manager

TERMINAL_STATUSES = {"completed", "failed", "cancelled"}


def _webhook_headers(secret: str) -> dict[str, str]:
    return {"X-Render-Webhook-Secret": secret}


def _post_status(
    client: httpx.Client,
    callback_url: str,
    secret: str,
    job_id: str,
    status: str,
    progress: int,
    *,
    error: str | None = None,
    duration_sec: float | None = None,
    width: int | None = None,
    height: int | None = None,
    fps: int | None = None,
) -> None:
    payload: dict[str, object] = {
        "jobId": job_id,
        "status": status,
        "progress": progress,
    }
    if error is not None:
        payload["error"] = error
    if duration_sec is not None:
        payload["durationSec"] = duration_sec
    if width is not None:
        payload["width"] = width
    if height is not None:
        payload["height"] = height
    if fps is not None:
        payload["fps"] = fps
    try:
        client.post(callback_url, json=payload, headers=_webhook_headers(secret), timeout=15.0)
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] webhook status update failed: {exc}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a Manim Studio job for Cloudflare R2.")
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--callback-url", required=True)
    parser.add_argument("--resolution", default="480p", choices=["480p", "720p", "1080p"])
    parser.add_argument("--fps", type=int, default=15)
    parser.add_argument("--style", default="educational")
    args = parser.parse_args()

    secret = os.environ.get("RENDER_WEBHOOK_SECRET", "").strip()
    if not secret:
        print("[error] RENDER_WEBHOOK_SECRET environment variable is required.", file=sys.stderr)
        return 1

    callback_url = args.callback_url.rstrip("/")
    job_id = args.job_id.strip()

    with httpx.Client() as client:
        # 1. Fetch full job payload (prompt + sceneIR) from the Cloudflare Worker.
        fetch_url = f"{callback_url}?{urlencode({'jobId': job_id})}"
        resp = client.get(fetch_url, headers=_webhook_headers(secret), timeout=30.0)
        resp.raise_for_status()
        job_payload = resp.json()

        prompt = str(job_payload.get("prompt") or "").strip()
        if not prompt:
            _post_status(client, callback_url, secret, job_id, "failed", 0, error="Empty prompt.")
            return 1

        resolution = str(job_payload.get("resolution") or args.resolution)
        if resolution not in {"480p", "720p", "1080p"}:
            resolution = "480p"

        fps = int(job_payload.get("fps") or args.fps or 15)
        fps = max(15, min(30, fps))

        style = str(job_payload.get("style") or args.style or "educational")
        if style not in {"default", "educational", "general", "minimal"}:
            style = "educational"

        req = GenerateRequest(
            jobId=job_id,
            prompt=prompt,
            resolution=resolution,  # type: ignore[arg-type]
            fps=fps,
            style=style,  # type: ignore[arg-type]
            sceneIR=job_payload.get("sceneIR"),
        )

        # 2. Enqueue into the exact same Manim Studio job manager used on local dev.
        _post_status(client, callback_url, secret, job_id, "analyzing", 5)
        job_manager.enqueue(req)

        last_snapshot: tuple[str, int] | None = None
        while True:
            state = job_manager.get_job(job_id)
            if not state:
                _post_status(
                    client,
                    callback_url,
                    secret,
                    job_id,
                    "failed",
                    0,
                    error="Job disappeared from renderer worker.",
                )
                return 1

            status = str(state.get("status") or "rendering")
            progress = int(state.get("progress") or 0)
            if (status, progress) != last_snapshot and status != "completed":
                _post_status(
                    client,
                    callback_url,
                    secret,
                    job_id,
                    status,
                    progress,
                    error=str(state.get("error")) if state.get("error") else None,
                    duration_sec=(
                        float(state["durationSec"]) if state.get("durationSec") is not None else None
                    ),
                    width=int(state["width"]) if state.get("width") else None,
                    height=int(state["height"]) if state.get("height") else None,
                    fps=int(state["fps"]) if state.get("fps") else None,
                )
                last_snapshot = (status, progress)

            if status in TERMINAL_STATUSES:
                break
            time.sleep(2.0)

        if status != "completed":
            print(f"[error] Job {job_id} ended with status={status}: {state.get('error')}", file=sys.stderr)
            return 1

        # 3. Upload final MP4 to Cloudflare R2 via the Worker webhook.
        video_path = job_manager.video_file_for(job_id)
        if not video_path or not video_path.exists():
            _post_status(
                client,
                callback_url,
                secret,
                job_id,
                "failed",
                progress,
                error="Rendered MP4 file was not found on disk.",
            )
            return 1

        _post_status(client, callback_url, secret, job_id, "uploading", 95)

        query = urlencode(
            {
                "jobId": job_id,
                "durationSec": state.get("durationSec") or 0,
                "width": state.get("width") or 854,
                "height": state.get("height") or 480,
                "fps": state.get("fps") or fps,
            }
        )
        upload_url = f"{callback_url}?{query}"
        with video_path.open("rb") as fh:
            mp4_bytes = fh.read()

        put_resp = client.put(
            upload_url,
            content=mp4_bytes,
            headers={
                **_webhook_headers(secret),
                "Content-Type": "video/mp4",
            },
            timeout=120.0,
        )
        put_resp.raise_for_status()
        print(f"[ok] Uploaded {job_id}.mp4 ({len(mp4_bytes)} bytes) to Cloudflare R2.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
