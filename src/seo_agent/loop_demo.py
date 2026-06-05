"""End-to-end SENSE -> THINK -> REPORT cycle (no ACT yet).

Runs the growth loop on the demo property, logs the decision to the JSON
ledger (with dedupe), renders the weekly digest, and saves it.

    python -m seo_agent.loop_demo
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone

from . import config, ledger, report
from .think import run_loop


async def main() -> int:
    prop = config.PROPERTY_DATA
    print(f"=== GROWTH CYCLE — {prop} ===\n")

    sense_report, decision, tool_calls = await run_loop(prop)

    print("\n=== DECISION (structured) ===")
    print(json.dumps(decision, indent=2) if decision else "(none)")

    # Ledger with dedupe.
    dup = ledger.recently_decided(prop, decision) if decision else None
    if dup:
        print(f"\n⚠️  Same move decided on {dup['timestamp'][:10]} — logging anyway, flagged duplicate.")
    entry = ledger.append(prop, decision or {}, sense_summary=sense_report) if decision else None

    digest = report.render_digest(prop, decision, entry, sense_report)

    # Save digest artifact.
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    out = config.DATA_DIR / f"digest-{datetime.now(timezone.utc):%Y%m%d-%H%M}.md"
    out.write_text(digest)

    print("\n" + "=" * 60)
    print(digest)
    print("=" * 60)
    print(f"\nSaved digest → {out}")

    ok = bool(decision) and bool(tool_calls)
    print(f"\nSENSE→THINK→REPORT: {'🟢 GREEN' if ok else '🔴 RED'}  (tools: {tool_calls})")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
