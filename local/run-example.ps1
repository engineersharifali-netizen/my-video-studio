param(
  [Parameter(Mandatory=$true)][string]$Topic,
  [ValidateSet("industrial","cinematic","educational","documentary","social","custom")][string]$Style = "industrial",
  [string]$Language = "English",
  [ValidateRange(20,900)][int]$Duration = 180
)
$ErrorActionPreference = "Stop"
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { throw "Ollama is not installed or not in PATH." }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { throw "FFmpeg is not installed or not in PATH." }
if (-not $env:PIPER_MODEL) { throw "Set PIPER_MODEL to a local Piper .onnx model path." }
python local\worker.py --topic $Topic --style $Style --language $Language --duration $Duration
if ($LASTEXITCODE -ne 0) { throw "Video worker failed with exit code $LASTEXITCODE" }
Write-Host "Video output: output\local\final.mp4"
