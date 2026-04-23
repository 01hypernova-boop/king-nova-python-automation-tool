# setup_shadow_desktop.ps1
# One-shot installer for Nova's Shadow Desktop on Windows 11 (HP EliteBook G11).
# Verifies WSL2 + Docker Desktop, builds the container image, and starts it.
#
# Run from an elevated PowerShell:  .\setup_shadow_desktop.ps1
#
# After this completes, the shadow desktop control API is live at
# http://127.0.0.1:7900 and Nova can SEE/ACT through tools/shadow_controller.py.

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$DockerDir = Join-Path $RepoRoot "docker"

function Write-Step($msg) { Write-Host "`n=== $msg ===" -ForegroundColor Cyan }
function Write-Ok($msg)   { Write-Host "  [OK] $msg" -ForegroundColor Green }
function Write-Warn($msg) { Write-Host "  [!!] $msg" -ForegroundColor Yellow }
function Write-Fail($msg) { Write-Host "  [XX] $msg" -ForegroundColor Red }

# --- 1. WSL2 ---
Write-Step "Checking WSL2"
try {
    $wslVer = wsl --version 2>&1
    if ($LASTEXITCODE -ne 0) { throw "wsl not installed" }
    Write-Ok "WSL2 present"
} catch {
    Write-Warn "WSL2 missing. Installing (this will reboot Windows)..."
    wsl --install
    Write-Host "After reboot, re-run this script." -ForegroundColor Yellow
    exit 0
}

# --- 2. Docker Desktop ---
Write-Step "Checking Docker"
$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) {
    Write-Fail "Docker not found. Install Docker Desktop for Windows from:"
    Write-Host "       https://www.docker.com/products/docker-desktop/" -ForegroundColor Yellow
    Write-Host "       Make sure 'Use the WSL 2 based engine' is enabled in Settings."
    exit 1
}
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Fail "Docker daemon is not running. Start Docker Desktop and re-run."
    exit 1
}
Write-Ok "Docker daemon reachable"

# --- 3. Build image ---
Write-Step "Building nova-shadow image (~5-8 min first time)"
Push-Location $DockerDir
try {
    docker compose build
    if ($LASTEXITCODE -ne 0) { throw "build failed" }
    Write-Ok "Image built"
} finally {
    Pop-Location
}

# --- 4. Start container ---
Write-Step "Starting nova-shadow container"
Push-Location $DockerDir
try {
    docker compose up -d
    if ($LASTEXITCODE -ne 0) { throw "compose up failed" }
} finally {
    Pop-Location
}

# --- 5. Health check ---
Write-Step "Waiting for control API on http://127.0.0.1:7900"
$ok = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        $r = Invoke-RestMethod -Uri "http://127.0.0.1:7900/health" -TimeoutSec 2
        if ($r.ok) { $ok = $true; break }
    } catch { }
}
if ($ok) {
    Write-Ok "Shadow desktop is alive."
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "  - Sanity test:    python tools/shadow_controller.py --selftest"
    Write-Host "  - Stop:           cd docker; docker compose down"
    Write-Host "  - View logs:      cd docker; docker compose logs -f"
} else {
    Write-Fail "Container started but /health did not respond. Check: cd docker; docker compose logs"
    exit 1
}
