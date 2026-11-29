$ErrorActionPreference = "Stop"
$TaskName = "Sharif Automation Video Studio"
$LaunchScript = Join-Path $PSScriptRoot "launch-studio.ps1"
$Root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path $LaunchScript)) { throw "launch-studio.ps1 was not found." }
$PowerShell = Join-Path $PSHOME "powershell.exe"
$Action = New-ScheduledTaskAction -Execute $PowerShell -Argument ('-NoProfile -ExecutionPolicy Bypass -File "' + $LaunchScript + '" -NoBrowser') -WorkingDirectory $Root
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$Principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description "Starts the local Sharif Automation multi-agent video worker at user sign-in." -Force | Out-Null
Write-Host "Startup task registered. The local worker will start when this Windows user signs in."
Write-Host "To remove it, run local\remove-startup-task.ps1."
