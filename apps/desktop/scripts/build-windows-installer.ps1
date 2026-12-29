# Deterministic Windows .exe NSIS installer build script (Zero Docker, Zero AI)
# Targets Windows 11 with 8 GB RAM — bundles portable Python/Manim/FFmpeg + optional TinyTeX pack.
param(
    [switch]$SkipWebBuild,
    [switch]$SkipTauriBuild
)

$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$DesktopDir = Join-Path $RepoRoot "apps\desktop"
$RuntimeDir = Join-Path $DesktopDir "src-tauri\runtime"

Write-Host "==> Staging offline runtime under $RuntimeDir"
New-Item -ItemType Directory -Force -Path "$RuntimeDir\renderer", "$RuntimeDir\knowledge-library", "$RuntimeDir\ffmpeg", "$RuntimeDir\python" | Out-Null

# 1. Stage renderer code + assets (excluding caches/temp)
Copy-Item -Recurse -Force "$RepoRoot\services\renderer\app" "$RuntimeDir\renderer\"
Copy-Item -Recurse -Force "$RepoRoot\services\renderer\engine" "$RuntimeDir\renderer\"
Copy-Item -Recurse -Force "$RepoRoot\services\renderer\assets" "$RuntimeDir\renderer\"
Copy-Item -Force "$RepoRoot\services\renderer\requirements.txt" "$RuntimeDir\renderer\"

# 2. Stage shared versioned knowledge library
Copy-Item -Recurse -Force "$RepoRoot\packages\knowledge-library\data" "$RuntimeDir\knowledge-library\"

# 3. Stage FFmpeg / ffprobe from system PATH (for portable offline bundling)
$ffmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
$ffprobe = Get-Command ffprobe -ErrorAction SilentlyContinue
if ($ffmpeg) { Copy-Item -Force $ffmpeg.Source "$RuntimeDir\ffmpeg\ffmpeg.exe" }
if ($ffprobe) { Copy-Item -Force $ffprobe.Source "$RuntimeDir\ffmpeg\ffprobe.exe" }

# 4. Build web frontend bundle
if (-not $SkipWebBuild) {
    Write-Host "==> Building apps/web static frontend bundle..."
    pnpm --dir "$RepoRoot\apps\web" run build
}

# 5. Build unsigned Windows NSIS .exe via Tauri v2 CLI
if (-not $SkipTauriBuild) {
    Write-Host "==> Building Tauri v2 NSIS .exe installer..."
    Write-Host "    Note: install @tauri-apps/cli or cargo install tauri-cli; NSIS downloads automatically on Windows."
    Push-Location (Join-Path $DesktopDir "src-tauri")
    try {
        cargo tauri build --bundles nsis
    } finally {
        Pop-Location
    }
}

Write-Host "==> Desktop staging complete. Check apps/desktop/src-tauri/target/release/bundle/nsis/*.exe"
