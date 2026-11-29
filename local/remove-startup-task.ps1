$TaskName = "Sharif Automation Video Studio"
$task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($task) {
  Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
  Write-Host "Startup task removed."
} else {
  Write-Host "Startup task was not installed."
}
