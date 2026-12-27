$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootEnvPath = Join-Path $Root ".env"
$WebEnvPath = Join-Path $Root "apps\web\.env"
$RendererDir = Join-Path $Root "services\renderer"
$Uvicorn = Join-Path $RendererDir ".venv\Scripts\uvicorn.exe"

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

function Test-RendererAuth([string]$ApiKey) {
  try {
    $null = Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -TimeoutSec 2 -UseBasicParsing -ErrorAction Stop
  } catch {
    return "offline"
  }
  if ([string]::IsNullOrWhiteSpace($ApiKey)) {
    return "ok"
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

if (-not (Test-Path $Uvicorn)) {
  Write-Error "Python renderer venv not found at $Uvicorn. Run 'uv sync --project services/renderer --python 3.12' first."
}

$webEnv = Read-EnvMap $WebEnvPath
$rootEnv = Read-EnvMap $RootEnvPath
$apiKey = $rootEnv["MANIM_SERVICE_API_KEY"]
if ([string]::IsNullOrWhiteSpace($apiKey)) { $apiKey = $rootEnv["RENDERER_API_KEY"] }
if ([string]::IsNullOrWhiteSpace($apiKey)) { $apiKey = $webEnv["MANIM_SERVICE_API_KEY"] }
if ([string]::IsNullOrWhiteSpace($apiKey)) { $apiKey = $webEnv["RENDERER_API_KEY"] }

# Force local dev web app and FastAPI renderer to share the exact same URL and API key.
$env:RENDER_BACKEND = "local"
$env:MANIM_SERVICE_URL = "http://127.0.0.1:8000"
$env:RENDERER_URL = "http://127.0.0.1:8000"
if (-not [string]::IsNullOrWhiteSpace($apiKey)) {
  $env:MANIM_SERVICE_API_KEY = $apiKey
  $env:RENDERER_API_KEY = $apiKey
}

Write-Host "Starting ManimStudio..." -ForegroundColor Cyan
Write-Host "  FastAPI Renderer : http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "  Web Studio       : http://localhost:3001" -ForegroundColor Green

$rendererState = Test-RendererAuth $apiKey
$rendererProc = $null
if ($rendererState -eq "ok") {
  Write-Host "  Reusing running FastAPI Renderer on port 8000." -ForegroundColor Green
} elseif ($rendererState -eq "auth_mismatch") {
  Write-Host "  Restarting port 8000 renderer with matching API key..." -ForegroundColor Yellow
  $portPids = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty OwningProcess -Unique
  foreach ($pidToStop in $portPids) {
    $null = cmd.exe /c "taskkill /PID $pidToStop /T /F" 2>$null
  }
  Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%app.main:app%' AND CommandLine LIKE '%--port 8000%'" -ErrorAction SilentlyContinue |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  Start-Sleep -Milliseconds 500
}

if ($rendererState -ne "ok") {
  $rendererProc = Start-Process -FilePath $Uvicorn `
    -ArgumentList "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload", "--reload-dir", "app" `
    -WorkingDirectory $RendererDir `
    -NoNewWindow -PassThru
}

try {
  Push-Location $Root
  pnpm dev:web
} finally {
  Pop-Location
  if ($rendererProc -and -not $rendererProc.HasExited) {
    Write-Host "Stopping FastAPI Renderer..." -ForegroundColor Yellow
    Stop-Process -Id $rendererProc.Id -Force -ErrorAction SilentlyContinue
  }
}
