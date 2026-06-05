"""MCP server wrapping GA4 (Google Analytics Data API) as agent tools.

Exposes organic-search traffic and top organic landing pages so the SENSE phase
can tie ranking signals to actual sessions/engagement. Thin wrapper over the
vendored ``ga4_report.py``; the GA4 property id defaults to ``ga4_property_id``
in ~/.config/claude-seo/google-api.json.

Run standalone:  python src/seo_agent/mcp_servers/ga4_server.py
"""

from __future__ import annotations

import os
import sys

_GOOGLE_API_DIR = os.path.join(os.path.dirname(__file__), "..", "google_api")
sys.path.insert(0, os.path.abspath(_GOOGLE_API_DIR))

import ga4_report  # noqa: E402  (vendored)
from google_auth import load_config  # noqa: E402  (vendored)
from mcp.server.fastmcp import FastMCP  # noqa: E402

mcp = FastMCP("sivon-ga4")


def _configured_property() -> str:
    # GA4 has exactly one configured property for this workspace. We do NOT let
    # the model pass a property id — that invited hallucinated ids and 403s.
    return load_config().get("ga4_property_id") or ""


@mcp.tool()
def ga4_organic_overview(days: int = 28) -> dict:
    """Organic-search traffic overview from GA4 (sessions, users, engagement).

    Uses the workspace's configured GA4 property. Returns daily organic
    sessions, totals, and top organic landing pages over the last ``days``.
    """
    prop = _configured_property()
    if not prop:
        return {"error": "No GA4 property id configured."}
    return ga4_report.organic_traffic_report(prop, days=days)


@mcp.tool()
def ga4_organic_pages(days: int = 28, limit: int = 25) -> dict:
    """Top organic landing pages by sessions (where organic traffic actually lands).

    Uses the workspace's configured GA4 property. Use this to weight ranking
    opportunities by real business value — a striking-distance query on a page
    that already converts is higher ROI.
    """
    prop = _configured_property()
    if not prop:
        return {"error": "No GA4 property id configured."}
    return ga4_report.top_pages_report(prop, days=days, limit=limit)


if __name__ == "__main__":
    mcp.run()  # stdio transport
