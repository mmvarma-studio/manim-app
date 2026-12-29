# Windows 11 Desktop Installer Guide (Tauri v2 · NSIS `.exe` · No Docker)

## Prerequisites (Build Machine Only)
- Node `v22+` and `pnpm 11+`
- Rust (`rustc` + `cargo`) + `tauri-cli` (`cargo install tauri-cli`)
- FFmpeg (`ffmpeg.exe`, `ffprobe.exe`) on `PATH`
- Portable Python `3.12` staged under `apps/desktop/src-tauri/runtime/python/` (with `pip install -r services/renderer/requirements.txt`)

## Building the Single Windows `.exe` Installer
```powershell
pwsh -NoProfile -ExecutionPolicy Bypass -File apps/desktop/scripts/build-windows-installer.ps1
```
Output: `apps/desktop/src-tauri/target/release/bundle/nsis/*.exe`

## Target End-User Machine (8 GB RAM, Integrated GPU)
- Double-click the `.exe` installer — no Docker, no terminal commands required.
- Creates a desktop shortcut, validates bundled Python/FFmpeg, preserves `%APPDATA%\UniversalAnimationStudio\` user projects across upgrades and uninstall.
- Optional LaTeX: works fully offline using Unicode + **Noto Sans Telugu** fallback even without MiKTeX/TinyTeX.
- Updates are **consent-only**, blocked during active renders, and automatically back up `local.db` beforehand.
