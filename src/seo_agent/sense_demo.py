"""SENSE-phase demo: drive the agent through a full sensing pass on the demo
property, exercising the GSC, GA4, and CrUX MCP servers end-to-end.

    python -m seo_agent.sense_demo
"""

from __future__ import annotations

import asyncio

from . import config
from ._run import run
from .agent import root_agent

PROMPT = (
    f"Run a SENSE pass on the demo data property {config.PROPERTY_DATA}. "
    "Use a 90-day window. Pull striking-distance queries, decaying pages, and "
    "top organic landing pages. Inspect the indexation state of the most-decayed "
    "page. Check Core Web Vitals for the homepage. Then give me a short, "
    "numbers-grounded summary of the single highest-ROI growth opportunity."
)


async def main() -> int:
    print("=== SENSE DEMO ===\n")
    tool_calls, final = await run(root_agent, PROMPT)
    print("\n=== SENSE SUMMARY ===")
    print(final.strip())

    servers_hit = {
        "GSC": any(t.startswith("gsc_") or t == "list_gsc_properties" for t in tool_calls),
        "GA4": any(t.startswith("ga4_") for t in tool_calls),
        "CrUX": any(t.startswith("crux_") for t in tool_calls),
    }
    print("\n=== VERDICT ===")
    print(f"  tool calls: {tool_calls}")
    for k, v in servers_hit.items():
        print(f"  {k} server reached: {'OK' if v else 'no'}")
    ok = bool(final.strip()) and sum(servers_hit.values()) >= 2
    print(f"  SENSE end-to-end: {'🟢 GREEN' if ok else '🔴 RED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
