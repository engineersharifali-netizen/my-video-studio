# Sharif Automation Personal AI Video Studio — Production Contract

## Locked decisions
- Zero-cost / open-source first. No paid API, hosted GPU, stock subscription, or new infrastructure without explicit approval.
- Cloud-first execution on GitHub Actions. GitHub Actions quotas and artifact retention are operational constraints, not unlimited free compute.
- Hybrid visuals: licensed stock footage for atmosphere, user-approved original visuals, and deterministic motion graphics. Stock imagery must never be represented as a wiring diagram or model-specific technical evidence.
- Language target: separate English and Persian deliverables. "Both" means two independently reviewed outputs, not one mixed-language narration.
- Private workspace. Final publishing is always manual and requires the user's explicit final approval.

## Checkpoint pipeline
1. Intake — topic, audience, format, duration, language, engineering constraints.
2. Research — source list, claim register, uncertainty flags.
3. Script review — narration, hook, CTA, fact-check list. Requires user approval.
4. Storyboard review — scene timing, visual bible, continuity and asset prompts. Requires user approval.
5. Asset review — license/attribution validation and approval of every engineering-critical visual.
6. Audio — separate narration and captions for each requested language.
7. Render — Remotion/HyperFrames/FFmpeg composition; scene-level regeneration should not invalidate approved stages.
8. Quality control — media probe, duration/resolution/fps/audio checks, caption checks, source/attribution checks, engineering checklist.
9. Final review — MP4, thumbnail, title, description, captions, source/credit bundle.
10. Ready for manual publish — terminal state only. No YouTube, TikTok, Instagram, Facebook or LinkedIn publishing credentials or upload action are part of the worker.

## State and approval rules
- Approval defaults to false. A stage cannot be bypassed.
- Script approval is required before storyboard review.
- Storyboard approval is required before asset review.
- Asset approval is required before audio/render.
- Final approval only marks the package ready for manual publishing; it never enables an automated publish action.
- Each approval event and stage transition must be persisted with a timestamp and actor in the production database.

## Zero-budget provider policy
- Baseline: GitHub Actions runner, Python, FFmpeg, Pillow, Piper where a supported voice is available, and openly licensed assets with recorded attribution.
- No paid provider fallback. If a requested language/voice or asset cannot be produced with the approved free stack, stop at that checkpoint and report the limitation rather than silently substituting.
- OpenMontage is an architectural reference, not a blind dependency. Its AGPL-3.0 obligations must be reviewed before copying or embedding code.

## Current implementation status (2026-11-28)
- Existing GitHub worker can render a template-based English MP4 using Piper/Pillow/FFmpeg.
- Existing run 46062594988 completed successfully and generated an MP4 artifact, but Commons returned zero usable images; the result was graphics-card based rather than a verified hybrid video.
- The deployed intake currently submits directly to render. Script/storyboard/asset approval checkpoints and true bilingual rendering are not yet wired end-to-end.
- `worker/pipeline_contract.py` establishes a tested contract for stages and non-publishing behavior. It is a foundation, not proof that the complete production UI/backend is already implemented.
