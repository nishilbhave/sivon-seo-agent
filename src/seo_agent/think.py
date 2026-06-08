"""THINK phase + the SENSE -> THINK growth loop.

THINK is a Gemini LlmAgent with a structured ``Decision`` output schema and no
tools — it reasons over the SENSE report (injected from session state via a
callable instruction) and emits the single highest-ROI move. The two phases are
composed with an ADK ``SequentialAgent`` so ADK orchestrates the handoff.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Optional

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.runners import InMemoryRunner
from google.genai import types

from . import config
from .agent import build_sense_agent
from .models import Decision

APP = "sivon-seo-agent"
USER = "loop"


def _render_citation_checks(checks: list[dict[str, Any]]) -> str:
    """Compact, model-readable rendering of the GEO CitationCheck set."""
    if not checks:
        return "(no GEO citation checks available this cycle)"
    lines: list[str] = []
    for c in checks:
        cited = "CITED" if c.get("brand_cited") else "NOT cited"
        comps = ", ".join(c.get("competitors_cited", [])[:5]) or "—"
        url = c.get("brand_url") or "—"
        lines.append(
            f"- prompt={c.get('prompt')!r} | brand={cited} | our_url={url} | "
            f"competitors_cited=[{comps}]"
        )
    return "\n".join(lines)


def _think_instruction(ctx: ReadonlyContext) -> str:
    sense = ctx.state.get("sense_report", "(SENSE report unavailable)")
    checks = ctx.state.get("citation_checks", []) or []
    geo_block = _render_citation_checks(checks)
    return f"""\
You are the THINK phase of an autonomous SEO/GEO growth agent. You are given two \
grounded signals: this week's SENSE report (live Search Console / GA4 / CrUX) and \
the GEO citation checks (whether the brand is cited when Google's AI answers its \
money prompts — engine = Gemini + Google Search grounding, an honest proxy for AI \
Overviews). Weigh BOTH in one ranking and emit the SINGLE highest-ROI move.

--- SENSE REPORT ---
{sense}
--- END SENSE REPORT ---

--- GEO CITATION CHECKS (brand-cited verdict + competitors cited instead) ---
{geo_block}
--- END GEO CITATION CHECKS ---

Choose exactly ONE move and return it in the required schema.

Classic-SEO rules:
- Weight by real impact (impressions/clicks at stake, position drop magnitude,
  business value of the page). Ground every field in the SENSE numbers; put the
  specific metrics you relied on in `evidence` (e.g. "position 9.2 -> 16.2").
- A decaying page that is already indexed is usually a strong move:
  move_type=refresh_decaying, target_url to that page, a concrete
  content_suggestion. If a specific target_url is worth re-crawling, set
  autonomous_action=request_recrawl. Otherwise none.

GEO rules (the citation-gap diagnosis — the POINT of this phase):
- A money prompt where brand=NOT cited while a competitor IS cited is a CITATION
  GAP. This property is GEO-first (low classic traffic; AI answers owned by
  competitors), so closing a citation gap is the highest-ROI move.
- HARD REQUIREMENT: if ANY prompt in the GEO CITATION CHECKS above shows
  brand=NOT cited with a competitor cited, you MUST make closing the
  highest-value such gap your move AND populate `citation_gap`. Do NOT reframe it
  as a purely classic SERP move to avoid the diagnosis, and do NOT leave
  citation_gap null in that case. If a competitor looks hard to beat, reflect
  that in `confidence` — never by skipping the diagnosis.
- `citation_gap` MUST be grounded in a real row from the checks above:
  - prompt: the EXACT uncited money prompt from the checks (verbatim).
  - winning_competitor: an ACTUAL competitor listed for that prompt above.
  - our_url: our page that should win this answer (empty "" if we have none yet).
  - missing_elements: ONLY values from this taxonomy — faq_schema, jsonld,
    answer_first_passage, comparison_table, sourced_stat, citation_capsule,
    freshness, entity_clarity. Pick the ones the winning page plausibly has that
    ours lacks.
  - recommended_action: MUST be one of these registry keys —
    generate_faq_schema, generate_jsonld, generate_citation_capsule (autonomous,
    structured markup/extraction — PREFER these, they ship safely with no human
    gate), or refresh_body_copy / draft_new_content (gated prose — only when the
    gap genuinely needs net-new writing, e.g. we have no page yet). Never invent
    an action name outside this list.
  - rationale: one honest sentence on the gap (not marketing copy).
- Mirror the action: if recommended_action is an autonomous structural action,
  set autonomous_action to the SAME value so the agent ships it. If it is a gated
  prose action, set autonomous_action=none and put the prepared brief/outline in
  content_suggestion (routed to human approval). Set move_type to the closest fit
  (e.g. fill_gap or refresh_decaying) and target_query to the gap's prompt.
- Use the classic signals to choose WHICH gap and to fill target_url/evidence,
  but the citation gap is the move whenever one exists.

Only if NO prompt shows a citation gap AND no classic signal is actionable, use
move_type=no_action honestly (and leave citation_gap null).

Indexation grounding (avoid false conclusions):
- A site or page that has impressions or positions in Search Console IS already
  indexed. Do NOT conclude site-wide deindexation from sitemap counts — the
  sitemap 'indexed' field is deprecated and always 0.
- Only claim an indexation gap when `gsc_url_inspect` explicitly returns a
  non-indexed verdict for a specific URL that also matters (has impressions or
  is a key page).
"""


def build_think_agent() -> LlmAgent:
    return LlmAgent(
        name="think_agent",
        model=config.MODEL,
        instruction=_think_instruction,
        output_schema=Decision,
        output_key="decision",
    )


def build_growth_loop() -> SequentialAgent:
    """SENSE -> THINK, orchestrated by ADK."""
    return SequentialAgent(
        name="growth_loop",
        sub_agents=[
            build_sense_agent(output_key="sense_report"),
            build_think_agent(),
        ],
    )


def _geo_pre_pass(
    property_url: str, prompts_limit: int, samples: int
) -> list[dict[str, Any]]:
    """Deterministically compute the GEO citation checks for THINK (no LLM/MCP).

    Mirrors ``geo_sense_demo``: pull money prompts from real GSC demand, then run
    a sampled grounded citation check per prompt. The structured result is seeded
    into session state so THINK reads a CitationCheck set alongside the SENSE
    report — reliable and testable without depending on SENSE choosing to call
    the GEO tool. (SENSE still runs its own GEO MCP call for its prose report, so
    grounding runs twice this cycle; the redundancy is an accepted tradeoff and a
    later cost-dedupe seam.)
    """
    # Lazy import: the vendored module does sibling-import sys.path side effects.
    from .google_api import geo_sense

    brand = geo_sense._property_host(property_url)
    prompts = geo_sense.money_prompts(property_url, limit=prompts_limit)
    checks: list[dict[str, Any]] = []
    for q in prompts:
        try:
            cc = geo_sense.check_citation(
                q, brand_domain=brand, samples=samples, model=config.GEO_MODEL
            )
            checks.append(cc.model_dump())
        except Exception:
            continue  # a failed prompt contributes nothing (graceful)
    return checks


def _validate_recommended_action(decision: Optional[dict[str, Any]]) -> None:
    """Fail loud if THINK's GEO diagnosis names an action ACT can't handle.

    The guardrail for the slop firewall: ``recommended_action`` MUST be a key in
    ``act.ACTION_REGISTRY``. A hallucinated action raises rather than silently
    flowing to ACT.
    """
    if not decision:
        return
    gap = decision.get("citation_gap")
    if not gap:
        return
    action = (gap or {}).get("recommended_action")
    # Lazy import to keep think.py importable without act.py's vendored deps.
    from .act import ACTION_REGISTRY

    if action not in ACTION_REGISTRY:
        raise ValueError(
            f"THINK recommended an unregistered action {action!r}. "
            f"recommended_action must be one of {sorted(ACTION_REGISTRY)}."
        )


def _coerce_decision(raw: Any) -> Optional[dict]:
    """Normalize the THINK output into a plain JSON dict (str-enums -> values)."""
    d: Optional[dict] = None
    if raw is None:
        return None
    if isinstance(raw, dict):
        d = raw
    elif isinstance(raw, str):
        try:
            d = json.loads(raw)
        except json.JSONDecodeError:
            return None
    elif hasattr(raw, "model_dump"):
        d = raw.model_dump()
    if d is None:
        return None
    # Re-validate through the schema and dump as JSON so enum members become
    # their string values (clean ledger + digest, no 'AutonomousAction.X' reprs).
    try:
        return Decision(**d).model_dump(mode="json")
    except Exception:
        return d


async def run_loop(
    property_url: str,
    verbose: bool = True,
    geo_prompts_limit: Optional[int] = None,
    geo_samples: Optional[int] = None,
) -> tuple[str, Optional[dict], list[str], list[dict[str, Any]]]:
    """Run SENSE -> THINK.

    Returns ``(sense_report, decision_dict, tool_calls, citation_checks)``.

    Before the agents run, a deterministic GEO pre-pass computes the citation
    checks and seeds them into the initial session state under ``citation_checks``
    so THINK reads a structured CitationCheck set alongside the SENSE report.
    ``geo_prompts_limit`` / ``geo_samples`` default to the weekly-batch config
    (``GEO_CHECK_MAX`` / ``GEO_SAMPLES``); the smoke demo passes a smaller subset.
    """
    prompts_limit = geo_prompts_limit if geo_prompts_limit is not None else config.GEO_CHECK_MAX
    samples = geo_samples if geo_samples is not None else config.GEO_SAMPLES

    # Deterministic GEO pre-pass (sync network calls → off the event loop).
    if verbose:
        print(f"  · GEO pre-pass: checking up to {prompts_limit} money prompts "
              f"({samples} samples each)…")
    citation_checks = await asyncio.to_thread(
        _geo_pre_pass, property_url, prompts_limit, samples
    )
    if verbose:
        gaps = sum(1 for c in citation_checks if not c.get("brand_cited"))
        print(f"  · GEO pre-pass: {len(citation_checks)} checks, {gaps} citation gap(s).")

    loop = build_growth_loop()
    runner = InMemoryRunner(agent=loop, app_name=APP)
    session = await runner.session_service.create_session(
        app_name=APP, user_id=USER, state={"citation_checks": citation_checks}
    )

    prompt = (
        f"Run this week's growth cycle for {property_url}. SENSE the live data "
        "(striking-distance, decay, organic pages, indexation, Core Web Vitals), "
        "then decide the single highest-ROI move."
    )
    msg = types.Content(role="user", parts=[types.Part(text=prompt)])

    tool_calls: list[str] = []
    async for event in runner.run_async(
        user_id=USER, session_id=session.id, new_message=msg
    ):
        for call in event.get_function_calls() or []:
            tool_calls.append(call.name)
            if verbose:
                print(f"  → {call.name}({dict(call.args or {})})")

    sess = await runner.session_service.get_session(
        app_name=APP, user_id=USER, session_id=session.id
    )
    sense_report = sess.state.get("sense_report", "")
    decision = _coerce_decision(sess.state.get("decision"))
    _validate_recommended_action(decision)  # fail loud on an invented action
    return sense_report, decision, tool_calls, citation_checks
