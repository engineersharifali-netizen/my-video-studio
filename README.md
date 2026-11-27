# Sharif Automation Cloud Video Worker

A GitHub Actions-hosted, open-source rendering worker for the Sharif Automation Video Agent.

## Current engine

- Piper TTS (offline English narration; no paid TTS API)
- Pillow (brand-safe technical title cards)
- FFmpeg (video encoding and audio muxing)
- GitHub Actions (ephemeral cloud runner; no rendering on the user's PC)

The worker currently creates a narrated motion-graphics explainer from a deterministic engineering-safe script template. It does **not** generate cinematic AI footage or model-specific wiring diagrams. It intentionally avoids inventing terminal names, parameter values, ratings, or electrical connections.

## Why OpenMontage is not embedded as a runtime API

OpenMontage is agent-first: a coding assistant orchestrates its pipelines and tools. It is not a standalone HTTP rendering service. Its main repository is AGPL-3.0. This worker uses compatible open-source building blocks (Piper, FFmpeg, and programmatic composition) behind a separate service boundary. A future OpenMontage integration requires a dedicated orchestrator and AGPL compliance review.

## Required secrets

1. In the Hatchable project Setup page, add:
   - `GITHUB_ACTIONS_TOKEN`: fine-grained GitHub PAT for this repository, with Contents: Read and write (to dispatch repository events).
   - `VIDEO_WORKER_CALLBACK_TOKEN`: a long random shared token.
2. In this repository Settings → Secrets and variables → Actions, add:
   - `VIDEO_WORKER_CALLBACK_TOKEN`: the exact same shared token.

Never commit either secret.

## Artifact delivery

Each successful run uploads `output/final.mp4` as a GitHub Actions artifact for 7 days. The dashboard links to the workflow run so the MP4 can be downloaded from its Artifacts section.

## Known limitation

The first zero-key release supports English narration only. Persian TTS is rejected explicitly rather than silently substituted. Cloud rendering uses GitHub-hosted runner quotas and is not an unlimited free compute service.
