# setup_autostart.ps1
# Run this ONCE as Administrator to make Nova start automatically at Windows login.
# After running, Nova (via watchdog.py) will launch every time you log in.
#
# To run: Right-click this file → "Run with PowerShell"
# To remove: Run:  Unregister-ScheduledTask -TaskName "Nova Agent" -Confirm:$false

$NovaDir = "C:\Users\david\Desktop\Nova"
$Python  = (Get-Command python.exe -ErrorAction SilentlyContinue).Source
if (-not $Python) {
    $Python = "C:\Python314\python.exe"
}
if (-not (Test-Path $Python)) {
    Write-Host "ERROR: Could not find python.exe. Update the path in this script." -ForegroundColor Red
    exit 1
}

$Watchdog = Join-Path $NovaDir "watchdog.py"
if (-not (Test-Path $Watchdog)) {
    Write-Host "ERROR: watchdog.py not found at $Watchdog" -ForegroundColor Red
    exit 1
}

$Action  = New-ScheduledTaskAction -Execute $Python -Argument "`"$Watchdog`"" -WorkingDirectory $NovaDir
$Trigger = New-ScheduledTaskTrigger -AtLogOn
$Settings = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit (New-TimeSpan -Hours 0) `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 5) `
    -StartWhenAvailable

$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Highest

Register-ScheduledTask `
    -TaskName "Nova Agent" `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Principal $Principal `
    -Description "Nova AI Agent — auto-starts via watchdog on login" `
    -Force

Write-Host ""
Write-Host "SUCCESS: Nova Agent scheduled task created." -ForegroundColor Green
Write-Host "Nova (watchdog.py) will start automatically at next login." -ForegroundColor Green
Write-Host ""
Write-Host "To start now without rebooting, run:" -ForegroundColor Cyan
Write-Host "  python.exe `"$Watchdog`"" -ForegroundColor White
Write-Host ""
Write-Host "To remove autostart:  Unregister-ScheduledTask -TaskName 'Nova Agent' -Confirm:`$false" -ForegroundColor Yellow
