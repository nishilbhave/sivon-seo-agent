"""ADK orchestration agent for the Sivon SEO/GEO growth loop.

Current scope: the SENSE layer. A single LlmAgent (Gemini) wired to three MCP
servers over stdio — Search Console, GA4, and CrUX — exposing the full sensing
toolkit. The THINK → ACT → REPORT phases build on top of this wiring (Days 3-4).
"""

from __future__ import annotations

import sys

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import MCPToolset, StdioConnectionParams
from mcp import StdioServerParameters

from . import config

INSTRUCTION = f"""\
You are the Sivon SEO/GEO growth agent. You SENSE a website's performance \
through Google's own data plane (Search Console, GA4, CrUX) and ground every \
statement in tool output — never invent metrics.

Demo data property: {config.PROPERTY_DATA} (real Search Console history).
Product-narrative property: {config.PROPERTY_PRODUCT}.

Available sensing tools (call them; do not guess):
- list_gsc_properties — verified properties you can access
- gsc_search_analytics — clicks/impressions/CTR/position (with quick_wins)
- gsc_striking_distance — page-2 queries (pos 11-20), one nudge from page 1
- gsc_decay — pages that dropped position week-over-week (traffic at risk)
- gsc_url_inspect — a page's indexation state (published ≠ indexed gaps)
- gsc_list_sitemaps — submitted sitemaps (source of 'published' URLs)
- ga4_organic_overview / ga4_organic_pages — organic sessions & top landing pages
- crux_core_web_vitals — real-user Core Web Vitals (may report no data for \
low-traffic sites; if so, say so plainly rather than guessing)

When asked to SENSE, gather striking-distance, decay, indexation, organic \
traffic, and CWV, then summarize the highest-signal findings as a structured \
report. Weight ranking opportunities by real business value (organic sessions).
"""


def _stdio_toolset(server_path: str) -> MCPToolset:
    """Launch an MCP server over stdio and expose its tools to the agent."""
    return MCPToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(
                command=sys.executable,
                args=[server_path],
            ),
            timeout=60.0,
        ),
    )


def build_sense_toolsets() -> list[MCPToolset]:
    """All SENSE MCP servers: Search Console, GA4, CrUX."""
    servers = [
        config.MCP_SERVERS_DIR / "gsc_server.py",
        config.MCP_SERVERS_DIR / "ga4_server.py",
        config.MCP_SERVERS_DIR / "crux_server.py",
    ]
    return [_stdio_toolset(str(p)) for p in servers]


def build_sense_agent(output_key: str | None = None) -> LlmAgent:
    """The SENSE agent: Gemini + the three MCP sensing servers.

    Pass ``output_key`` to capture its report into session state for a later
    phase (used by the SequentialAgent growth loop).
    """
    return LlmAgent(
        name="sense_agent",
        model=config.MODEL,
        instruction=INSTRUCTION,
        tools=list(build_sense_toolsets()),
        output_key=output_key,
    )


# ADK convention: a module-level `root_agent` is what `adk run`/`adk web` load.
root_agent = build_sense_agent()
