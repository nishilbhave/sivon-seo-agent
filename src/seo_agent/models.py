"""Structured schemas for the growth loop (THINK output, ledger entries)."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class MoveType(str, Enum):
    REFRESH_DECAYING = "refresh_decaying"
    NUDGE_STRIKING_DISTANCE = "nudge_striking_distance"
    FILL_GAP = "fill_gap"
    RESOLVE_CANNIBALIZATION = "resolve_cannibalization"
    FIX_INDEXATION = "fix_indexation"
    NO_ACTION = "no_action"


class AutonomousAction(str, Enum):
    # The safe, verifiable crawl-request: resubmit sitemaps (advances
    # last_submitted) + ping the Indexing API (reported transparently).
    REQUEST_RECRAWL = "request_recrawl"
    NONE = "none"


class Decision(BaseModel):
    """The single highest-ROI growth move chosen by the THINK phase.

    Every field must be grounded in the SENSE data — no invented metrics.
    """

    move_type: MoveType = Field(description="The category of the chosen move.")
    target_url: str = Field(
        default="",
        description="The specific page URL to act on (empty for a net-new gap).",
    )
    target_query: str = Field(
        default="", description="The query/topic the move targets."
    )
    rationale: str = Field(
        description="Why this is the single highest-ROI move, citing the numbers."
    )
    evidence: list[str] = Field(
        default_factory=list,
        description="Specific metrics from SENSE that justify this (e.g. 'dropped 9.2->16.2').",
    )
    expected_impact: str = Field(
        description="What measurable change to expect (clicks/position/indexation)."
    )
    content_suggestion: str = Field(
        default="",
        description="Concrete content move: angle, title, sections to add/refresh.",
    )
    autonomous_action: AutonomousAction = Field(
        default=AutonomousAction.NONE,
        description="The safe action the agent may execute itself, no human gate.",
    )
    confidence: float = Field(
        default=0.5, ge=0.0, le=1.0, description="Confidence in this decision (0-1)."
    )
