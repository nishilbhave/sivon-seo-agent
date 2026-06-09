"""Sivon HQ — Growth Terminal API (read-only).

A thin FastAPI surface over the *same* ``seo_agent`` package the CLI runs. It
reads the agent's ``data/`` layer (ledger, digests, artifacts) and three
snapshot files (citation-checks, analytics, run-trace) the recorder produces.
No Gemini/Google calls happen on this read path — so the hosted demo needs no
secrets and is deterministic.

    uvicorn api.main:app --reload --port 8000
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

# Wire into the existing package exactly like the CLI does (editable install
# already puts src/ on the path; this makes `uvicorn api.main:app` work from a
# clean checkout too).
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from seo_agent import config, ledger  # noqa: E402

from .serializers import decision_out, dedupe_ledger  # noqa: E402

app = FastAPI(title="Sivon HQ — Growth Terminal API", version="0.1.0")

# Read-only public JSON; the dashboard is the only consumer. Allow any origin so
# the Next.js frontend (any Cloud Run URL / localhost) can read it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


# --- helpers ---------------------------------------------------------------
def _read_json(name: str) -> Any | None:
    path = config.DATA_DIR / name
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return None


def _latest_entry() -> dict[str, Any] | None:
    entries = ledger.load()
    return entries[-1] if entries else None


def _latest_artifact_dir() -> Path | None:
    if not config.ARTIFACTS_DIR.exists():
        return None
    dirs = sorted(
        (p for p in config.ARTIFACTS_DIR.iterdir() if p.is_dir()),
        key=lambda p: p.name,
    )
    return dirs[-1] if dirs else None


# --- endpoints -------------------------------------------------------------
@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "property": config.DEFAULT_PROPERTY, "entries": len(ledger.load())}


@app.get("/api/property")
def property_() -> dict[str, Any]:
    """Brand Blueprint: the property + this cycle's money prompts + sense summary."""
    entry = _latest_entry()
    checks = _read_json("citation-checks.json") or []
    prompts = [c.get("prompt") for c in checks if c.get("prompt")]
    return {
        "property": (entry or {}).get("property") or config.DEFAULT_PROPERTY,
        "money_prompts": prompts,
        "sense_summary": (entry or {}).get("sense_summary", ""),
        "last_run": (entry or {}).get("timestamp", ""),
    }


@app.get("/api/decision/latest")
def decision_latest() -> dict[str, Any]:
    entry = _latest_entry()
    if not entry:
        raise HTTPException(status_code=404, detail="no decisions yet")
    return {
        "timestamp": entry.get("timestamp", ""),
        "decision": decision_out(entry.get("decision")),
    }


@app.get("/api/ledger")
def ledger_(limit: int = 12) -> dict[str, Any]:
    """Deduped, newest-first ledger (collapses same-day duplicate moves)."""
    collapsed = dedupe_ledger(ledger.load())
    return {"entries": collapsed[: max(1, limit)], "total": len(collapsed)}


@app.get("/api/actions/latest")
def actions_latest() -> dict[str, Any]:
    """Autonomous actions executed this cycle + the gated content move (derived
    from ``content_suggestion``, since the gate is ephemeral, not persisted)."""
    entry = _latest_entry()
    if not entry:
        return {"executed": [], "pending_approval": []}
    decision = entry.get("decision", {}) or {}
    pending = []
    if decision.get("content_suggestion"):
        pending.append(
            {"type": "content_publish", "detail": decision["content_suggestion"]}
        )
    return {"executed": entry.get("actions", []), "pending_approval": pending}


@app.get("/api/artifacts/latest")
def artifacts_latest() -> dict[str, Any]:
    """Raw text of the newest cycle's copy-paste artifacts (for Copy buttons)."""
    d = _latest_artifact_dir()
    if not d:
        return {"cycle_id": None, "artifacts": []}

    files = [
        ("faq_schema", "faq-schema.html", "FAQ schema", "html"),
        ("jsonld", "jsonld.html", "Article JSON-LD", "html"),
        ("citation_capsule", "citation-capsule.md", "Citation capsule", "markdown"),
    ]
    artifacts = []
    for key, fname, label, lang in files:
        fp = d / fname
        if fp.exists():
            artifacts.append(
                {"key": key, "label": label, "lang": lang, "content": fp.read_text()}
            )
    return {"cycle_id": d.name, "artifacts": artifacts}


@app.get("/api/citation-checks")
def citation_checks() -> dict[str, Any]:
    """GEO tab: per-prompt brand-cited verdicts. From the recorder snapshot;
    falls back to a single row derived from the latest decision's citation_gap."""
    checks = _read_json("citation-checks.json")
    if checks is None:
        entry = _latest_entry() or {}
        gap = (entry.get("decision", {}) or {}).get("citation_gap")
        checks = []
        if gap:
            checks = [
                {
                    "prompt": gap.get("prompt", ""),
                    "brand_cited": False,
                    "brand_url": None,
                    "competitors_cited": [
                        c for c in [gap.get("winning_competitor")] if c
                    ],
                    "cited_sources": [
                        c for c in [gap.get("winning_competitor")] if c
                    ],
                }
            ]
    cited = sum(1 for c in checks if c.get("brand_cited"))
    return {
        "checks": checks,
        "total": len(checks),
        "brand_cited": cited,
        "gaps": len(checks) - cited,
        "brand_cited_rate": (cited / len(checks)) if checks else 0,
    }


@app.get("/api/analytics")
def analytics() -> dict[str, Any]:
    """Traffic/SEO panel data from the recorder snapshot (GA4/GSC aggregates)."""
    data = _read_json("analytics.json")
    if data is None:
        raise HTTPException(status_code=404, detail="no analytics snapshot")
    return data


@app.get("/api/run-trace")
def run_trace() -> dict[str, Any]:
    """Console lines for the typewriter replay. Recorder snapshot, or a sensible
    default so the panel always renders."""
    data = _read_json("run-trace.json")
    if data is None:
        data = {
            "lines": [
                {"text": "Sivon Growth Terminal — weekly cycle", "kind": "muted"},
                {"text": "> SENSE  · GSC / GA4 / CrUX / GEO …", "kind": "step"},
                {"text": "✓ sensed", "kind": "ok"},
                {"text": "> THINK  · choosing highest-ROI move …", "kind": "step"},
                {"text": "✓ decided", "kind": "ok"},
                {"text": "> ACT    · tiered autonomy …", "kind": "step"},
                {"text": "✓ artifacts written", "kind": "ok"},
                {"text": "> REPORT · digest rendered", "kind": "step"},
                {"text": "✓ done", "kind": "ok"},
            ]
        }
    return data
