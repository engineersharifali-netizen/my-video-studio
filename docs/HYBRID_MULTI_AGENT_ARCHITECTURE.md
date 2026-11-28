# Hybrid Multi-Agent Video Production System

## Locked decisions
- Hybrid deployment: private cloud dashboard + outbound-only Windows worker.
- Local-first AI and rendering. No paid APIs or subscriptions are required by the worker.
- The system never reports an MP4 ready until FFprobe verifies the artifact.
- Engineering-critical claims and visuals require source verification. Generic stock photos are not evidence for wiring or terminal layouts.
- Publishing stays manual.

## Agent graph
Topic Intake -> Research Agent -> Script Agent -> Director Agent -> Asset Agent -> Voice Agent -> Motion/Render Agent -> QA Agent -> MP4 delivery.

Each agent returns a structured artifact. Failed validation stops the graph and records a reason; it must not silently skip to the next stage.

## Runtime
- Cloud: existing Hatchable app remains the private intake/status interface.
- Windows: Python worker, Ollama, Piper, FFmpeg and Pillow.
- Communication: Windows worker polls cloud over HTTPS; no inbound port forwarding or public desktop endpoint.
- Delivery: worker uploads verified MP4 and metadata to private project storage.

## First implementation increment
local/worker.py runs Research, Script and Director roles against a local Ollama model, uses the existing Commons asset helper, synthesizes narration with Piper and renders MP4 with FFmpeg.

This is an executable local pipeline foundation, not yet a fully integrated queue service. Cloud job claiming, authenticated artifact upload, background service management, automated QA policy and model-specific engineering source retrieval remain follow-up integration work.

## Acceptance criteria
1. A topic and style can be submitted from Windows.
2. Local Ollama produces a valid research brief, script and scene plan.
3. Piper produces narration in the requested language; unsupported voices fail explicitly.
4. FFmpeg produces a playable MP4.
5. FFprobe confirms non-zero duration, video stream, audio stream and expected dimensions.
6. Job metadata and asset attributions are saved.
7. No paid API key is required.
8. The cloud queue can later trigger the worker through outbound polling only.
