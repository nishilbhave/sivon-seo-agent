"""REPORT phase — render the weekly digest from a cycle's decision + ledger.

Deterministic markdown (not LLM-generated) so the digest is reliable and cheap:
what the data showed, the single move chosen, what the agent did autonomously,
and what's pending human approval.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from . import ledger

_MOVE_LABELS = {
    "refresh_decaying": "Refresh a decaying page",
    "nudge_striking_distance": "Nudge a page-2 query to page 1",
    "fill_gap": "Create a net-new page for an unserved query",
    "resolve_cannibalization": "Resolve a cannibalization cluster",
    "fix_indexation": "Fix an indexation gap",
    "no_action": "No action this cycle",
}


def move_label(move_type: Optional[str], target_url: str = "") -> str:
    """Human label for a move. ``fill_gap`` splits on whether we already own a
    page: with a ``target_url`` it's optimizing an existing page (not net-new)."""
    if move_type == "fill_gap" and target_url:
        return "Optimize an existing page to win a query"
    return _MOVE_LABELS.get(move_type, move_type or "")


def render_digest(
    property_url: str,
    decision: Optional[dict[str, Any]],
    entry: Optional[dict[str, Any]] = None,
    sense_report: str = "",
) -> str:
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines: list[str] = []
    lines.append(f"# Weekly SEO/GEO Growth Digest — {date}")
    lines.append(f"**Property:** `{property_url}`")
    lines.append("")

    if not decision:
        lines.append("> THINK produced no structured decision this cycle.")
        return "\n".join(lines)

    move = decision.get("move_type", "no_action")
    lines.append("## 🎯 This week's highest-ROI move")
    lines.append(f"**{move_label(move, decision.get('target_url', ''))}**")
    if decision.get("target_url"):
        lines.append(f"- **Target:** `{decision['target_url']}`")
    if decision.get("target_query"):
        lines.append(f"- **Query/topic:** {decision['target_query']}")
    lines.append(f"- **Confidence:** {decision.get('confidence', 0):.0%}")
    lines.append("")
    lines.append(f"**Why:** {decision.get('rationale', '').strip()}")
    if decision.get("evidence"):
        lines.append("")
        lines.append("**Evidence (from live data):**")
        for ev in decision["evidence"]:
            lines.append(f"- {ev}")
    if decision.get("expected_impact"):
        lines.append("")
        lines.append(f"**Expected impact:** {decision['expected_impact'].strip()}")
    lines.append("")

    # What the agent did autonomously (filled by ACT; planned otherwise)
    lines.append("## 🤖 Autonomous actions")
    actions = (entry or {}).get("actions", [])
    if actions:
        for a in actions:
            status = a.get("status", "?")
            mark = "✅" if status == "success" else ("❌" if status == "error" else "•")
            detail = a.get("detail", "")
            lines.append(f"- {mark} **{a.get('type')}** → `{a.get('url', '')}` ({status}) {detail}")
    elif decision.get("autonomous_action") and decision["autonomous_action"] != "none":
        lines.append(f"- ⏳ Planned: **{decision['autonomous_action']}** on `{decision.get('target_url', '')}`")
    else:
        lines.append("- None this cycle.")
    lines.append("")

    # Pending human approval (the gated content leg — extension seam)
    lines.append("## 🙋 Pending your approval")
    if decision.get("content_suggestion"):
        lines.append(f"- **Content move (draft behind gate):** {decision['content_suggestion'].strip()}")
    else:
        lines.append("- Nothing pending.")
    lines.append("")

    # Ledger history — the compounding story
    hist = ledger.tail(6)
    if hist:
        lines.append("## 📒 Recent ledger")
        for e in reversed(hist):
            ts = e.get("timestamp", "")[:10]
            d = e.get("decision", {})
            acted = len(e.get("actions", []))
            lines.append(
                f"- `{ts}` — {move_label(d.get('move_type'), d.get('target_url', ''))}"
                f" on `{d.get('target_url', '') or '—'}` ({acted} action(s))"
            )
        lines.append("")

    return "\n".join(lines)
