$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$RendererDir = Join-Path $Root "services\renderer"
$Uvicorn = Join-Path $RendererDir ".venv\Scripts\uvicorn.exe"

if (-not (Test-Path $Uvicorn)) {
  Write-Error "Python renderer venv not found at $Uvicorn. Run 'uv sync --project services/renderer --python 3.12' first."
}

Write-Host "Starting ManimStudio..." -ForegroundColor Cyan
Write-Host "  FastAPI Renderer : http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "  Web Studio       : http://localhost:3001" -ForegroundColor Green

$rendererProc = Start-Process -FilePath $Uvicorn `
  -ArgumentList "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload", "--reload-dir", "app" `
  -WorkingDirectory $RendererDir `
  -NoNewWindow -PassThru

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
