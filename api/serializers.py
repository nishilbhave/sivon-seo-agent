"""Shaping the seo_agent ledger/decision data for the dashboard API.

Read-only. Reuses ``seo_agent.report.move_label`` (the corrected fill_gap label)
and ``seo_agent.ledger`` so the API never reimplements agent logic. The one
thing it adds is the same-day dedupe collapse — the ledger appends a row every
run even when the move is a flagged duplicate, which would otherwise show as
repeated identical entries in a read-only timeline.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Any

from seo_agent.report import move_label


def decision_out(decision: dict[str, Any] | None) -> dict[str, Any] | None:
    """A Decision dict + the human display label (the corrected fill_gap split)."""
    if not decision:
        return None
    return {
        **decision,
        "display_label": move_label(
            decision.get("move_type"), decision.get("target_url", "")
        ),
    }


def _entry_out(entry: dict[str, Any], decided_count: int = 1) -> dict[str, Any]:
    d = entry.get("decision", {}) or {}
    return {
        "timestamp": entry.get("timestamp", ""),
        "date": entry.get("timestamp", "")[:10],
        "property": entry.get("property", ""),
        "display_label": move_label(d.get("move_type"), d.get("target_url", "")),
        "move_type": d.get("move_type"),
        "target_url": d.get("target_url", ""),
        "target_query": d.get("target_query", ""),
        "confidence": d.get("confidence", 0),
        "actions": entry.get("actions", []),
        "action_count": len(entry.get("actions", [])),
        "decided_count": decided_count,
    }


def dedupe_ledger(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collapse rows that share (date, dedupe_key) into one — the latest of the
    group — carrying ``decided_count`` so the UI can show a "decided N×" badge.

    Returns newest-first.
    """
    groups: "OrderedDict[tuple[str, str], list[dict[str, Any]]]" = OrderedDict()
    for e in entries:
        key = (e.get("timestamp", "")[:10], e.get("dedupe_key", ""))
        groups.setdefault(key, []).append(e)

    collapsed: list[dict[str, Any]] = []
    for group in groups.values():
        latest = max(group, key=lambda e: e.get("timestamp", ""))
        collapsed.append(_entry_out(latest, decided_count=len(group)))

    collapsed.sort(key=lambda e: e["timestamp"], reverse=True)
    return collapsed
