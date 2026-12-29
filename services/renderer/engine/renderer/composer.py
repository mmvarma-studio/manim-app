"""FFmpeg multi-scene compositor: concat, audio mix, subtitles, thumbnails & multi-format export."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from engine.audio import ensure_bundled_audio
from engine.ir.dsl_v2 import AudioCue, ExportProfile, SceneDslV2, SubtitleCue


def _fmt_srt_time(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _fmt_vtt_time(sec: float) -> str:
    return _fmt_srt_time(sec).replace(",", ".")


def write_subtitles(dsl: SceneDslV2, out_dir: Path, scene_durations: list[float] | None = None) -> tuple[Path, Path]:
    """Generate synchronized .srt and .vtt subtitle files across all scenes (UTF-8, Telugu safe)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cues: list[tuple[float, float, str]] = []
    offset = 0.0
    for idx, scene in enumerate(dsl.scenes):
        dur = scene_durations[idx] if (scene_durations and idx < len(scene_durations)) else scene.durationSec
        if scene.subtitles:
            for sub in scene.subtitles:
                s = offset + max(0.0, sub.startSec)
                e = offset + min(dur, max(sub.startSec + 0.4, sub.endSec))
                cues.append((s, e, sub.text))
        elif scene.narration.strip():
            cues.append((offset + 0.1, offset + max(0.6, dur - 0.1), scene.narration.strip()))
        offset += dur

    srt_lines = []
    vtt_lines = ["WEBVTT", ""]
    for i, (s, e, txt) in enumerate(cues, start=1):
        srt_lines.append(f"{i}\n{_fmt_srt_time(s)} --> {_fmt_srt_time(e)}\n{txt}\n")
        vtt_lines.append(f"{_fmt_vtt_time(s)} --> {_fmt_vtt_time(e)}\n{txt}\n")

    srt_path = out_dir / "subtitles.srt"
    vtt_path = out_dir / "subtitles.vtt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
    vtt_path.write_text("\n".join(vtt_lines), encoding="utf-8")
    return srt_path, vtt_path


def probe_media(path: Path) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe or not path.is_file():
        return {}
    proc = subprocess.run(
        [ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return {}
    try:
        return json.loads(proc.stdout)
    except Exception:
        return {}


def extract_thumbnail(video_path: Path, out_png: Path, timestamp_sec: float | None = None) -> Path | None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not video_path.is_file():
        return None
    out_png.parent.mkdir(parents=True, exist_ok=True)
    if timestamp_sec is None:
        info = probe_media(video_path)
        dur = float((info.get("format") or {}).get("duration") or 2.0)
        timestamp_sec = round(min(max(0.5, dur * 0.45), max(0.5, dur - 0.2)), 2)
    proc = subprocess.run(
        [ffmpeg, "-y", "-ss", str(timestamp_sec), "-i", str(video_path), "-frames:v", "1", "-q:v", "2", str(out_png)],
        capture_output=True,
        text=True,
        check=False,
    )
    return out_png if proc.returncode == 0 and out_png.is_file() else None


def compose_final_video(
    segment_paths: list[Path],
    dsl: SceneDslV2,
    out_video: Path,
    work_dir: Path,
    *,
    profile: ExportProfile | None = None,
    audio_dir: Path | None = None,
    narration_wavs: list[tuple[float, Path]] | None = None,
    bgm_asset_id: str | None = "ambient_study",
) -> dict[str, Any]:
    """Concatenate rendered scenes, mix audio/SFX/BGM, mux subtitles & encode target format."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found on PATH.")
    if not segment_paths:
        raise ValueError("No scene segments provided for composition.")

    prof = profile or dsl.exportProfile
    work_dir.mkdir(parents=True, exist_ok=True)
    out_video.parent.mkdir(parents=True, exist_ok=True)

    # Probe actual segment durations for accurate subtitle/narration sync
    seg_durations: list[float] = []
    for seg in segment_paths:
        info = probe_media(seg)
        dur = float((info.get("format") or {}).get("duration") or 2.5)
        seg_durations.append(dur)
    total_dur = sum(seg_durations)

    # 1. Concat video segments deterministically via normalized re-encode (safe across Manim/HTML mixes)
    concat_list = work_dir / "concat_list.txt"
    escaped = [f"file '{str(p.resolve()).replace(chr(39), chr(39)+chr(92)+chr(39)+chr(39))}'" for p in segment_paths]
    concat_list.write_text("\n".join(escaped) + "\n", encoding="utf-8")

    stitched_video = work_dir / "stitched_video.mp4"
    scale_filter = (
        f"scale={prof.width}:{prof.height}:force_original_aspect_ratio=decrease,"
        f"pad={prof.width}:{prof.height}:(ow-iw)/2:(oh-ih)/2:color=#F8FAFC,"
        f"fps={prof.fps},format=yuv420p"
    )
    proc = subprocess.run(
        [
            ffmpeg, "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-vf", scale_filter,
            "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-movflags", "+faststart",
            str(stitched_video),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not stitched_video.is_file():
        raise RuntimeError(f"FFmpeg concat failed: {proc.stderr[-500:]}")

    # 2. Subtitles
    srt_path, vtt_path = write_subtitles(dsl, work_dir, seg_durations)

    # 3. Mix audio track (optional SFX + BGM + narration WAVs)
    mixed_audio: Path | None = None
    if prof.includeAudio:
        bundled = ensure_bundled_audio(audio_dir or (Path(__file__).resolve().parents[2] / "assets" / "audio"))
        inputs: list[str] = []
        filter_parts: list[str] = []
        mix_labels: list[str] = []
        idx = 0

        # Background ambient loop (gentle, ducked)
        if bgm_asset_id and bgm_asset_id in bundled:
            inputs.extend(["-stream_loop", "-1", "-i", str(bundled[bgm_asset_id])])
            fade_out_start = max(0.0, total_dur - 1.2)
            filter_parts.append(
                f"[{idx}:a]atrim=0:{total_dur:.2f},volume=0.14,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_start:.2f}:d=1.2[a{idx}]"
            )
            mix_labels.append(f"[a{idx}]")
            idx += 1

        # Scene SFX cues
        offset = 0.0
        for s_i, sc in enumerate(dsl.scenes):
            for cue in sc.audioCues:
                if cue.kind == "sfx" and cue.assetId in bundled and idx < 18:
                    delay_ms = max(0, int((offset + cue.startSec) * 1000))
                    inputs.extend(["-i", str(bundled[cue.assetId])])
                    filter_parts.append(
                        f"[{idx}:a]volume={min(1.0, cue.volume * 0.5):.2f},adelay={delay_ms}|{delay_ms}[a{idx}]"
                    )
                    mix_labels.append(f"[a{idx}]")
                    idx += 1
            offset += seg_durations[s_i] if s_i < len(seg_durations) else sc.durationSec

        # Narration WAVs
        for start_sec, wav_path in (narration_wavs or []):
            if wav_path.is_file() and idx < 32:
                delay_ms = max(0, int(start_sec * 1000))
                inputs.extend(["-i", str(wav_path)])
                filter_parts.append(f"[{idx}:a]volume=0.95,adelay={delay_ms}|{delay_ms}[a{idx}]")
                mix_labels.append(f"[a{idx}]")
                idx += 1

        if mix_labels:
            candidate_audio = work_dir / "mixed_audio.m4a"
            filter_complex = ";".join(filter_parts) + f";{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=2,atrim=0:{total_dur:.2f}[aout]"
            aproc = subprocess.run(
                [ffmpeg, "-y", *inputs, "-filter_complex", filter_complex, "-map", "[aout]", "-c:a", "aac", "-b:a", "128k", str(candidate_audio)],
                capture_output=True,
                text=True,
                check=False,
            )
            if aproc.returncode == 0 and candidate_audio.is_file():
                mixed_audio = candidate_audio

    # 4. Final mux / format encode
    fmt = prof.format
    if fmt == "mp4":
        cmd = [ffmpeg, "-y", "-i", str(stitched_video)]
        if mixed_audio:
            cmd.extend(["-i", str(mixed_audio)])
        cmd.extend(["-i", str(srt_path)])
        cmd.extend(["-map", "0:v:0"])
        if mixed_audio:
            cmd.extend(["-map", "1:a:0", "-c:a", "aac", "-b:a", "128k"])
            sub_idx = "2"
        else:
            sub_idx = "1"
        cmd.extend(["-map", f"{sub_idx}:0", "-c:s", "mov_text", "-metadata:s:s:0", f"language={'tel' if dsl.language == 'te' else 'eng'}"])
        cmd.extend(["-c:v", "copy", "-shortest", "-movflags", "+faststart", str(out_video)])
    elif fmt == "webm":
        cmd = [ffmpeg, "-y", "-i", str(stitched_video)]
        if mixed_audio:
            cmd.extend(["-i", str(mixed_audio), "-c:a", "libopus", "-b:a", "96k"])
        cmd.extend(["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", str(out_video)])
    else:  # gif
        cmd = [ffmpeg, "-y", "-i", str(stitched_video), "-vf", f"fps={min(15, prof.fps)},scale={min(640, prof.width)}:-1:flags=lanczos", str(out_video)]

    fproc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if fproc.returncode != 0 or not out_video.is_file():
        # Safe fallback: video-only copy so render is never lost if subtitle mux fails
        fallback_cmd = [ffmpeg, "-y", "-i", str(stitched_video), "-c:v", "copy", "-movflags", "+faststart", str(out_video)]
        subprocess.run(fallback_cmd, capture_output=True, check=True)

    thumb_path = extract_thumbnail(out_video, work_dir / "thumbnail.png")
    info = probe_media(out_video)
    return {
        "videoPath": str(out_video),
        "srtPath": str(srt_path),
        "vttPath": str(vtt_path),
        "thumbnailPath": str(thumb_path) if thumb_path else None,
        "durationSec": round(float((info.get("format") or {}).get("duration") or total_dur), 2),
        "sizeBytes": out_video.stat().st_size if out_video.is_file() else 0,
        "probe": info,
    }
