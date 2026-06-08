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
    # Safe actions the agent may execute itself with NO human gate — they emit
    # markup/metadata/extraction, never net-new visible prose, so they clear the
    # slop firewall. Gated prose actions (refresh_body_copy, draft_new_content,
    # publish_content) are deliberately NOT here: they are valid
    # CitationGap.recommended_action strings, but never carried as an autonomous
    # action. Each value is also a key in act.ACTION_REGISTRY.
    #
    # The safe, verifiable crawl-request: resubmit sitemaps (advances
    # last_submitted) + ping the Indexing API (reported transparently).
    REQUEST_RECRAWL = "request_recrawl"
    # GEO citability markup/extraction — registered in Phase 2, generators land
    # in Phase 3. All autonomous (structured data, not prose).
    GENERATE_JSONLD = "generate_jsonld"
    GENERATE_FAQ_SCHEMA = "generate_faq_schema"
    GENERATE_CITATION_CAPSULE = "generate_citation_capsule"
    NONE = "none"


class MissingElement(str, Enum):
    """The fixed taxonomy of citability elements a winning page can have that
    ours lacks. Constraining the GEO diagnosis to this enum (no free-form
    "improve the content") lets ACT map each gap to a concrete handler.
    """

    FAQ_SCHEMA = "faq_schema"
    JSONLD = "jsonld"
    ANSWER_FIRST_PASSAGE = "answer_first_passage"
    COMPARISON_TABLE = "comparison_table"
    SOURCED_STAT = "sourced_stat"
    CITATION_CAPSULE = "citation_capsule"
    FRESHNESS = "freshness"
    ENTITY_CLARITY = "entity_clarity"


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
    citation_gap: "CitationGap | None" = Field(
        default=None,
        description="The GEO diagnosis — populated ONLY when the chosen move is "
        "GEO-driven (a money prompt where a competitor is cited and we are not).",
    )
    confidence: float = Field(
        default=0.5, ge=0.0, le=1.0, description="Confidence in this decision (0-1)."
    )


class CitationGap(BaseModel):
    """Why we lost a citation: what the winning competitor page has that ours
    lacks, as a structured, registry-actionable diagnosis (not prose advice).

    Emitted by THINK when it picks a GEO move. ``missing_elements`` are drawn
    from the fixed ``MissingElement`` taxonomy and ``recommended_action`` MUST be
    a key in ``act.ACTION_REGISTRY`` (validated downstream, fails loud otherwise).
    """

    prompt: str = Field(description="The money query where we are not cited.")
    our_url: str | None = Field(
        default=None, description="Our page that should be winning this answer, if any."
    )
    winning_competitor: str | None = Field(
        default=None, description="The cited source we are losing to."
    )
    missing_elements: list[MissingElement] = Field(
        default_factory=list,
        description="Citability elements the winning page has that ours lacks.",
    )
    recommended_action: str = Field(
        description="The fix to ship — MUST be a key in act.ACTION_REGISTRY."
    )
    rationale: str = Field(
        description="One honest sentence on the gap; not marketing copy."
    )


class CitationCheck(BaseModel):
    """Whether the brand is cited when an AI answers one of its money prompts.

    The GEO-SENSE signal: produced by issuing a Gemini + Google-Search grounded
    generation (the honest proxy for Google's AI answer surface) and matching the
    property's host against the cited sources. The brand-cited verdict is a free
    domain match over the returned citations — never an LLM judgement.
    """

    prompt: str = Field(description="The money query (a top GSC query by impressions).")
    engine: str = Field(
        default="gemini_grounding",
        description="Honest proxy for Google's AI answer surface (not literal AIO).",
    )
    brand_cited: bool = Field(
        description="Majority verdict across samples: was any of our URLs cited?"
    )
    brand_url: str | None = Field(
        default=None, description="Which of our URLs was cited, if any."
    )
    cited_sources: list[str] = Field(
        default_factory=list, description="All hosts/URLs the engine cited (deduped)."
    )
    competitors_cited: list[str] = Field(
        default_factory=list, description="Cited sources that are not ours."
    )
    samples: int = Field(
        default=3, description="Grounded runs aggregated for this verdict."
    )
    checked_at: str = Field(default="", description="ISO8601 timestamp of the check.")
