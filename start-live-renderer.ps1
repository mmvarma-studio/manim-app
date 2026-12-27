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

function Test-RendererAuth([string]$ApiKey) {
  try {
    $resp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2 -UseBasicParsing -ErrorAction Stop
    if ($resp.StatusCode -ne 200) { return "offline" }
  } catch {
    return "offline"
  }
  $unauthStatus = $null
  try {
    $null = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/jobs/authcheck" -TimeoutSec 2 -UseBasicParsing -ErrorAction Stop
  } catch {
    if ($_.Exception.Response) { $unauthStatus = [int]$_.Exception.Response.StatusCode }
  }
  $authStatus = $null
  try {
    $null = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/jobs/authcheck" -Headers @{ "X-Renderer-Api-Key" = $ApiKey } -TimeoutSec 2 -UseBasicParsing -ErrorAction Stop
  } catch {
    if ($_.Exception.Response) { $authStatus = [int]$_.Exception.Response.StatusCode }
  }
  if ($unauthStatus -eq 401 -and $authStatus -eq 404) {
    return "ok"
  }
  return "auth_mismatch"
}

$cloudflared = Find-Cloudflared
$webEnvMap = Read-EnvMap $WebEnvPath
$envMap = Read-EnvMap $RootEnvPath

# Ensure a strong shared API key protects the public tunnel URL.
$apiKey = $envMap["MANIM_SERVICE_API_KEY"]
if ([string]::IsNullOrWhiteSpace($apiKey)) { $apiKey = $envMap["RENDERER_API_KEY"] }
if ([string]::IsNullOrWhiteSpace($apiKey)) { $apiKey = $webEnvMap["MANIM_SERVICE_API_KEY"] }
if ([string]::IsNullOrWhiteSpace($apiKey)) { $apiKey = $webEnvMap["RENDERER_API_KEY"] }
if ([string]::IsNullOrWhiteSpace($apiKey)) {
  $bytes = New-Object byte[] 24
  [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
  $apiKey = [System.BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant()
}

$env:RENDERER_API_KEY = $apiKey
$env:MANIM_SERVICE_API_KEY = $apiKey

# Keep apps/web/.env aligned with the shared API key while preserving its localhost URL for local dev.
if (Test-Path $WebEnvPath) {
  Set-EnvKeys $WebEnvPath @{
    MANIM_SERVICE_API_KEY = $apiKey
    RENDERER_API_KEY      = $apiKey
  }
}

Write-Host "[1/3] Checking Python Manim renderer on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$rendererProc = $null
$rendererState = Test-RendererAuth $apiKey

if ($rendererState -eq "ok") {
  Write-Host "Python Manim renderer is already running on port 8000 with matching API key." -ForegroundColor Green
} else {
  if ($rendererState -eq "auth_mismatch") {
    Write-Host "Existing renderer on port 8000 is missing or using a different API key. Restarting..." -ForegroundColor Yellow
    $portPids = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
      Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($pidToStop in $portPids) {
      $null = cmd.exe /c "taskkill /PID $pidToStop /T /F" 2>$null
    }
    Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%app.main:app%' AND CommandLine LIKE '%--port 8000%'" -ErrorAction SilentlyContinue |
      ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Milliseconds 500
  }
  $rendererProc = Start-Process -FilePath $UvicornExe `
    -ArgumentList "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $RendererDir `
    -PassThru -WindowStyle Minimized
  $ready = $false
  for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 500
    if ((Test-RendererAuth $apiKey) -eq "ok") {
      $ready = $true
      break
    }
  }
  if (-not $ready) {
    throw "Python Manim renderer failed to start or verify API key auth on http://127.0.0.1:8000"
  }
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
  # Load apps/web/.env first, then root .env so root overrides web defaults.
  foreach ($p in @($WebEnvPath, $RootEnvPath)) {
    if (Test-Path $p) {
      $m = Read-EnvMap $p
      foreach ($k in $m.Keys) {
        [System.Environment]::SetEnvironmentVariable($k, $m[$k], "Process")
      }
    }
  }
  # Explicitly enforce live tunnel settings so apps/web/.env cannot override them.
  $env:RENDER_BACKEND = "local"
  $env:MANIM_SERVICE_URL = $tunnelUrl
  $env:RENDERER_URL = $tunnelUrl
  $env:MANIM_SERVICE_API_KEY = $apiKey
  $env:RENDERER_API_KEY = $apiKey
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
