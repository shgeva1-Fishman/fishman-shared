# install_backup_schedule.ps1
# Creates Windows Scheduled Task: daily backup of G:\config\ to My Drive.
# Run: right-click -> Run with PowerShell

$ErrorActionPreference = "Stop"

$taskName    = "FishmanDashboard-BackupConfig"
$pythonExe   = "C:\Projects\dashboard-web\venv\Scripts\python.exe"
$scriptPath  = "C:\Projects\fishman-shared\tools\backup_config_to_drive.py"
$runHour     = 2
$runMinute   = 0

if (-not (Test-Path $pythonExe)) {
    Write-Host "ERROR: Python not found at $pythonExe" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $scriptPath)) {
    Write-Host "ERROR: Script not found at $scriptPath" -ForegroundColor Red
    exit 1
}

$existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "Task exists - removing and recreating..." -ForegroundColor Yellow
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
}

$action = New-ScheduledTaskAction `
    -Execute $pythonExe `
    -Argument "`"$scriptPath`"" `
    -WorkingDirectory (Split-Path $scriptPath)

$trigger = New-ScheduledTaskTrigger `
    -Daily `
    -At ([DateTime]::Today.AddHours($runHour).AddMinutes($runMinute))

$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -DontStopIfGoingOnBatteries `
    -AllowStartIfOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 30)

$principal = New-ScheduledTaskPrincipal `
    -UserId $env:USERNAME `
    -LogonType S4U `
    -RunLevel Limited

Register-ScheduledTask `
    -TaskName $taskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -Principal $principal `
    -Description "Daily backup of G:\config\ to My Drive (Fishman Dashboard)"

Write-Host ""
Write-Host "SUCCESS - Task created!" -ForegroundColor Green
Write-Host "  Name:    $taskName"
Write-Host "  Time:    Daily at $($runHour.ToString('00')):$($runMinute.ToString('00'))"
Write-Host "  Python:  $pythonExe"
Write-Host "  Script:  $scriptPath"
Write-Host ""
Write-Host "Useful commands:"
Write-Host "  Run now:    Start-ScheduledTask -TaskName $taskName"
Write-Host "  Status:     Get-ScheduledTask -TaskName $taskName"
Write-Host "  Remove:     Unregister-ScheduledTask -TaskName $taskName -Confirm:`$false"
Write-Host "  Open GUI:   taskschd.msc"
Write-Host ""
