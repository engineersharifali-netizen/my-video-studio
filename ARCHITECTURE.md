# Sharif Automation Growth OS — Architecture

**Status:** Phase 1 baseline  
**Repository:** `engineersharifali-netizen/my-video-studio`  
**Branch:** `phase-1/growth-os-foundation`

## 1. Architecture principle

Extend the existing Multi-Agent Video Studio into a channel-growth operating system. Preserve the working local production engine. Add only the missing planning, approval, publishing-preparation and analytics capabilities needed for the existing Sharif Automation channel.

The project is not a general-purpose social-media SaaS and is not a new video-generation model.

## 2. Current verified baseline (from repository source)

- Local Windows Studio served by FastAPI/Uvicorn at `127.0.0.1:8766`.
- Local worker launched as a subprocess.
- Ollama local model default: `qwen2.5:3b`.
- Local voice synthesis via Piper TTS.
- Scene composition and motion graphics via Pillow + FFmpeg.
- FFprobe used for final media checks.
- Optional encrypted job queue stored in a GitHub repository and polled over outbound HTTPS.
- Current server health endpoint checks Ollama/model, FFmpeg/FFprobe, Piper, voice model and cloud queue.
- Current visual mode is licensed-photo motion graphics; GPU video generation is explicitly disabled.
- Current publishing remains manual.
- Research has no verified live web-search connector in the local runtime.

Source files inspected on `main`: `README.md`, `local/README.md`, `local/studio_server.py`, `local/worker.py`, `local/requirements.txt`, `local/setup-existing.ps1`, `local/launch-studio.ps1`.

## 3. Target logical components

1. **Channel Baseline & Strategy**
   - Store channel URL, target audience, content pillars and verified YouTube Studio baseline.
   - Track date range and provenance for every imported metric.
   - Keep YPP eligibility checks linked to current official guidance and Studio's Earn tab.

2. **Research & Topic Backlog**
   - Capture topic, audience problem, search intent, evidence/source links, technical risk, format and priority.
   - Mark sources as verified, unverified lead or owner-supplied.
   - Never present model-generated citations as verified evidence.

3. **Production Pipeline**
   - Reuse existing research, script, director, editorial QA, asset, voice, render and media QA agents.
   - Long-form is the primary format. Shorts should be derived from approved long-form material where practical.
   - Keep engineering diagrams and technical illustrations source-grounded.

4. **Review & Approval**
   - Use explicit states: `IDEA` → `RESEARCHED` → `SCRIPT_DRAFT` → `SCRIPT_REVIEW` → `PRODUCTION` → `VIDEO_QA` → `READY_FOR_OWNER_REVIEW` → `APPROVED` → `PUBLISHED`.
   - Only the owner can transition content to `APPROVED`.
   - Failed QA or missing evidence returns the item to revision; it must not silently pass.

5. **Publishing Preparation**
   - Prepare title, description, thumbnail, chapters, tags where useful, captions and a publishing checklist.
   - No direct publishing or scheduling until separately approved and tested.

6. **Analytics & Learning**
   - Capture impressions, CTR, views, watch time, average view duration, retention, subscribers gained, traffic sources and returning/new viewers where available.
   - Record observation date and reporting window.
   - Compare like-for-like video age windows; avoid comparing a 24-hour result to a 90-day result.
   - Use evidence to update topic and packaging decisions.

## 4. Data and storage

- Keep local generated media and job artifacts in the existing output folders.
- Keep secrets only in local `.env`; never commit tokens, credentials or private channel exports.
- Preserve the existing encrypted cloud-queue design; queue metadata may remain visible, payload content must remain encrypted.
- Introduce structured records only where needed. Prefer the existing SQLite direction for persistent project data; do not add a database migration until current storage and code are inspected.
- Every metric record must include source, reporting period, retrieval date and units.

## 5. Runtime and resource constraints

- Target PC: i5-1235U / 16 GB RAM / Intel Iris Xe.
- Keep local LLM at Qwen 2.5 3B unless measured tests justify a change.
- Avoid heavyweight local video-generation models on this hardware.
- Keep rendering sequential; the existing server allows one active render at a time.
- Provide graceful failure and actionable logs for missing Ollama, Piper, FFmpeg or voice assets.

## 6. Security and governance

- Bind the local server to loopback only unless an explicit security review approves otherwise.
- Never expose the local worker or GitHub token publicly.
- Never log secrets.
- Treat retrieved web pages and generated model output as untrusted input.
- Keep final publishing behind owner approval.
- Do not modify channel content or credentials as part of Phase 1 audit.

## 7. Incremental delivery order

1. Verify the current repository and local runtime.
2. Establish channel baseline and content positioning.
3. Define production states and review checklist.
4. Run one pilot end-to-end through the existing engine.
5. Add only the smallest missing foundation feature demonstrated by the pilot.
6. Defer dashboard redesign, multi-platform auto-publishing and additional agents until the workflow proves they are needed.
