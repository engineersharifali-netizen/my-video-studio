# Sharif Automation Multi-Agent Video Studio

A private-cloud intake dashboard with a Windows local-first multi-agent video production worker.

## Architecture

- Hatchable dashboard: creates jobs and reads their status; it remains private.
- Public GitHub repository: stores only AES-GCM encrypted queue payloads through the Contents API; job IDs and timestamps remain visible, but topic, script instructions and job details are encrypted.
- Windows Studio: polls the private queue over outbound HTTPS; no inbound port forwarding or public desktop endpoint is required.
- Local agents: Ollama Qwen 2.5 3B for research, script, direction and editorial QA.
- Voice: Piper TTS running locally.
- Visuals: scene-specific Wikimedia Commons photos with permissive/public-domain license filtering and attribution metadata.
- Render: Pillow + FFmpeg for animated stills, camera movement, scene composition, narration and SRT captions.
- Final QA: FFprobe verifies the MP4 streams, duration and dimensions before marking it ready for review.

## Important hardware decision

The target PC is Intel Core i5-1235U, 16 GB RAM and Intel Iris Xe integrated graphics. The system uses Qwen 2.5 3B and does not attempt to run GPU-heavy Wan/ComfyUI video generation on this hardware.

The current no-paid-API visual pipeline creates cinematic-style motion from licensed still photography and motion graphics. It does **not** generate photorealistic AI video clips. Engineering-critical diagrams must be source-grounded and reviewed; stock photos are never used as wiring or terminal evidence.

## Windows setup

From the repository root, run PowerShell:

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.\local\setup-existing.ps1
.\local\launch-studio.ps1
~~~

Open http://127.0.0.1:8766. The setup script reuses installed Python 3.11, Ollama and FFmpeg, installs the Python dependencies, and downloads the English Piper voice only if missing.

The setup script asks for the same fine-grained GitHub token already configured in the private Hatchable project's GITHUB_ACTIONS_TOKEN secret. This token also derives the AES-GCM queue encryption key. It can optionally register a Windows Task Scheduler job to start the worker automatically at sign-in. The token needs Contents read/write permission for this repository. It is stored only in the local .env file, which is gitignored. Queue payloads are encrypted before being committed; do not commit the token or .env file.

## Job flow

1. Create a job in the private Hatchable dashboard.
2. Hatchable writes queue/jobs/<id>.json to the private repository.
3. The Windows Studio claims the job and runs the local agent graph.
4. Progress and the final review link are written back to the same queue file.
5. The dashboard synchronizes the queue state. The final video is served from the local Studio at 127.0.0.1:8766.
6. Review and publish manually.

The PC and Studio must be running to process queued jobs. If the optional startup task is installed, the worker starts at Windows sign-in. If the PC is off, jobs remain queued.

## Local-only mode

The Studio can also create and render jobs directly from its local interface without a GitHub token. Only cloud dashboard queue synchronization requires the token.

## Test suite

GitHub Actions runs the unit and renderer smoke tests on pull requests. The test suite covers agent payload validation, local UI imports, scene image generation, FFmpeg zoompan rendering and the private queue helper contract.

## Current limitations

- Research is model-assisted but does not have a verified live web-search connector. Suggested sources are leads, not verified citations.
- The default Piper voice is English. Persian requires a separately installed compatible Piper voice model.
- The current visual engine uses licensed photography and motion graphics; generative cinematic video is not available on this PC without additional GPU/cloud compute.
- Automatic social publishing is intentionally not enabled.
