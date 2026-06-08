"""MCP server exposing the GEO citation signal as agent tools.

Wraps ``geo_sense`` over MCP stdio so the SENSE ``LlmAgent`` can ask, alongside
the GSC/GA4/CrUX tools, whether the brand is cited when Google's AI answers its
money prompts — and who the cited competitors are.

The engine is **Gemini + Google Search grounding**, an honest proxy for Google's
AI answer surface (NOT literal AI-Overviews scraping). Following the GA4 pattern,
the property/limit/samples/model are read from config — the model never chooses
them (model-chosen ids/params invited hallucinated values).

Run standalone:  python src/seo_agent/mcp_servers/geo_server.py
"""

from __future__ import annotations

import os
import sys

# Vendored google_api modules use sibling imports (e.g. `import gsc_query`).
_GOOGLE_API_DIR = os.path.join(os.path.dirname(__file__), "..", "google_api")
sys.path.insert(0, os.path.abspath(_GOOGLE_API_DIR))

# Put src/ on the path so we can read app config (mcp_servers -> seo_agent -> src).
_SRC_DIR = os.path.join(os.path.dirname(__file__), "..", "..")
sys.path.insert(0, os.path.abspath(_SRC_DIR))

import geo_sense  # noqa: E402  (GEO-SENSE library)
from mcp.server.fastmcp import FastMCP  # noqa: E402
from seo_agent import config  # noqa: E402

mcp = FastMCP("sivon-geo")


def _configured_property() -> str:
    # One configured property per run (the demo data property). We do NOT let the
    # model pass it — mirrors ga4_server, which hit hallucinated ids/403s otherwise.
    return config.DEFAULT_PROPERTY


@mcp.tool()
def geo_money_prompts() -> dict:
    """The property's money prompts: its top GSC queries by impressions.

    These are the real-demand queries to test on the AI answer surface. Property
    and count come from config (not the model). Returns ``prompts`` (a list of
    query strings) plus ``count`` and ``property``. Feed ``prompts`` into
    ``geo_check_citations``.
    """
    prop = _configured_property()
    prompts = geo_sense.money_prompts(prop, limit=config.GEO_PROMPT_LIMIT)
    return {"property": prop, "count": len(prompts), "prompts": prompts}


@mcp.tool()
def geo_check_citations(prompts: list[str]) -> dict:
    """For each money prompt, is the brand cited in Google's AI answer surface?

    Engine: Gemini + Google Search grounding (an honest proxy for AI Overviews,
    not literal scraping). For each prompt, runs a sampled grounded query and does
    a FREE domain match of the property host against the cited sources — recording
    ``brand_cited``, our cited URL (if any), and the competitors cited instead.

    Args:
        prompts: Money queries to check (typically from ``geo_money_prompts``).

    The property/samples/model are read from config, never the model.
    """
    prop = _configured_property()
    brand_domain = geo_sense._property_host(prop)
    if not prompts:
        return {"property": prop, "engine": "gemini_grounding", "checks": [],
                "note": "No prompts supplied. Call geo_money_prompts first."}

    # Bound one synchronous call: each prompt is GEO_SAMPLES grounded queries, so
    # processing the whole list would exceed the MCP timeout. Check the top set;
    # the agent can call again for more.
    requested = len(prompts)
    to_check = prompts[: config.GEO_CHECK_MAX]

    checks = []
    errors = []
    for prompt in to_check:
        try:
            cc = geo_sense.check_citation(
                prompt,
                brand_domain=brand_domain,
                samples=config.GEO_SAMPLES,
                model=config.GEO_MODEL,
            )
            checks.append(cc.model_dump())
        except Exception as e:  # e.g. missing/blocked Gemini key
            errors.append(f"{prompt}: {e}")

    result = {
        "property": prop,
        "engine": "gemini_grounding",
        "engine_note": (
            "Gemini + Google Search grounding — honest proxy for Google's AI "
            "answer surface, not literal AI-Overviews data."
        ),
        "brand_domain": brand_domain,
        "requested": requested,
        "checked": len(checks),
        "checks": checks,
    }
    if requested > len(to_check):
        result["truncated"] = (
            f"Checked the top {len(to_check)} of {requested} prompts "
            f"(GEO_CHECK_MAX={config.GEO_CHECK_MAX}). Call again with the rest if needed."
        )
    if errors:
        result["errors"] = errors
    if not checks and errors:
        result["error"] = errors[0]
    return result


if __name__ == "__main__":
    mcp.run()  # stdio transport
