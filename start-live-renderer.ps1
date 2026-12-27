# Starts the local Python Manim renderer + a free Cloudflare Tunnel (trycloudflare.com),
# updates manim-app/.env with the tunnel URL, and optionally redeploys the Cloudflare Worker.
param(
  [switch]$SkipDeploy
)

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootEnvPath = Join-Path $RootDir ".env"
$WebEnvPath = Join-Path $RootDir "apps\web\.env"
$InfraDir = Join-Path $RootDir "packages\infra"
$RendererDir = Join-Path $RootDir "services\renderer"
$UvicornExe = Join-Path $RendererDir ".venv\Scripts\uvicorn.exe"
$LogFile = Join-Path $RootDir "cloudflared-tunnel.log"

function Read-EnvMap([string]$Path) {
  $map = @{}
  if (Test-Path $Path) {
    Get-Content $Path | ForEach-Object {
      $line = $_.Trim()
      if ($line -and -not $line.StartsWith("#")) {
        $idx = $line.IndexOf("=")
        if ($idx -gt 0) {
          $map[$line.Substring(0, $idx).Trim()] = $line.Substring($idx + 1).Trim()
        }
      }
    }
  }
  return $map
}

function Set-EnvKeys([string]$Path, [hashtable]$Updates) {
  $lines = if (Test-Path $Path) { @(Get-Content $Path) } else { @() }
  $seen = @{}
  $out = foreach ($line in $lines) {
    $trimmed = $line.Trim()
    if ($trimmed -and -not $trimmed.StartsWith("#")) {
      $idx = $trimmed.IndexOf("=")
      if ($idx -gt 0) {
        $k = $trimmed.Substring(0, $idx).Trim()
        if ($Updates.ContainsKey($k)) {
          $seen[$k] = $true
          "$k=$($Updates[$k])"
          continue
        }
      }
    }
    $line
  }
  foreach ($k in $Updates.Keys) {
    if (-not $seen.ContainsKey($k)) {
      $out += "$k=$($Updates[$k])"
    }
  }
  Set-Content -Path $Path -Value $out -Encoding UTF8
}

function Find-Cloudflared {
  $cmd = Get-Command cloudflared -ErrorAction SilentlyContinue
  if ($cmd) { return $cmd.Source }
  foreach ($candidate in @(
    "C:\Program Files (x86)\cloudflared\cloudflared.exe",
    "C:\Program Files\cloudflared\cloudflared.exe"
  )) {
    if (Test-Path $candidate) { return $candidate }
  }
  throw "cloudflared not found. Install it with: winget install --id Cloudflare.cloudflared"
}

if (-not (Test-Path $UvicornExe)) {
  throw "Python renderer venv not found at $UvicornExe"
}

$cloudflared = Find-Cloudflared
$envMap = Read-EnvMap $RootEnvPath

# Ensure a strong shared API key protects the public tunnel URL.
$apiKey = $envMap["MANIM_SERVICE_API_KEY"]
if ([string]::IsNullOrWhiteSpace($apiKey)) {
  $bytes = New-Object byte[] 24
  [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
  $apiKey = [System.BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant()
}

$env:RENDERER_API_KEY = $apiKey
$env:MANIM_SERVICE_API_KEY = $apiKey

Write-Host "[1/3] Checking Python Manim renderer on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$rendererProc = $null
$alreadyRunning = $false
try {
  $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2 -UseBasicParsing -ErrorAction Stop
  if ($resp.StatusCode -eq 200) { $alreadyRunning = $true }
} catch {}

if ($alreadyRunning) {
  Write-Host "Python Manim renderer is already running on port 8000." -ForegroundColor Green
} else {
  $rendererProc = Start-Process -FilePath $UvicornExe `
    -ArgumentList "app.main:app", "--app-dir", $RendererDir, "--host", "127.0.0.1", "--port", "8000" `
    -PassThru -WindowStyle Minimized
  Start-Sleep -Seconds 2
}

Write-Host "[2/3] Starting Cloudflare Tunnel ..." -ForegroundColor Cyan
Get-Process cloudflared -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 500
try {
  if (Test-Path $LogFile) { Remove-Item $LogFile -Force -ErrorAction Stop }
} catch {
  $LogFile = Join-Path $RootDir "cloudflared-tunnel-$(Get-Date -Format 'yyyyMMdd-HHmmss').log"
}
$tunnelProc = Start-Process -FilePath $cloudflared `
  -ArgumentList "tunnel", "--url", "http://127.0.0.1:8000", "--protocol", "http2", "--no-autoupdate" `
  -RedirectStandardError $LogFile `
  -PassThru -WindowStyle Minimized

$tunnelUrl = $null
for ($i = 0; $i -lt 30; $i++) {
  Start-Sleep -Seconds 1
  if (Test-Path $LogFile) {
    $content = Get-Content $LogFile -Raw -ErrorAction SilentlyContinue
    if ($content -match "https://[a-z0-9-]+\.trycloudflare\.com") {
      $tunnelUrl = $Matches[0]
      break
    }
  }
}

if (-not $tunnelUrl) {
  throw "Could not obtain trycloudflare.com tunnel URL. Check $LogFile"
}

Write-Host "Tunnel URL: $tunnelUrl" -ForegroundColor Green

Set-EnvKeys $RootEnvPath @{
  RENDER_BACKEND        = "local"
  MANIM_SERVICE_URL     = $tunnelUrl
  MANIM_SERVICE_API_KEY = $apiKey
  RENDERER_URL          = $tunnelUrl
  RENDERER_API_KEY      = $apiKey
}

if (-not $SkipDeploy) {
  Write-Host "[3/3] Updating Cloudflare Worker with tunnel URL ..." -ForegroundColor Cyan
  foreach ($p in @($RootEnvPath, $WebEnvPath)) {
    if (Test-Path $p) {
      $m = Read-EnvMap $p
      foreach ($k in $m.Keys) {
        [System.Environment]::SetEnvironmentVariable($k, $m[$k], "Process")
      }
    }
  }
  Push-Location $InfraDir
  try {
    pnpm exec alchemy deploy --stage production --yes
  } finally {
    Pop-Location
  }
}

Write-Host ""
Write-Host "Live renderer is running!" -ForegroundColor Green
Write-Host "  Tunnel : $tunnelUrl"
Write-Host "  Website: https://manim-app-web-production-pcnkll6bdcqhiuqb.mmvarma.workers.dev/studio"
Write-Host "Keep this PowerShell window open while rendering videos (Ctrl+C to stop)."
try {
  while (-not $tunnelProc.HasExited -and (-not $rendererProc -or -not $rendererProc.HasExited)) {
    Start-Sleep -Seconds 2
  }
} finally {
  if ($tunnelProc -and -not $tunnelProc.HasExited) { Stop-Process -Id $tunnelProc.Id -Force }
  if ($rendererProc -and -not $rendererProc.HasExited) { Stop-Process -Id $rendererProc.Id -Force }
}
