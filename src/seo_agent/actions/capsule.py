"""Autonomous citation-capsule generator (extraction, not invention).

A *citation capsule* is the short, self-contained, quotable passage an AI answer
engine lifts when it cites a page. Sivon does not write one — it **extracts** the
page's own most-relevant passage for the money prompt and packages it as a
copy-paste-ready block with explicit source attribution. Because every sentence
is verbatim from the page, it clears the slop firewall. No page substance →
honest error (we never manufacture a claim).
"""

from __future__ import annotations

from typing import Any

from . import (
    ActionContext,
    artifact_result,
    extract_relevant_passage,
    resolve_page_text,
    write_artifact,
)


def _money_prompt(ctx: ActionContext) -> str:
    gap = ctx.decision.get("citation_gap") or {}
    return (gap.get("prompt") or ctx.decision.get("target_query") or "").strip()


def generate_citation_capsule(ctx: ActionContext) -> dict[str, Any]:
    """Extract the page's most-quotable passage for the money prompt → a capsule."""
    prompt = _money_prompt(ctx)
    if not prompt:
        return {
            "status": "error",
            "detail": "no money prompt/target_query to anchor the capsule extraction.",
        }

    page_text = resolve_page_text(ctx)
    if not page_text:
        return {
            "status": "error",
            "detail": "no page substance to extract a capsule from (fetch failed / no "
            "page_text supplied) — refusing to fabricate.",
        }

    passage = extract_relevant_passage(page_text, prompt)
    if not passage:
        return {
            "status": "error",
            "detail": "could not extract a relevant passage for the money prompt — "
            "refusing to fabricate.",
        }

    content = (
        f"# Citation capsule\n\n"
        f"**Money prompt:** {prompt}\n\n"
        f"**Source:** {ctx.url}\n\n"
        f"> {passage}\n\n"
        f"_Extracted verbatim from the page above by Sivon — no text invented. "
        f"Surface this as an answer-first lead so AI answer engines can lift it._\n"
    )
    artifact = write_artifact(ctx, "citation_capsule", "citation-capsule.md", content)
    return artifact_result(
        artifact,
        detail=f"Citation capsule extracted ({len(passage)} chars, verbatim) → {artifact.path}",
        capsule=passage,
    )
