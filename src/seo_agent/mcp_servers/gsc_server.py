"""MCP server wrapping Google Search Console as agent tools.

Exposes Search Console reads (verified properties + Search Analytics) over MCP
stdio so the ADK agent consumes them as tools. Thin wrapper over the vendored
``google_api`` reuse layer (originally the blog-google skill scripts), which
handles OAuth-token auth + refresh against ~/.config/claude-seo/.

Run standalone:  python src/seo_agent/mcp_servers/gsc_server.py
"""

from __future__ import annotations

import os
import sys

# Make the vendored google_api modules importable (they use sibling imports
# like `from google_auth import ...`, so put that dir on the path).
_GOOGLE_API_DIR = os.path.join(os.path.dirname(__file__), "..", "google_api")
sys.path.insert(0, os.path.abspath(_GOOGLE_API_DIR))

import gsc_query  # noqa: E402  (vendored)
import gsc_sense  # noqa: E402  (SENSE-layer analysis)
from mcp.server.fastmcp import FastMCP  # noqa: E402

mcp = FastMCP("sivon-gsc")


@mcp.tool()
def list_gsc_properties() -> dict:
    """List the verified Google Search Console properties the agent can access.

    Returns a dict with ``sites`` (each having ``url`` and ``permission``).
    Use this to discover which property to run the growth loop against.
    """
    return gsc_query.list_sites()


@mcp.tool()
def gsc_search_analytics(
    property_url: str,
    days: int = 28,
    dimensions: str = "query,page",
    row_limit: int = 1000,
) -> dict:
    """Query GSC Search Analytics (clicks, impressions, CTR, position).

    Args:
        property_url: GSC property, e.g. 'https://maketocreate.com/' or
            'sc-domain:sivonhq.com'.
        days: Lookback window ending 3 days ago (GSC data lag).
        dimensions: Comma-separated dimensions (query, page, country, device, date).
        row_limit: Max rows (auto-paginates).

    Returns rows plus ``quick_wins`` (position 4-10 with high impressions —
    striking-distance opportunities for the THINK step).
    """
    from datetime import datetime, timedelta

    end = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
    start = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    dims = [d.strip() for d in dimensions.split(",") if d.strip()]
    return gsc_query.query_search_analytics(
        property_url,
        start_date=start,
        end_date=end,
        dimensions=dims,
        row_limit=row_limit,
    )


@mcp.tool()
def gsc_striking_distance(
    property_url: str,
    days: int = 28,
    min_impressions: int = 10,
) -> dict:
    """Queries on page 2 (positions ~11-20) — one nudge from page 1.

    The highest-ROI ranking opportunities: real impressions, ~no clicks, close
    enough that a refresh can move them to page 1. Use this in THINK.
    """
    return gsc_sense.striking_distance(property_url, days=days, min_impressions=min_impressions)


@mcp.tool()
def gsc_decay(property_url: str, min_drop: float = 5.0) -> dict:
    """Pages whose average position dropped week-over-week (traffic at risk).

    Compares a recent 7-day window to the prior 7-day window and flags pages
    that fell by >= ``min_drop`` positions — refresh candidates.
    """
    return gsc_sense.decay(property_url, min_drop=min_drop)


@mcp.tool()
def gsc_url_inspect(property_url: str, page_url: str) -> dict:
    """Inspect a page's indexation state via the GSC URL Inspection API.

    Returns coverage verdict ('Submitted and indexed' etc.), crawl/indexing
    state, and canonical info. Use to detect indexation gaps (published ≠ indexed).
    """
    return gsc_sense.inspect_url(property_url, page_url)


@mcp.tool()
def gsc_list_sitemaps(property_url: str) -> dict:
    """List submitted sitemaps for a property (source of 'published' URLs).

    NOTE: the per-type 'indexed' count is deprecated by Google (always 0) and is
    stripped here — do NOT treat it as deindexation. Use `gsc_url_inspect` for
    true per-URL index state.
    """
    data = gsc_query.list_sitemaps(property_url)
    for sm in data.get("sitemaps", []):
        for c in sm.get("contents", []):
            c.pop("indexed", None)  # deprecated/misleading
    data["note"] = (
        "Sitemap 'indexed' counts are deprecated by Google (always 0) and have "
        "been removed. A page with impressions/positions in Search Console is "
        "already indexed. Use gsc_url_inspect for authoritative per-URL state."
    )
    return data


if __name__ == "__main__":
    mcp.run()  # stdio transport
