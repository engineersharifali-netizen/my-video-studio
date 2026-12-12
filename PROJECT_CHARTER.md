# Sharif Automation Growth OS — Project Charter

**Status:** Approved — Phase 1 active  
**Program window:** 90 days from approval (2026-12-12)  
**Project owner:** Ali Sharif  
**System of record:** this repository  
**Primary business asset:** existing Sharif Automation YouTube channel

## 1. Mission

Build a repeatable, quality-controlled content operating system that grows the existing Sharif Automation channel toward YouTube Partner Program eligibility, then converts the audience into qualified demand for engineering education, digital products and automation services.

This is one project: channel growth supported by an internal production and analytics system. The Studio is an enabling tool, not a separate product objective.

## 2. Priority and exclusions

### In scope
- Existing Sharif Automation channel audit and baseline.
- Research and prioritization of Industrial Automation topics.
- Long-form video production as the primary watch-time engine.
- Shorts derived from long-form videos for discovery.
- Technical and editorial quality gates.
- Human approval before publishing.
- YouTube performance measurement and iteration.
- Repurposing approved material for LinkedIn and other channels only when it does not slow YouTube delivery.

### Paused
- SharifVFDS product/platform and Android app development.
- Universal VFD Commissioning Kit development.
- Other YouTube channels and unrelated content projects.
- New platform/tool experiments, including building a separate Kanban/agent platform.
- Any unrelated automation or recurring side-project work.

Paused work is preserved; it is not deleted. The daily SharifVFDS automation was paused on 2026-12-12.

## 3. Operating constraints

- Zero-paid-API / free and open-source first.
- Existing Windows target: Intel Core i5-1235U, 16 GB RAM, Intel Iris Xe.
- Local-first production using the existing Qwen 2.5 3B, Piper TTS, Pillow and FFmpeg pipeline.
- Do not claim generative photorealistic video capability: current visual output is licensed still photography plus motion graphics.
- Do not use stock photography as evidence for wiring, terminals, parameters, ratings or safety procedures.
- Technical claims must be grounded in manufacturer documentation or other authoritative sources and reviewed by the owner.
- Publishing, scheduling and account changes require explicit owner approval.
- No deletion, redesign or destructive change to existing channel assets without review and approval.

## 4. 90-day outcomes

1. Establish a verified channel-performance baseline from YouTube Studio.
2. Complete one end-to-end production workflow that can repeatedly produce a review-ready video.
3. Establish a sustainable publishing cadence based on actual production capacity; initial planning target is one long-form video and three to five derived Shorts per week, subject to validation.
4. Implement a human approval gate and a documented publishing checklist.
5. Establish weekly analytics review using impressions, CTR, views, average view duration, audience retention, watch hours, subscribers gained and traffic sources.
6. Identify and test the first credible audience monetization pathway without distracting from channel eligibility.

YouTube Partner Program eligibility thresholds and regional availability must be checked against current official YouTube guidance and the channel's Earn tab. Do not hard-code eligibility assumptions in the application.

## 5. Phase plan

- **Phase 1 — Foundation (Days 1–14):** audit channel, freeze scope, document architecture and workflow, validate local production environment, deliver first review-ready pilot.
- **Phase 2 — Consistent production (Days 15–30):** stabilize templates and repeatable production.
- **Phase 3 — Automation (Days 31–60):** automate reliable repetitive steps, approval and analytics capture.
- **Phase 4 — Growth and monetization (Days 61–90):** optimize based on data and validate a first revenue offer.

## 6. Decision rights

The owner approves:
- Topic direction and content positioning.
- Technical claims where uncertainty remains.
- Final script and final video.
- Thumbnail/title/description package.
- Every publish or schedule action.
- New paid services, APIs or infrastructure.

The system may prepare drafts, run tests and report recommendations. It may not publish or spend money autonomously.

## 7. Definition of done

A phase is complete only when its acceptance tests pass, evidence is recorded, limitations are disclosed, and the owner can inspect the deliverables. A plan, generated draft or untested code is not proof of completion.
