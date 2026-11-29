$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$ModelDir = Join-Path $env:USERPROFILE "SharifAutomation\Models\Piper"
New-Item -ItemType Directory -Force -Path $ModelDir | Out-Null
Write-Host "Checking existing Windows tools..."
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw "Python launcher is missing. Install Python 3.11 first." }
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { throw "Ollama is missing. Install Ollama for Windows first." }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { throw "FFmpeg is missing or not in PATH." }
if (-not (Get-Command ffprobe -ErrorAction SilentlyContinue)) { throw "FFprobe is missing or not in PATH." }
py -3.11 --version
$models = ollama list
if ($models -notmatch "qwen2.5:3b") {
  Write-Host "Pulling Qwen 2.5 3B (the 7B model is intentionally not used on this PC)..."
  ollama pull qwen2.5:3b
} else {
  Write-Host "Qwen 2.5 3B is already installed."
}
$Venv = Join-Path $Root ".venv"
if (-not (Test-Path $Venv)) { py -3.11 -m venv $Venv }
$Python = Join-Path $Venv "Scripts\python.exe"
& $Python -m pip install --upgrade pip
& $Python -m pip install -r (Join-Path $Root "local\requirements.txt")
$Voice = Join-Path $ModelDir "en_US-lessac-medium.onnx"
$VoiceConfig = Join-Path $ModelDir "en_US-lessac-medium.onnx.json"
$VoiceBase = "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium"
if (-not (Test-Path $Voice)) {
  Write-Host "Downloading the English Piper voice model..."
  Invoke-WebRequest -Uri ($VoiceBase + ".onnx") -OutFile $Voice
}
if (-not (Test-Path $VoiceConfig)) {
  Invoke-WebRequest -Uri ($VoiceBase + ".onnx.json") -OutFile $VoiceConfig
}
[Environment]::SetEnvironmentVariable("OLLAMA_MODEL","qwen2.5:3b","User")
[Environment]::SetEnvironmentVariable("PIPER_MODEL",$Voice,"User")
[Environment]::SetEnvironmentVariable("PIPER_CONFIG",$VoiceConfig,"User")
$EnvFile = Join-Path $Root ".env"
if (-not (Test-Path $EnvFile)) { New-Item -ItemType File -Path $EnvFile | Out-Null }
if (-not (Select-String -Path $EnvFile -Pattern "^OLLAMA_MODEL=" -Quiet -ErrorAction SilentlyContinue)) { Add-Content $EnvFile "OLLAMA_MODEL=qwen2.5:3b" }
if (-not (Select-String -Path $EnvFile -Pattern "^PIPER_MODEL=" -Quiet -ErrorAction SilentlyContinue)) { Add-Content $EnvFile "PIPER_MODEL=$Voice" }
if (-not (Select-String -Path $EnvFile -Pattern "^PIPER_CONFIG=" -Quiet -ErrorAction SilentlyContinue)) { Add-Content $EnvFile "PIPER_CONFIG=$VoiceConfig" }
if (-not (Select-String -Path $EnvFile -Pattern "^LOCAL_STUDIO_URL=" -Quiet -ErrorAction SilentlyContinue)) { Add-Content $EnvFile "LOCAL_STUDIO_URL=http://127.0.0.1:8766" }
$secureToken = Read-Host "Paste the same GitHub fine-grained token used by Hatchable (Contents read/write). Leave blank for local-only mode." -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureToken)
try {
  $token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
} finally {
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
}
if ($token) {
  $lines = Get-Content $EnvFile | Where-Object { $_ -notmatch "^GITHUB_TOKEN=" }
  $lines += "GITHUB_TOKEN=$token"
  Set-Content -Path $EnvFile -Value $lines -Encoding UTF8
  Write-Host "Private GitHub queue token saved to the local .env file."
} else {
  Write-Host "Private cloud queue polling is disabled. Local video generation still works."
}
Write-Host ""
$autoStart = Read-Host "Register Video Studio to start automatically at Windows sign-in? (Y/N)"
if ($autoStart -match "^[Yy]$") {
  & (Join-Path $PSScriptRoot "install-startup-task.ps1")
}
Write-Host "Setup complete. Run local\launch-studio.ps1 to open the video studio."
