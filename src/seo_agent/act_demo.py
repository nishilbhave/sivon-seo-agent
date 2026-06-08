"""ACT smoke test — autonomous citability artifacts, prose stays gated.

Runs THINK-shaped decisions through ``act.execute_decision`` with a deterministic
page-text sample (no network), proving Phase 3 end-to-end:

  • generate_faq_schema → a valid FAQPage artifact, answers EXTRACTED from the page
  • generate_jsonld     → a valid Article JSON-LD artifact (metadata only)
  • generate_citation_capsule → a verbatim extracted capsule
  • content_suggestion  → routed to the human-approval gate
  • a gated prose action → routed to the gate, NEVER auto-executed (slop firewall)

    python -m seo_agent.act_demo
"""

from __future__ import annotations

import json
import re

from . import act, config

TARGET_URL = "https://maketocreate.com/database-caching"

# A deterministic slice of real-shaped page content so the demo needs no network.
# Note: every FAQ answer / capsule the demo emits is EXTRACTED from this text.
SAMPLE_PAGE_TEXT = (
    "Database caching stores the results of frequent queries in a fast in-memory "
    "layer so your application can serve them without hitting the database every "
    "time. A good database caching strategy reduces both latency and database load "
    "dramatically. Common patterns include cache-aside, read-through, "
    "write-through, and write-behind. Redis and Memcached are the two most widely "
    "used caching stores. Choosing the right eviction policy — LRU, LFU, or "
    "TTL-based — depends on your access patterns."
)

_SCRIPT_RE = re.compile(r"<script[^>]*>(.*?)</script>", re.IGNORECASE | re.DOTALL)


def _json_from_artifact(rel_path: str) -> dict:
    """Read an on-disk artifact and parse the JSON-LD inside its <script> block."""
    text = (config.REPO_ROOT / rel_path).read_text()
    m = _SCRIPT_RE.search(text)
    return json.loads(m.group(1) if m else text)


def _faq_decision() -> dict:
    return {
        "move_type": "fill_gap",
        "target_url": TARGET_URL,
        "target_query": "database caching",
        "rationale": "Money prompt 'database caching' is answered by amazon.com; we are not cited.",
        "evidence": ["brand cited 0/2 for 'database caching'"],
        "expected_impact": "Become citable for the money prompt's AI answer.",
        "content_suggestion": "Add a comparison section: Redis vs Memcached for caching strategy.",
        "autonomous_action": "generate_faq_schema",
        "citation_gap": {
            "prompt": "database caching",
            "our_url": TARGET_URL,
            "winning_competitor": "amazon.com",
            "missing_elements": ["faq_schema", "answer_first_passage"],
            "recommended_action": "generate_faq_schema",
            "rationale": "The winning page has FAQ schema + an answer-first lead; ours lacks both.",
        },
        "confidence": 0.2,
    }


def _structural_decision(action: str) -> dict:
    d = _faq_decision()
    d["autonomous_action"] = action
    d["citation_gap"]["recommended_action"] = action
    d.pop("content_suggestion", None)
    return d


def _gated_prose_decision() -> dict:
    # A raw decision naming a GATED registry key as the autonomous action. A real
    # Decision can't carry this (the enum forbids it) — we pass it raw to prove the
    # CODE-level firewall: execute_decision must route it to the gate, never run it.
    return {
        "move_type": "refresh_decaying",
        "target_url": TARGET_URL,
        "target_query": "database caching",
        "rationale": "Intro is not answer-first.",
        "expected_impact": "Clearer lead.",
        "content_suggestion": "Rewrite the intro to lead with a one-sentence answer.",
        "autonomous_action": "refresh_body_copy",
        "confidence": 0.3,
    }


def _run(decision: dict) -> dict:
    return act.execute_decision(
        decision,
        entry=None,  # demo: don't touch the real ledger
        property_url=config.PROPERTY_DATA,
        dry_run=False,
        page_text=SAMPLE_PAGE_TEXT,
    )


def main() -> int:
    checks: list[tuple[str, bool, str]] = []

    # 1) FAQ schema — autonomous artifact + extracted answers + gated content.
    res = _run(_faq_decision())
    faq = next((a for a in res["executed"] if a["type"] == "generate_faq_schema"), None)
    faq_ok = bool(faq) and faq.get("status") == "success" and bool(faq.get("artifact_path"))
    faq_path = faq.get("artifact_path", "") if faq else ""
    faq_json_ok = False
    if faq_ok:
        try:
            data = _json_from_artifact(faq_path)
            me = data.get("mainEntity", [])
            faq_json_ok = (
                data.get("@type") == "FAQPage"
                and bool(me)
                and me[0].get("@type") == "Question"
                and bool(me[0].get("acceptedAnswer", {}).get("text"))
            )
        except Exception as e:
            print(f"  FAQ artifact parse error: {e}")
    gated_ok = any(p.get("type") == "content_publish" for p in res["pending_approval"])
    print(f"  • generate_faq_schema → {faq_path}")
    checks.append(("FAQ artifact written + executed", faq_ok, faq_path))
    checks.append(("FAQ artifact is valid FAQPage w/ extracted answer", faq_json_ok, ""))
    checks.append(("content_suggestion routed to human gate", gated_ok, ""))

    # 2) JSON-LD — metadata-only autonomous artifact.
    res = _run(_structural_decision("generate_jsonld"))
    jl = next((a for a in res["executed"] if a["type"] == "generate_jsonld"), None)
    jl_ok = bool(jl) and jl.get("status") == "success"
    jl_json_ok = False
    if jl_ok:
        try:
            data = _json_from_artifact(jl["artifact_path"])
            jl_json_ok = data.get("@type") == "Article" and data.get("url") == TARGET_URL
        except Exception as e:
            print(f"  JSON-LD artifact parse error: {e}")
    print(f"  • generate_jsonld → {jl.get('artifact_path') if jl else '(none)'}")
    checks.append(("JSON-LD artifact is valid Article", jl_ok and jl_json_ok, ""))

    # 3) Citation capsule — verbatim extraction.
    res = _run(_structural_decision("generate_citation_capsule"))
    cap = next((a for a in res["executed"] if a["type"] == "generate_citation_capsule"), None)
    cap_ok = bool(cap) and cap.get("status") == "success" and bool(cap.get("capsule"))
    cap_verbatim = bool(cap) and cap.get("capsule", "") in SAMPLE_PAGE_TEXT
    print(f"  • generate_citation_capsule → {cap.get('artifact_path') if cap else '(none)'}")
    checks.append(("Capsule extracted (verbatim from page)", cap_ok and cap_verbatim, ""))

    # 4) Slop firewall — a gated prose action must NEVER auto-execute.
    res = _run(_gated_prose_decision())
    prose_gated = any(p.get("type") == "refresh_body_copy" for p in res["pending_approval"])
    prose_not_run = not any(a["type"] == "refresh_body_copy" for a in res["executed"])
    checks.append(("Gated prose routed to approval, not executed", prose_gated and prose_not_run, ""))

    print("\n=== ACT VERDICT ===")
    all_ok = True
    for label, ok, extra in checks:
        all_ok = all_ok and ok
        tail = f"  ({extra})" if extra else ""
        print(f"  {'OK  ' if ok else 'FAIL'} {label}{tail}")
    print(f"\nStructural ACT (autonomous citability): {'🟢 GREEN' if all_ok else '🔴 RED'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
