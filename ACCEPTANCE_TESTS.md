# Phase 1 — Acceptance Tests

**Phase window:** Days 1–14  
**Status:** Not yet passed; evidence must be recorded during execution.

## A. Project control
- [ ] This repository is the single active source of truth for Sharif Automation Growth OS.
- [ ] Side-project automation is paused and no unrelated scheduled work remains active.
- [ ] Existing project assets are preserved; no destructive changes were made.
- [ ] Owner approval gate is documented and enforced in the workflow.

## B. Channel audit
- [ ] Correct existing channel URL and handle are recorded.
- [ ] YouTube Studio Overview metrics captured for a defined 90-day reporting window.
- [ ] Content analytics and top videos captured for the same window.
- [ ] Subscribers, views, watch time, impressions, CTR, average view duration, retention and traffic sources recorded where available.
- [ ] Earn tab / current YPP eligibility status reviewed.
- [ ] Baseline includes screenshot/export evidence and retrieval date.
- [ ] No channel content or settings changed during the audit.

## C. Local production environment
- [ ] Windows version and hardware confirmed against the recorded target.
- [ ] Python 3.11 available.
- [ ] Ollama responds and Qwen 2.5 3B is present.
- [ ] Piper executable and configured voice model are available.
- [ ] FFmpeg and FFprobe are available.
- [ ] Studio starts on loopback at 127.0.0.1:8766.
- [ ] `/api/health` returns accurate dependency status.
- [ ] One sample job completes without manual code edits.
- [ ] Logs and render report are inspected; output is playable end-to-end.

## D. Pilot content
- [ ] Topic selected from channel evidence and audience fit.
- [ ] Research brief contains traceable sources and uncertainty labels.
- [ ] Script passes technical and editorial review.
- [ ] Storyboard matches narration and does not invent technical details.
- [ ] Final video passes FFprobe and human visual/audio inspection.
- [ ] Thumbnail, title, description and captions are ready.
- [ ] Owner has approved or returned the pilot with documented corrections.
- [ ] No upload or schedule occurred without explicit approval.

## E. Phase 1 exit criteria
Phase 1 is complete only when:
1. Channel baseline is documented.
2. Local production environment is verified.
3. At least one pilot video is ready for owner review.
4. Workflow and acceptance evidence are stored in the repository.
5. Remaining blockers and next steps are explicit.

## Evidence log

| Test | Result | Evidence / date | Notes |
|---|---|---|---|
| Repository baseline | In progress | 2026-12-12 | README and core local scripts inspected on main |
| Side-project automation pause | Passed | 2026-12-12 | SharifVFDS daily automation paused |
| Channel analytics audit | Blocked | Pending owner Studio data | No authenticated Studio data in this execution |
| Local runtime verification | Not run | Pending local PC access | Repository code inspected only |
| Pilot production | Not run | Pending runtime and channel audit | No output claimed |
