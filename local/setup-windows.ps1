$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$ModelDir = Join-Path $env:USERPROFILE "SharifAutomation\Models\Piper"
New-Item -ItemType Directory -Force -Path $ModelDir | Out-Null

if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
  throw "Windows Package Manager (winget) is required. Install/update App Installer from Microsoft Store, then rerun this script."
}
Write-Host "Installing Ollama..."
winget install --id Ollama.Ollama -e --accept-package-agreements --accept-source-agreements
Write-Host "Installing Python 3.11..."
winget install --id Python.Python.3.11 -e --accept-package-agreements --accept-source-agreements
Write-Host "Installing FFmpeg..."
winget install --id Gyan.FFmpeg.Shared -e --accept-package-agreements --accept-source-agreements

$env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw "Python launcher not found after install. Restart PowerShell and run setup again." }
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { throw "Ollama not found after install. Restart PowerShell and run setup again." }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { throw "FFmpeg not found after install. Restart PowerShell and run setup again." }

$Venv = Join-Path $Root ".venv"
py -3.11 -m venv $Venv
$Python = Join-Path $Venv "Scripts\python.exe"
& $Python -m pip install --upgrade pip
& $Python -m pip install -r (Join-Path $Root "local\requirements.txt")

$VoiceBase = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium"
Invoke-WebRequest -Uri ($VoiceBase + ".onnx") -OutFile (Join-Path $ModelDir "en_US-lessac-medium.onnx")
Invoke-WebRequest -Uri ($VoiceBase + ".onnx.json") -OutFile (Join-Path $ModelDir "en_US-lessac-medium.onnx.json")

[Environment]::SetEnvironmentVariable("OLLAMA_MODEL","qwen2.5:7b","User")
[Environment]::SetEnvironmentVariable("PIPER_MODEL",(Join-Path $ModelDir "en_US-lessac-medium.onnx"),"User")
[Environment]::SetEnvironmentVariable("PIPER_CONFIG",(Join-Path $ModelDir "en_US-lessac-medium.onnx.json"),"User")

Write-Host "Downloading local language model (first run may take several minutes)..."
ollama pull qwen2.5:7b
Write-Host "Setup completed. Close and reopen PowerShell, then run:"
Write-Host ".\.venv\Scripts\python.exe local\worker.py --topic 'How a VFD controls pump pressure' --style industrial --language English --duration 60"
Write-Host "Output: output\local\final.mp4"
