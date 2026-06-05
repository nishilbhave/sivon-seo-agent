"""MCP server wrapping the Chrome UX Report (CrUX) API as agent tools.

Exposes real-user Core Web Vitals (LCP / INP / CLS) so the SENSE phase can flag
pages with failing field data. Thin wrapper over the vendored ``crux_history.py``
(uses the PageSpeed/CrUX-scoped API key from config).

Run standalone:  python src/seo_agent/mcp_servers/crux_server.py
"""

from __future__ import annotations

import os
import sys

_GOOGLE_API_DIR = os.path.join(os.path.dirname(__file__), "..", "google_api")
sys.path.insert(0, os.path.abspath(_GOOGLE_API_DIR))

import crux_history  # noqa: E402  (vendored)
from google_auth import get_api_key  # noqa: E402  (vendored)
from mcp.server.fastmcp import FastMCP  # noqa: E402

mcp = FastMCP("sivon-crux")


def _verdict(latest, good, poor):
    if latest is None:
        return "no_data"
    if latest <= good:
        return "good"
    if latest <= poor:
        return "needs_improvement"
    return "poor"


@mcp.tool()
def crux_core_web_vitals(url: str, form_factor: str = "PHONE") -> dict:
    """Real-user Core Web Vitals for a URL (or origin) from the CrUX field data.

    Args:
        url: Full page URL, or an origin like 'https://maketocreate.com/'.
        form_factor: PHONE, DESKTOP, or TABLET.

    Returns each metric's latest p75, a good/needs_improvement/poor verdict, and
    the week-over-week trend direction. Pages with 'poor' LCP/INP/CLS are CWV
    failures worth flagging in SENSE.
    """
    api_key = get_api_key()
    if not api_key:
        return {"error": "No API key for CrUX (set api_key in config / GOOGLE_API_KEY)."}

    data = crux_history.query_history(url, api_key, form_factor=form_factor)
    if data.get("error"):
        return {"url": url, "form_factor": form_factor, "error": data["error"]}

    summary = {}
    failing = []
    for name, m in data.get("metrics", {}).items():
        v = _verdict(m.get("latest_p75"), m.get("good_threshold"), m.get("poor_threshold"))
        label = m.get("label", name)
        summary[label] = {
            "latest_p75": m.get("latest_p75"),
            "unit": m.get("unit"),
            "verdict": v,
            "trend": data.get("trends", {}).get(name, {}).get("direction"),
        }
        if v == "poor":
            failing.append(label)

    return {
        "url": url,
        "form_factor": form_factor,
        "weeks": len(data.get("collection_periods", [])),
        "metrics": summary,
        "failing_metrics": failing,
        "cwv_pass": not failing,
    }


if __name__ == "__main__":
    mcp.run()  # stdio transport
