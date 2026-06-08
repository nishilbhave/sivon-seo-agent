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

    # Small GEO subset keeps the smoke test fast; cycle.py uses the full config.
    sense_report, decision, tool_calls, citation_checks = await run_loop(
        prop, geo_prompts_limit=3, geo_samples=2
    )

    print("\n=== GEO CITATION CHECKS (THINK input) ===")
    if citation_checks:
        for c in citation_checks:
            cited = "✅ cited" if c.get("brand_cited") else "❌ not cited"
            comp = ", ".join(c.get("competitors_cited", [])[:4]) or "—"
            print(f"  • {c.get('prompt')!r}: {cited}  | competitors: {comp}")
    else:
        print("  (no citation checks this run)")

    print("\n=== DECISION (structured) ===")
    print(json.dumps(decision, indent=2) if decision else "(none)")

    gap = (decision or {}).get("citation_gap")
    print("\n=== CITATION GAP (the diagnosis) ===")
    if gap:
        print(json.dumps(gap, indent=2))
    else:
        print("  (THINK did not diagnose a GEO citation gap this run)")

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

    # GREEN = the full loop ran (decision + real tool calls) AND THINK diagnosed
    # a real GEO citation gap — the point of Phase 2. A flaky/empty grounding run
    # reads as RED honestly rather than being masked.
    found_gap = any(not c.get("brand_cited") for c in citation_checks)
    diagnosed = bool(gap)
    ok = bool(decision) and bool(tool_calls) and diagnosed
    print("\n=== VERDICT ===")
    print(f"  decision produced:     {'OK' if decision else 'FAIL'}")
    print(f"  tools called:          {'OK' if tool_calls else 'FAIL'} ({tool_calls})")
    print(f"  citation gap in data:  {'yes' if found_gap else 'none'} "
          f"({sum(1 for c in citation_checks if not c.get('brand_cited'))}/{len(citation_checks)} uncited)")
    print(f"  THINK diagnosed gap:   {'OK' if diagnosed else 'FAIL'}")
    print(f"\nSENSE→THINK→REPORT (GEO diagnosis): {'🟢 GREEN' if ok else '🔴 RED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
