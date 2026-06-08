"""ACT phase — tiered autonomy, enforced in code (not by the LLM).

Safe actions (submit a URL to the Indexing API on our own property) execute
autonomously with no human gate. Content changes are *always* routed to the
human-approval gate — they are never auto-published. The gate is a code-level
guarantee, so the model cannot publish content even if it 'decides' to.

An action registry models the publisher extension seam (mirrors the Sivon HQ
``publishers/registry.py`` pattern): ``submit_to_indexing_api`` is live;
``publish_content`` is registered but stubbed/gated for v1.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional

from . import ledger
from .actions import ActionContext, capsule, schema

# Reuse the vendored Indexing API client + the sitemap-resubmit lever.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "google_api"))
import indexing_notify  # noqa: E402  (vendored)
import gsc_sense  # noqa: E402


# --- Action handlers (every handler takes one ActionContext) ---------------
def _handle_recrawl(ctx: ActionContext) -> dict[str, Any]:
    """Safe autonomous action: request a recrawl of ``ctx.url``.

    Primary, verifiable lever = resubmit the property's sitemaps (advances
    ``last_submitted``). Also pings the Indexing API and reports its literal
    result honestly — Google officially honors that endpoint for job/video
    pages only, so for content pages it's best-effort, not guaranteed.
    """
    url, property_url = ctx.url, ctx.property_url
    sm = gsc_sense.resubmit_sitemaps(property_url)
    idx = indexing_notify.notify_url(url, "URL_UPDATED")

    sitemap_ok = sm.get("verifiable_change") and not sm.get("error")
    detail_parts = []
    if sitemap_ok:
        detail_parts.append(f"Sitemaps resubmitted ({len(sm.get('resubmitted', []))}); last_submitted advanced")
    elif sm.get("error"):
        detail_parts.append(f"Sitemap resubmit failed: {sm['error']}")
    # Indexing API: report honestly.
    if idx.get("error"):
        detail_parts.append(f"Indexing API: {idx['error']}")
    else:
        detail_parts.append("Indexing API pinged (200; honored for job/video pages only — best-effort for content)")

    return {
        "status": "success" if sitemap_ok else "error",
        "detail": "; ".join(detail_parts),
        "sitemap": {k: sm.get(k) for k in ("resubmitted", "last_submitted_before", "last_submitted_after", "verifiable_change", "error")},
        "indexing_api": {"pinged": not bool(idx.get("error")), "note": idx.get("error") or "accepted (best-effort for content pages)"},
    }


def _handle_content_publish(ctx: ActionContext) -> dict[str, Any]:
    """Extension seam — NOT enabled in v1. Content always goes to the human gate."""
    return {
        "status": "gated",
        "detail": "content-publish leg is a designed extension seam; routed to "
        "human approval, never auto-executed in v1.",
    }


def _handle_gated_prose(ctx: ActionContext) -> dict[str, Any]:
    """The GATED prose actions (refresh body copy / draft net-new).

    Registered is_autonomous=False, so ``execute_decision`` routes them to
    pending_approval BEFORE any handler runs — this never auto-executes. Net-new
    prose stays behind the human gate by design (the slop firewall). The real
    one-click approval-execution path lands in Phase 6 (``approve_and_execute``).
    """
    return {
        "status": "gated",
        "detail": "prose action — always routed to human approval, never "
        "auto-executed.",
    }


# action name -> (handler, is_autonomous)
# Autonomous (True) handlers emit markup/metadata/extraction only — never visible
# prose — so they clear the slop firewall. Prose actions are registered False and
# always routed to the human gate. The generate_* handlers write copy-paste-ready
# artifacts under data/artifacts/<cycle>/ (Phase 3).
ACTION_REGISTRY: dict[str, tuple[Callable[..., dict], bool]] = {
    "request_recrawl": (_handle_recrawl, True),  # existing, verifiable
    "generate_jsonld": (schema.generate_jsonld, True),  # markup → autonomous
    "generate_faq_schema": (schema.generate_faq_schema, True),  # schema → autonomous
    "generate_citation_capsule": (capsule.generate_citation_capsule, True),  # extraction → autonomous
    "refresh_body_copy": (_handle_gated_prose, False),  # prose → GATED
    "draft_new_content": (_handle_gated_prose, False),  # prose → GATED
    "publish_content": (_handle_content_publish, False),  # existing, GATED
}


def _recently_submitted(url: str, within_hours: int = 24) -> Optional[dict]:
    """Quota/politeness dedupe: was this URL's recrawl requested recently?"""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=within_hours)
    for entry in reversed(ledger.load()):
        for a in entry.get("actions", []):
            if (
                a.get("type") == "request_recrawl"
                and a.get("url") == url
                and a.get("status") == "success"
            ):
                try:
                    ts = datetime.fromisoformat(a["timestamp"])
                except (KeyError, ValueError):
                    continue
                if ts >= cutoff:
                    return a
    return None


def _cycle_id() -> str:
    """A filesystem-safe id for this run's artifact dir (data/artifacts/<id>/)."""
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def execute_decision(
    decision: dict[str, Any],
    entry: Optional[dict[str, Any]] = None,
    property_url: str = "",
    dry_run: bool = False,
    page_text: Optional[str] = None,
) -> dict[str, Any]:
    """Apply tiered autonomy to a THINK decision.

    Returns ``{executed, pending_approval, skipped}``. Safe (autonomous) actions
    run — structural generators write a copy-paste-ready artifact under
    ``data/artifacts/<cycle>/`` — and are logged to ``entry``; content suggestions
    and gated actions are routed to the human gate. ``page_text`` (optional) is
    handed to structural handlers so tests/the demo can supply page substance
    deterministically; in a real cycle it is ``None`` and the handler fetches the
    live page itself.
    """
    out: dict[str, list] = {"executed": [], "pending_approval": [], "skipped": []}

    # 1) Content is ALWAYS gated — surfaced for approval, never auto-run.
    if decision.get("content_suggestion"):
        out["pending_approval"].append(
            {"type": "content_publish", "detail": decision["content_suggestion"]}
        )

    # 2) Safe autonomous action (code-gated).
    action_name = decision.get("autonomous_action", "none")
    url = decision.get("target_url", "")

    if not action_name or action_name == "none":
        return out

    reg = ACTION_REGISTRY.get(action_name)
    if not reg:
        out["skipped"].append({"type": action_name, "reason": "unregistered action"})
        return out
    handler, is_autonomous = reg
    if not is_autonomous:
        out["pending_approval"].append({"type": action_name, "reason": "requires human approval"})
        return out
    if not url:
        out["skipped"].append({"type": action_name, "reason": "no target_url"})
        return out

    dup = _recently_submitted(url) if action_name == "request_recrawl" else None
    if dup:
        out["skipped"].append(
            {"type": action_name, "url": url, "reason": f"recrawl already requested {dup['timestamp'][:16]} (24h dedupe)"}
        )
        return out

    if dry_run:
        action = {"type": action_name, "url": url, "status": "dry_run", "detail": "dry-run; not submitted"}
    else:
        cycle_id = _cycle_id()
        ctx = ActionContext(
            url=url,
            property_url=property_url,
            decision=decision,
            cycle_id=cycle_id,
            page_text=page_text,
        )
        result = handler(ctx)
        action = {"type": action_name, "url": url, "cycle_id": cycle_id, **result}

    if entry is not None:
        ledger.record_action(entry, action)
    (out["executed"] if action["status"] in ("success", "dry_run") else out["skipped"]).append(action)
    return out
