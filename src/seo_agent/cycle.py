"""Full weekly growth cycle: SENSE -> THINK -> ACT -> REPORT.

    python -m seo_agent.cycle              # real run (autonomous Indexing submit)
    python -m seo_agent.cycle --dry-run    # decide + report, do not submit

This is the artifact the agent runs on a schedule. SENSE+THINK are ADK/Gemini;
ACT applies tiered autonomy in code; REPORT renders a deterministic digest.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime, timezone

from . import act, config, ledger, report
from .think import run_loop


async def run_cycle(property_url: str, dry_run: bool = False) -> int:
    print(f"=== GROWTH CYCLE — {property_url}{' (dry-run)' if dry_run else ''} ===\n")

    # SENSE -> THINK (GEO pre-pass seeds citation_checks for THINK)
    sense_report, decision, tool_calls, citation_checks = await run_loop(property_url)
    print(f"\n=== GEO citation checks: {len(citation_checks)} "
          f"({sum(1 for c in citation_checks if not c.get('brand_cited'))} gap(s)) ===")
    print("\n=== DECISION ===")
    print(json.dumps(decision, indent=2) if decision else "(none)")
    if not decision:
        print("\n🔴 No decision produced.")
        return 1

    # Ledger (dedupe-aware) then ACT
    dup = ledger.recently_decided(property_url, decision)
    if dup:
        print(f"\n⚠️  Same move decided {dup['timestamp'][:10]} (flagged duplicate).")
    entry = ledger.append(property_url, decision, sense_summary=sense_report)

    print("\n=== ACT (tiered autonomy) ===")
    act_result = act.execute_decision(decision, entry, property_url=property_url, dry_run=dry_run)
    for a in act_result["executed"]:
        print(f"  ✅ executed: {a['type']} → {a['url']} [{a['status']}] {a.get('detail','')}")
    for p in act_result["pending_approval"]:
        print(f"  🙋 gated:    {p['type']} (human approval required)")
    for s in act_result["skipped"]:
        print(f"  ⏭️  skipped:  {s.get('type')} — {s.get('reason','')}")

    # REPORT
    digest = report.render_digest(property_url, decision, entry, sense_report)
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    out = config.DATA_DIR / f"digest-{datetime.now(timezone.utc):%Y%m%d-%H%M}.md"
    out.write_text(digest)
    print("\n" + "=" * 60 + "\n" + digest + "\n" + "=" * 60)
    print(f"\nSaved digest → {out}")

    acted = bool(act_result["executed"]) or bool(act_result["skipped"])
    ok = bool(decision) and bool(tool_calls) and acted
    print(f"\nSENSE→THINK→ACT→REPORT: {'🟢 GREEN' if ok else '🔴 RED'}")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Run the SEO/GEO growth cycle.")
    ap.add_argument("--property", default=config.PROPERTY_DATA, help="GSC property URL")
    ap.add_argument("--dry-run", action="store_true", help="Decide + report without submitting")
    args = ap.parse_args()
    return asyncio.run(run_cycle(args.property, dry_run=args.dry_run))


if __name__ == "__main__":
    raise SystemExit(main())
