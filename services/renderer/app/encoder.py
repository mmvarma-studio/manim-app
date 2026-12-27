"""FFmpeg video encoder and ffprobe verifier for web-ready MP4 output."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


class EncodingError(RuntimeError):
    """Raised when FFmpeg encoding or probing fails."""


def encode_mp4(
    input_video: Path,
    output_mp4: Path,
    *,
    width: int,
    height: int,
    fps: int,
    background_hex: str = "#0F172A",
    timeout_sec: int = 90,
) -> Path:
    """Re-encode raw Manim video to web-compatible H.264/yuv420p MP4 with faststart."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise EncodingError("ffmpeg is not installed or not on PATH.")

    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    bg_ffmpeg = f"0x{background_hex.lstrip('#')}"
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color={bg_ffmpeg},"
        f"fps={fps}"
    )

    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(input_video),
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "23",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-an",
        str(output_mp4),
    ]

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        check=False,
    )
    if proc.returncode != 0 or not output_mp4.exists() or output_mp4.stat().st_size == 0:
        raise EncodingError(
            f"FFmpeg failed (exit {proc.returncode}): {proc.stderr[-800:]}"
        )
    return output_mp4


def probe_video(mp4_path: Path) -> dict[str, Any]:
    """Inspect a rendered MP4 using ffprobe and return structured metadata."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise EncodingError("ffprobe is not installed or not on PATH.")

    cmd = [
        ffprobe,
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_frames",
        "-show_entries",
        "format=duration,size",
        "-of",
        "json",
        str(mp4_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
    if proc.returncode != 0:
        raise EncodingError(f"ffprobe failed: {proc.stderr[-400:]}")

    data = json.loads(proc.stdout)
    streams = data.get("streams") or []
    fmt = data.get("format") or {}
    if not streams:
        raise EncodingError(f"No video stream found in {mp4_path}")

    s = streams[0]
    fps_raw = s.get("r_frame_rate", "0/1")
    num, den = (fps_raw.split("/") + ["1"])[:2]
    fps_val = round(float(num) / max(float(den), 1.0), 2)

    return {
        "path": str(mp4_path),
        "codec": s.get("codec_name"),
        "pix_fmt": s.get("pix_fmt"),
        "width": int(s.get("width", 0)),
        "height": int(s.get("height", 0)),
        "fps": fps_val,
        "duration_sec": round(float(fmt.get("duration", 0.0)), 2),
        "size_bytes": int(fmt.get("size", 0)),
    }
