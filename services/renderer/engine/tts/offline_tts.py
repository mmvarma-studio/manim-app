"""Strict non-AI offline TTS adapter (Windows SAPI5 / Linux espeak-ng / silence fallback)."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path


@dataclass
class VoiceInfo:
    id: str
    name: str
    language: str
    provider: str  # sapi5 | espeak-ng


def list_offline_voices() -> list[VoiceInfo]:
    """Enumerate installed operating-system non-AI voices safely."""
    voices: list[VoiceInfo] = []
    system = platform.system().lower()

    if system == "windows":
        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.GetInstalledVoices() | ForEach-Object { $v = $_.VoiceInfo; "
            "[PSCustomObject]@{id=$v.Name; name=$v.Name; language=$v.Culture.Name} } | ConvertTo-Json -Compress"
        )
        try:
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                raw = json.loads(proc.stdout.strip())
                items = raw if isinstance(raw, list) else [raw]
                for item in items:
                    voices.append(
                        VoiceInfo(
                            id=str(item.get("id", "default")),
                            name=str(item.get("name", "System Voice")),
                            language=str(item.get("language", "en-US")),
                            provider="sapi5",
                        )
                    )
        except Exception:
            pass

    if shutil.which("espeak-ng"):
        try:
            proc = subprocess.run(["espeak-ng", "--voices"], capture_output=True, text=True, timeout=6, check=False)
            if proc.returncode == 0:
                for line in proc.stdout.splitlines()[1:40]:
                    parts = line.split()
                    if len(parts) >= 4:
                        lang_code, vname = parts[1], parts[3]
                        if lang_code.startswith(("en", "te", "hi")):
                            voices.append(VoiceInfo(id=lang_code, name=vname, language=lang_code, provider="espeak-ng"))
        except Exception:
            pass

    return voices


def write_silence_wav(out_path: Path, duration_sec: float = 2.0, sample_rate: int = 22050) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frames = max(1, int(duration_sec * sample_rate))
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * frames)
    return out_path


def synthesize_narration_wav(
    text: str,
    out_path: Path,
    *,
    language: str = "en",
    voice_id: str | None = None,
    rate: int = 0,
    fallback_duration_sec: float = 2.5,
) -> dict[str, object]:
    """Synthesize speech using ONLY offline OS voices (never cloud/AI APIs)."""
    clean_text = text.strip()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not clean_text:
        write_silence_wav(out_path, fallback_duration_sec)
        return {"ok": True, "provider": "silence", "path": str(out_path), "warning": None}

    system = platform.system().lower()
    if system == "windows":
        escaped_text = clean_text.replace("'", "''")
        escaped_out = str(out_path).replace("'", "''")
        voice_select = f"$s.SelectVoice('{voice_id.replace(chr(39), '')}'); " if voice_id else ""
        ps_cmd = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"{voice_select}"
            f"$s.Rate = {max(-5, min(5, int(rate)))}; "
            f"$s.SetOutputToWaveFile('{escaped_out}'); "
            f"$s.Speak('{escaped_text}'); "
            "$s.Dispose();"
        )
        try:
            proc = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=20, check=False)
            if proc.returncode == 0 and out_path.is_file() and out_path.stat().st_size > 128:
                return {"ok": True, "provider": "sapi5", "path": str(out_path), "warning": None}
        except Exception:
            pass

    if shutil.which("espeak-ng"):
        espeak_voice = voice_id or ("te" if language == "te" else ("hi" if language == "hi" else "en"))
        try:
            proc = subprocess.run(
                ["espeak-ng", "-v", espeak_voice, "-w", str(out_path), clean_text],
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
            if proc.returncode == 0 and out_path.is_file() and out_path.stat().st_size > 128:
                return {"ok": True, "provider": "espeak-ng", "path": str(out_path), "warning": None}
        except Exception:
            pass

    write_silence_wav(out_path, fallback_duration_sec)
    return {
        "ok": True,
        "provider": "silence_fallback",
        "path": str(out_path),
        "warning": f"No offline non-AI TTS voice available for '{language}'; subtitles remain synchronized.",
    }
