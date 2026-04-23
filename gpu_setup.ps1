# =============================================================
# Nova GPU Setup Script
# Run: .\gpu_setup.ps1
# =============================================================

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Nova GPU Setup - Vast.ai (qwen2.5:72b)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "On your Vast.ai dashboard, click your instance then [Connect] or [SSH]." -ForegroundColor Yellow
Write-Host "You will see something like:  ssh root@12.34.56.78 -p 12345" -ForegroundColor White
Write-Host ""

$ip   = Read-Host "Enter the IP address (e.g. 12.34.56.78)"
$port = Read-Host "Enter the port number  (e.g. 12345)"

if (-not $ip -or -not $port) {
    Write-Host "IP and port are required." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Step 1 - Installing Ollama and pulling qwen2.5:72b on GPU machine..." -ForegroundColor Cyan
Write-Host "(If asked about fingerprint, type: yes)" -ForegroundColor Yellow
Write-Host "(Model is 47GB - takes about 15-20 minutes)" -ForegroundColor Yellow
Write-Host ""

# The bash script is base64-encoded before sending to avoid ALL quoting issues
# Fix: starts ollama serve in background before pulling (no systemd on Vast.ai containers)
$bashB64 = "IyEvYmluL2Jhc2gKc2V0IC1lCgppZiAhIGNvbW1hbmQgLXYgb2xsYW1hICY+IC9kZXYvbnVsbDsgdGhlbgogICAgZWNobyAnT2xsYW1hIG5vdCBmb3VuZCwgaW5zdGFsbGluZy4uLicKICAgIGN1cmwgLWZzU0wgaHR0cHM6Ly9vbGxhbWEuYWkvaW5zdGFsbC5zaCB8IHNoCmVsc2UKICAgIGVjaG8gJ09sbGFtYSBhbHJlYWR5IGluc3RhbGxlZC4nCmZpCgppZiAhIHBncmVwIC1mICdvbGxhbWEgc2VydmUnID4gL2Rldi9udWxsIDI+JjE7IHRoZW4KICAgIGVjaG8gJ1N0YXJ0aW5nIG9sbGFtYSBzZXJ2ZXIuLi4nCiAgICBub2h1cCBvbGxhbWEgc2VydmUgPiAvdG1wL29sbGFtYS5sb2cgMj4mMSAmCiAgICBlY2hvICdXYWl0aW5nIGZvciBvbGxhbWEgc2VydmVyIHRvIGJlIHJlYWR5Li4uJwogICAgZm9yIGkgaW4gJChzZXEgMSAzMCk7IGRvCiAgICAgICAgaWYgY3VybCAtcyBodHRwOi8vMTI3LjAuMC4xOjExNDM0L2FwaS90YWdzID4gL2Rldi9udWxsIDI+JjE7IHRoZW4KICAgICAgICAgICAgZWNobyAnT2xsYW1hIHNlcnZlciByZWFkeS4nCiAgICAgICAgICAgIGJyZWFrCiAgICAgICAgZmkKICAgICAgICBzbGVlcCAyCiAgICAgICAgaWYgWyAkaSAtZXEgMzAgXTsgdGhlbgogICAgICAgICAgICBlY2hvICdFUlJPUjogT2xsYW1hIHNlcnZlciBkaWQgbm90IHN0YXJ0LiBMb2c6JwogICAgICAgICAgICBjYXQgL3RtcC9vbGxhbWEubG9nCiAgICAgICAgICAgIGV4aXQgMQogICAgICAgIGZpCiAgICBkb25lCmVsc2UKICAgIGVjaG8gJ09sbGFtYSBzZXJ2ZXIgYWxyZWFkeSBydW5uaW5nLicKZmkKCmlmIG9sbGFtYSBsaXN0IHwgZ3JlcCAtcSAncXdlbjIuNTo3MmInOyB0aGVuCiAgICBlY2hvICdxd2VuMi41OjcyYiBtb2RlbCBhbHJlYWR5IHB1bGxlZC4nCmVsc2UKICAgIGVjaG8gJ1B1bGxpbmcgcXdlbjIuNTo3MmIgKDQ3R0IsIH4xNS0yMCBtaW4pLi4uJwogICAgb2xsYW1hIHB1bGwgcXdlbjIuNTo3MmIKZmkKCmVjaG8gJ09sbGFtYSBhbmQgbW9kZWwgc2V0dXAgY29tcGxldGUuJwpvbGxhbWEgbGlzdAo="

ssh -o StrictHostKeyChecking=accept-new root@$ip -p $port "echo '$bashB64' | base64 -d | bash -s"
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "SSH step failed. Check IP/port and try again." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Step 2 - Opening SSH tunnel on localhost:11434..." -ForegroundColor Cyan

$existing = Get-NetTCPConnection -LocalPort 11434 -ErrorAction SilentlyContinue
if ($existing) {
    $existing | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
}

$tunnelCmd = "Write-Host 'SSH Tunnel Active - keep this window open' -ForegroundColor Green; " +
             "ssh -o StrictHostKeyChecking=accept-new -L 11434:localhost:11434 root@" + $ip + " -p " + $port + " -N"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $tunnelCmd -WindowStyle Normal
Write-Host "Tunnel window opened. Waiting 6 seconds..." -ForegroundColor Yellow
Start-Sleep -Seconds 6

Write-Host ""
Write-Host "Step 3 - Verifying tunnel..." -ForegroundColor Cyan
try {
    $resp  = Invoke-RestMethod "http://localhost:11434/api/tags" -ErrorAction Stop
    $names = $resp.models | ForEach-Object { $_.name }
    if ($names -contains "qwen2.5:72b") {
        Write-Host "  OK - qwen2.5:72b is reachable through tunnel!" -ForegroundColor Green
    } else {
        Write-Host "  Tunnel OK. Available: $($names -join ', ')" -ForegroundColor Yellow
    }
} catch {
    Write-Host "  WARNING: Could not reach localhost:11434 yet." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Step 4 - Switching .env to GPU mode..." -ForegroundColor Cyan
$envPath  = Join-Path $PSScriptRoot ".env"
$newLines = Get-Content $envPath | ForEach-Object {
    if     ($_ -match '^NOVA_GPU_MODE=')   { 'NOVA_GPU_MODE=1' }
    elseif ($_ -match '^NOVA_MODEL=')      { 'NOVA_MODEL=qwen2.5:72b' }
    elseif ($_ -match '^NOVA_PLAN_MODEL=') { 'NOVA_PLAN_MODEL=qwen2.5:72b' }
    elseif ($_ -match '^NOVA_SPEC_MODEL=') { 'NOVA_SPEC_MODEL=qwen2.5:72b' }
    elseif ($_ -match '^NOVA_FAST_MODEL=') { 'NOVA_FAST_MODEL=qwen2.5:72b' }
    else { $_ }
}
Set-Content $envPath $newLines -Encoding UTF8
Write-Host "  .env updated: NOVA_GPU_MODE=1, all models = qwen2.5:72b" -ForegroundColor Green

Write-Host ""
Write-Host "Step 5 - Restarting Nova..." -ForegroundColor Cyan
Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
$novaPath = Join-Path $PSScriptRoot "nova.py"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Write-Host 'Nova - GPU Mode (qwen2.5:72b)' -ForegroundColor Green; python -u '$novaPath'" -WindowStyle Normal

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  ALL DONE! Nova running on qwen2.5:72b" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "IMPORTANT: Keep the SSH tunnel window open." -ForegroundColor Yellow
Write-Host ""
