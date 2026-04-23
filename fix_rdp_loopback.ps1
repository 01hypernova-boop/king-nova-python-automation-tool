# =============================================================
# Fix RDP Loopback for Nova Separate Session
# Run as Administrator: Right-click -> "Run with PowerShell" as admin
# OR: Start-Process powershell -Verb RunAs -ArgumentList "-File fix_rdp_loopback.ps1"
# =============================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Nova RDP Session Fix" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Verify admin
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "ERROR: Must run as Administrator." -ForegroundColor Red
    Write-Host "Right-click this script and choose 'Run as Administrator'" -ForegroundColor Yellow
    pause
    exit 1
}

Write-Host "Fix 1 - Allow multiple concurrent RDP sessions..." -ForegroundColor Cyan
# Disable 'fSingleSessionPerUser' so each user can have their own RDP + console session
reg add "HKLM\SYSTEM\CurrentControlSet\Control\Terminal Server" /v fSingleSessionPerUser /t REG_DWORD /d 0 /f | Out-Null
# Allow new connections (not just console reconnect)
reg add "HKLM\SYSTEM\CurrentControlSet\Control\Terminal Server" /v fInheritReconnectSame /t REG_DWORD /d 0 /f | Out-Null
Write-Host "  Done" -ForegroundColor Green

Write-Host "Fix 2 - Override any Group Policy that enforces single session..." -ForegroundColor Cyan
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Terminal Services" /v fSingleSessionPerUser /t REG_DWORD /d 0 /f | Out-Null
Write-Host "  Done" -ForegroundColor Green

Write-Host "Fix 3 - Ensure Remote Desktop is enabled..." -ForegroundColor Cyan
reg add "HKLM\SYSTEM\CurrentControlSet\Control\Terminal Server" /v fDenyTSConnections /t REG_DWORD /d 0 /f | Out-Null
# Allow RDP through firewall
netsh advfirewall firewall set rule group="Remote Desktop" new enable=yes | Out-Null
Write-Host "  Done" -ForegroundColor Green

Write-Host "Fix 4 - Apply group policy changes..." -ForegroundColor Cyan
gpupdate /force | Out-Null
Write-Host "  Done" -ForegroundColor Green

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  All fixes applied!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Now connect to Nova's session:" -ForegroundColor White
Write-Host ""
Write-Host "  mstsc /v:localhost" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Username: .\Nova" -ForegroundColor Yellow
Write-Host "  Password: NovaPass123!  (or whatever you set)" -ForegroundColor Yellow
Write-Host ""
Write-Host "IMPORTANT: DO NOT use /admin or /console flags - those steal your session." -ForegroundColor Red
Write-Host "Just plain:  mstsc /v:localhost" -ForegroundColor White
Write-Host ""
Write-Host "You will get a certificate warning - click Yes/Continue." -ForegroundColor Yellow
Write-Host "Nova's desktop opens in a window. Minimize it - your session is unaffected." -ForegroundColor White
Write-Host ""

pause
