# Sharif Automation — Hybrid Multi-Agent Video Studio

This repository contains the local Windows production engine and the cloud queue connector for Sharif Automation.

## What the current local engine does

1. Research Agent — creates a structured research brief, confidence labels and uncertainty flags.
2. Script Agent — writes narration and a 6–10 scene plan.
3. Director Agent — defines the visual bible, camera language and continuity notes.
4. Editorial QA Agent — checks internal consistency and flags unsupported claims. This is an AI review, not external fact verification.
5. Asset Agent — searches Wikimedia Commons for scene-specific photos, rejects non-commercial license classes and records attribution.
6. Voice Agent — generates narration with local Piper TTS.
7. Render Agent — creates animated scenes with Pillow and FFmpeg, including camera movement, audio and SRT captions.
8. QA Agent — uses FFprobe to verify that the final MP4 has video, audio, valid dimensions and non-zero duration.

## Hardware-aware configuration

The target Windows PC is Intel Core i5-1235U, 16 GB RAM and Intel Iris Xe integrated graphics. The default language model is the already-installed qwen2.5:3b. The system deliberately does not download Qwen 7B or attempt GPU-only video models on this machine.

The current zero-paid-API visual engine is licensed photographic assets plus animated motion graphics. It does not claim to generate photorealistic AI video clips. Wan/ComfyUI video generation is not enabled on this hardware.

## Setup on the existing Windows PC

Run PowerShell from the repository root:

~~~powershell
Set-ExecutionPolicy -Scope Process Bypass
.\local\setup-existing.ps1
.\local\launch-studio.ps1
~~~

Open http://127.0.0.1:8766. The setup script reuses installed Python, Ollama and FFmpeg, installs the Python dependencies, downloads the English Piper voice only if missing, and can optionally register the worker to start at Windows sign-in. Remove that task with local/remove-startup-task.ps1.

## Manual CLI

~~~powershell
.\.venv\Scripts\python.exe local\worker.py --topic "How a VFD controls an induction motor" --style industrial --language English --duration 180 --format long
~~~

Styles: industrial, educational, cinematic, documentary, social.

Outputs are saved in output/jobs/<job-id>/ by the Studio UI, or output/local/ when the CLI default is used. The folder contains final.mp4, narration.wav, narration.txt, captions.srt, scene images, job.json, license attribution and render_report.json.

## Private cloud queue mode

The Hatchable dashboard remains private. It writes AES-GCM encrypted jobs to the public GitHub repository using the existing GITHUB_ACTIONS_TOKEN secret. The Windows Studio polls the repository over outbound HTTPS, decrypts the payload using the same token-derived key, and claims jobs by updating each queue file with its current GitHub SHA. Job IDs and timestamps are visible in the public repository; job content is encrypted.

To enable it:
1. Use the same fine-grained GitHub token configured in Hatchable Setup (Contents read/write for this repository). The token is also used to derive the AES-GCM queue encryption key.
2. Paste that token into the local .env file when setup-existing.ps1 prompts.
3. Keep the Windows Studio running while cloud jobs are expected, or accept the optional Windows Task Scheduler startup prompt during setup.

No inbound port forwarding and no public Hatchable endpoint are required. The queue payload is encrypted at rest in the public code repository. If the PC is off, jobs remain queued. Local-only job creation works without the token.

## Important limitations

- The worker generates English narration by default. Persian requires a matching local Piper voice model and must be configured separately.
- Wikimedia Commons photos are atmospheric context only. They are never used as technical diagrams or proof of a wiring arrangement.
- The AI research agent does not have a verified live web-search connector in this local runtime. Source URLs suggested by the model are leads, not confirmed citations.
- Engineering-critical details (terminal layouts, parameters, ratings, protection settings and wiring) require manufacturer manuals and human review.
- Publishing remains manual. The Studio generates and previews the MP4; it does not auto-publish to social networks.
