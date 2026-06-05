"""JSON state ledger — the agent's memory across weekly cycles.

Records every decision and the actions taken, with dedupe so the loop doesn't
keep re-deciding the same move on the same URL. For the hackathon this is a flat
JSON file; in Sivon HQ it ports to Firestore (one collection per workspace).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from . import config


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load() -> list[dict[str, Any]]:
    if not config.LEDGER_PATH.exists():
        return []
    try:
        return json.loads(config.LEDGER_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return []


def _save(entries: list[dict[str, Any]]) -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.LEDGER_PATH.write_text(json.dumps(entries, indent=2, default=str))


def dedupe_key(property_url: str, decision: dict[str, Any]) -> str:
    return f"{property_url}|{decision.get('move_type')}|{decision.get('target_url', '')}"


def recently_decided(
    property_url: str, decision: dict[str, Any], within_days: int = 14
) -> Optional[dict[str, Any]]:
    """Return a matching recent entry if the same move was decided lately."""
    key = dedupe_key(property_url, decision)
    cutoff = datetime.now(timezone.utc) - timedelta(days=within_days)
    for entry in reversed(load()):
        if entry.get("dedupe_key") != key:
            continue
        try:
            ts = datetime.fromisoformat(entry["timestamp"])
        except (KeyError, ValueError):
            continue
        if ts >= cutoff:
            return entry
    return None


def append(
    property_url: str,
    decision: dict[str, Any],
    sense_summary: str = "",
    actions: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """Append a cycle entry and return it."""
    entries = load()
    entry = {
        "timestamp": _now(),
        "property": property_url,
        "dedupe_key": dedupe_key(property_url, decision),
        "decision": decision,
        "sense_summary": sense_summary[:2000],
        "actions": actions or [],
    }
    entries.append(entry)
    _save(entries)
    return entry


def record_action(entry: dict[str, Any], action: dict[str, Any]) -> None:
    """Attach an executed action to an existing entry and persist."""
    action.setdefault("timestamp", _now())
    entries = load()
    for e in entries:
        if e.get("timestamp") == entry.get("timestamp"):
            e.setdefault("actions", []).append(action)
            break
    _save(entries)
    entry.setdefault("actions", []).append(action)


def tail(n: int = 5) -> list[dict[str, Any]]:
    return load()[-n:]
