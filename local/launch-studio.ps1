$ErrorActionPreference = "Stop"
param([switch]$NoBrowser)
$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) { throw "Run local\setup-existing.ps1 first." }
Set-Location $Root
$env:PATH = (Join-Path $Root ".venv\Scripts") + ";" + $env:PATH
if (-not $NoBrowser) { Start-Process "http://127.0.0.1:8766" }
& $Python -m uvicorn local.studio_server:app --host 127.0.0.1 --port 8766
