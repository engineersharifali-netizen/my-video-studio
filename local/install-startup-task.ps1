$ErrorActionPreference = "Stop"
$TaskName = "Sharif Automation Video Studio"
$LaunchScript = Join-Path $PSScriptRoot "launch-studio.ps1"
$Root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path $LaunchScript)) { throw "launch-studio.ps1 was not found." }
$PowerShell = (Get-Command powershell.exe -ErrorAction Stop).Source
$Action = New-ScheduledTaskAction -Execute $PowerShell -Argument ('-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $LaunchScript + '" -NoBrowser') -WorkingDirectory $Root
$Trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$UserId = "$env:USERDOMAIN\$env:USERNAME"
if ([string]::IsNullOrWhiteSpace($env:USERDOMAIN)) { $UserId = $env:USERNAME }
$Principal = New-ScheduledTaskPrincipal -UserId $UserId -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal $Principal -Description "Starts the local Sharif Automation multi-agent video worker at user sign-in." -Force | Out-Null
try { Start-ScheduledTask -TaskName $TaskName } catch { Write-Host "Task is registered; it will start at the next sign-in." }
Write-Host "Startup task registered. The local worker will start now and at future Windows sign-ins."
Write-Host "To remove it, run local\remove-startup-task.ps1."
