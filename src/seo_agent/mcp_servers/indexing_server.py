"""MCP server wrapping the Google Indexing API v3 as agent tools.

Completes the MCP tool layer ("MCP: Indexing API" in the architecture). The
growth loop executes indexing through the *code-gated* ACT executor (act.py),
not by letting the model call this freely — but the server exists as a clean,
reusable tool surface (a keeper part for the Sivon HQ port). Thin wrapper over
the vendored ``indexing_notify.py``.

Run standalone:  python src/seo_agent/mcp_servers/indexing_server.py
"""

from __future__ import annotations

import os
import sys

_GOOGLE_API_DIR = os.path.join(os.path.dirname(__file__), "..", "google_api")
sys.path.insert(0, os.path.abspath(_GOOGLE_API_DIR))

import indexing_notify  # noqa: E402  (vendored)
from mcp.server.fastmcp import FastMCP  # noqa: E402

mcp = FastMCP("sivon-indexing")


@mcp.tool()
def submit_url_to_indexing(url: str, action: str = "URL_UPDATED") -> dict:
    """Notify Google's Indexing API to (re)crawl a URL (URL_UPDATED or URL_DELETED).

    Requires the property to be owned in Search Console. Daily quota ~200.
    Returns the notify time on success.
    """
    return indexing_notify.notify_url(url, action)


@mcp.tool()
def indexing_status(url: str) -> dict:
    """Latest Indexing API notification metadata recorded for a URL."""
    return indexing_notify.get_notification_metadata(url)


if __name__ == "__main__":
    mcp.run()  # stdio transport
