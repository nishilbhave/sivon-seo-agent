"""THINK phase + the SENSE -> THINK growth loop.

THINK is a Gemini LlmAgent with a structured ``Decision`` output schema and no
tools — it reasons over the SENSE report (injected from session state via a
callable instruction) and emits the single highest-ROI move. The two phases are
composed with an ADK ``SequentialAgent`` so ADK orchestrates the handoff.
"""

from __future__ import annotations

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


def _think_instruction(ctx: ReadonlyContext) -> str:
    sense = ctx.state.get("sense_report", "(SENSE report unavailable)")
    return f"""\
You are the THINK phase of an autonomous SEO/GEO growth agent. Below is this \
week's SENSE report, grounded in live Google Search Console / GA4 / CrUX data:

--- SENSE REPORT ---
{sense}
--- END SENSE REPORT ---

Choose the SINGLE highest-ROI growth move and return it in the required schema.

Rules:
- Pick exactly ONE move. Weight by real impact (impressions/clicks at stake,
  position drop magnitude, business value of the page).
- Ground every field in the SENSE numbers. Put the specific metrics you relied
  on in `evidence` (e.g. "position 9.2 -> 16.2", "55 impressions, 0 clicks").
- A decaying page that is already indexed is usually the top move: set
  move_type=refresh_decaying, target_url to that page, and a concrete
  content_suggestion (angle, what to add/update).
- For the autonomous_action: if there is a specific target_url worth getting
  re-crawled (e.g. a decaying page), set autonomous_action=request_recrawl (the
  agent will resubmit the sitemaps and ping the Indexing API). Otherwise none.
- If the data shows nothing actionable, use move_type=no_action honestly.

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
    property_url: str, verbose: bool = True
) -> tuple[str, Optional[dict], list[str]]:
    """Run SENSE -> THINK; return (sense_report, decision_dict, tool_calls)."""
    loop = build_growth_loop()
    runner = InMemoryRunner(agent=loop, app_name=APP)
    session = await runner.session_service.create_session(app_name=APP, user_id=USER)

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
    return sense_report, decision, tool_calls
