# Sharif Automation — Hybrid Multi-Agent Video Worker

The cloud dashboard remains the private intake/status interface. This Windows worker runs the AI agents and video rendering locally.

## Agent workflow
1. Research Agent — research brief, claims, uncertainty flags and suggested sources.
2. Script Agent — title, hook, narration and 6–12 scene plan.
3. Director Agent — visual bible, continuity and shot notes.
4. Asset Agent — existing Wikimedia Commons helper, permissive/public-domain license filtering and attribution metadata.
5. Voice Agent — local Piper TTS.
6. Render Agent — Pillow + FFmpeg MP4 render.
7. QA — FFprobe report.

## Zero-paid-API design
- Ollama runs the language model locally.
- Piper runs narration locally.
- Pillow and FFmpeg render locally.
- Wikimedia Commons is accessed directly; the existing helper filters licenses and records attribution.
- No paid API key is required.

## Windows prerequisites
- Python 3.11+
- Ollama for Windows
- FFmpeg and FFprobe in PATH
- A Piper ONNX voice model downloaded locally

Pull a local language model:
```powershell
ollama pull qwen2.5:7b
```

Install Python packages:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r local\requirements.txt
```

Configure a local Piper voice:
```powershell
$env:OLLAMA_MODEL="qwen2.5:7b"
$env:PIPER_MODEL="C:\Models\piper\en_US-lessac-medium.onnx"
$env:PIPER_CONFIG="C:\Models\piper\en_US-lessac-medium.onnx.json"
```

Run from the repository root:
```powershell
python local\worker.py --topic "How a VFD controls pump pressure" --style industrial --language English --duration 180
```

Styles: industrial, cinematic, educational, documentary, social, custom.

Output: `output/local/final.mp4`, `job.json`, `narration.txt`, `narration.wav`, `render_report.json`, scene images and attribution metadata.

## Limitations of this first increment
- This worker uses a local text model, motion graphics and licensed photographic atmosphere. It does not yet synthesize photorealistic AI video clips.
- Speed and model quality depend on CPU/GPU/RAM. Qwen 7B may need a smaller model on low-memory PCs.
- Persian TTS requires a suitable local Piper voice. If not configured, the system must stop explicitly; no silent language substitution.
- This worker is not yet connected to the cloud dashboard queue. Secure outbound polling and authenticated artifact upload are the next integration step.
- Publishing remains manual.


CI note: Pull requests run the worker contract tests only; they do not start a video render.
