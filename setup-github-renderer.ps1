# One-click helper to configure GitHub Actions Manim rendering and redeploy to Cloudflare.
$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RootEnvPath = Join-Path $RootDir ".env"
$WebEnvPath = Join-Path $RootDir "apps\web\.env"
$InfraDir = Join-Path $RootDir "packages\infra"

function Read-EnvMap([string]$Path) {
  $map = @{}
  if (Test-Path $Path) {
    Get-Content $Path | ForEach-Object {
      $line = $_.Trim()
      if ($line -and -not $line.StartsWith("#")) {
        $idx = $line.IndexOf("=")
        if ($idx -gt 0) {
          $k = $line.Substring(0, $idx).Trim()
          $v = $line.Substring($idx + 1).Trim()
          $map[$k] = $v
        }
      }
    }
  }
  return $map
}

function Set-EnvKeys([string]$Path, [hashtable]$Updates) {
  $lines = @()
  if (Test-Path $Path) {
    $lines = @(Get-Content $Path)
  }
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

$envMap = Read-EnvMap $RootEnvPath

# Detect current git branch (defaults to master for this repo).
$defaultBranch = "master"
try {
  $detected = (git -C $RootDir branch --show-current 2>$null).Trim()
  if ($detected) { $defaultBranch = $detected }
} catch {}

Write-Host ""
Write-Host "=== Manim Studio: GitHub Actions Renderer Setup ===" -ForegroundColor Cyan

$repo = Read-Host "GitHub repo (owner/repo, e.g. mmvarma/manim-app)"
if ([string]::IsNullOrWhiteSpace($repo)) {
  throw "GITHUB_REPO is required."
}

$ref = Read-Host "GitHub branch to dispatch [$defaultBranch]"
if ([string]::IsNullOrWhiteSpace($ref)) {
  $ref = $defaultBranch
}

$tokenSecure = Read-Host "Fine-grained GitHub PAT (Actions: Read and write)" -AsSecureString
$bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($tokenSecure)
try {
  $token = [System.Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
} finally {
  [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
}
if ([string]::IsNullOrWhiteSpace($token)) {
  throw "GITHUB_TOKEN is required."
}

$webhookSecret = $envMap["RENDER_WEBHOOK_SECRET"]
if ([string]::IsNullOrWhiteSpace($webhookSecret)) {
  $bytes = New-Object byte[] 32
  [System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
  $webhookSecret = [System.BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant()
}

Set-EnvKeys $RootEnvPath @{
  RENDER_BACKEND        = "github_actions"
  GITHUB_REPO           = $repo.Trim()
  GITHUB_WORKFLOW_FILE  = "render-manim.yml"
  GITHUB_REF            = $ref.Trim()
  GITHUB_TOKEN          = $token.Trim()
  RENDER_WEBHOOK_SECRET = $webhookSecret
}

Write-Host ""
Write-Host "Saved GitHub Actions renderer settings to $RootEnvPath" -ForegroundColor Green
Write-Host ""
Write-Host "IMPORTANT: Add this secret to your GitHub repo:" -ForegroundColor Yellow
Write-Host "  Repo Settings -> Secrets and variables -> Actions -> New repository secret" -ForegroundColor Yellow
Write-Host "  Name : RENDER_WEBHOOK_SECRET"
Write-Host "  Value: $webhookSecret"
Write-Host ""
Write-Host "Also ensure your code (including .github/workflows/render-manim.yml) is pushed to branch '$ref'." -ForegroundColor Yellow
Write-Host ""

$confirm = Read-Host "Redeploy to Cloudflare production now? (Y/n)"
if ($confirm -match "^(n|no)$") {
  Write-Host "Skipped deploy. Run 'cd packages/infra && pnpm exec alchemy deploy --stage production --yes' when ready."
  exit 0
}

# Load both .env files into current process and deploy.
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
