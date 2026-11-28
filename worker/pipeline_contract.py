"""Production pipeline contract for Sharif Automation Video Studio.

This module is intentionally provider-free and safe to run in GitHub Actions.
It defines durable stage names and enforces human approval gates. It does not
publish content; publication remains a manual action outside this worker.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

STAGES = (
    "intake",
    "research",
    "script_review",
    "storyboard_review",
    "asset_review",
    "audio",
    "render",
    "quality_control",
    "final_review",
    "ready_for_manual_publish",
)
LANGUAGES = ("English", "Persian", "Both")


class GateError(ValueError):
    """Raised when a production stage is entered without required approval."""


@dataclass
class ProductionState:
    topic: str
    language: str = "Both"
    stage: str = "intake"
    approvals: dict[str, bool] = field(default_factory=lambda: {
        "script": False,
        "storyboard": False,
        "assets": False,
        "final": False,
    })
    publication_enabled: bool = False
    history: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.topic = str(self.topic).strip()
        if not self.topic:
            raise GateError("A non-empty topic is required.")
        if self.language not in LANGUAGES:
            raise GateError(f"Unsupported language mode: {self.language}")
        if self.stage not in STAGES:
            raise GateError(f"Unknown production stage: {self.stage}")
        # Publishing is deliberately not part of this pipeline.
        self.publication_enabled = False

    def approve(self, gate: str, approved: bool) -> None:
        if gate not in self.approvals:
            raise GateError(f"Unknown approval gate: {gate}")
        self.approvals[gate] = bool(approved)
        self.history.append({"event": "approval", "gate": gate, "approved": bool(approved)})

    def advance(self, next_stage: str) -> None:
        if next_stage not in STAGES:
            raise GateError(f"Unknown production stage: {next_stage}")
        current_index = STAGES.index(self.stage)
        next_index = STAGES.index(next_stage)
        if next_index != current_index + 1:
            raise GateError("Stages must advance one checkpoint at a time.")
        required = {
            "asset_review": "storyboard",
            "audio": "assets",
            "render": "assets",
            "quality_control": "assets",
            "final_review": "assets",
            "ready_for_manual_publish": "final",
        }
        if self.stage == "script_review" and not self.approvals["script"]:
            raise GateError("Script approval is required before storyboard review.")
        if self.stage == "storyboard_review" and not self.approvals["storyboard"]:
            raise GateError("Storyboard approval is required before asset review.")
        if self.stage == "asset_review" and not self.approvals["assets"]:
            raise GateError("Asset approval is required before audio production.")
        if next_stage == "ready_for_manual_publish" and not self.approvals["final"]:
            raise GateError("Final user approval is required before marking the package ready.")
        self.stage = next_stage
        self.history.append({"event": "stage", "stage": next_stage})

    def can_publish(self) -> bool:
        return False


def validate_job_payload(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise GateError("Job payload must be an object.")
    topic = str(payload.get("topic") or "").strip()
    language = str(payload.get("language") or "Both")
    state = ProductionState(topic=topic, language=language)
    return {
        "topic": state.topic,
        "language": state.language,
        "stage": state.stage,
        "approvals": dict(state.approvals),
        "publication_enabled": False,
    }
