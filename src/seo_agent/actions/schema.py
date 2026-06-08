"""Autonomous structured-data generators: JSON-LD + FAQPage schema.

Both clear the slop firewall:

- ``generate_jsonld`` emits **metadata only** (schema.org markup built from the
  page URL and the money query/topic — no prose, no claims), so it always
  succeeds with no page fetch.
- ``generate_faq_schema`` uses the **real** money prompts as the questions and
  **extracts** the answers verbatim from the page's own text (no invention). If
  there is no page substance to extract from, it fails honestly rather than
  fabricate an answer.

Each writes a copy-paste-ready ``<script type="application/ld+json">`` block and
returns the raw JSON string (``json_content``) so callers can validate it parses.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from . import (
    ActionContext,
    artifact_result,
    extract_relevant_passage,
    jsonld_block,
    resolve_page_text,
    write_artifact,
)


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _topics(ctx: ActionContext) -> list[str]:
    """The real query/topic strings this page should own (deduped, non-empty)."""
    gap = ctx.decision.get("citation_gap") or {}
    candidates = [ctx.decision.get("target_query", ""), gap.get("prompt", "")]
    out: list[str] = []
    seen: set[str] = set()
    for c in candidates:
        c = (c or "").strip()
        if c and c.lower() not in seen:
            seen.add(c.lower())
            out.append(c)
    return out


def generate_jsonld(ctx: ActionContext) -> dict[str, Any]:
    """Build an Article JSON-LD block from known metadata (entity + freshness).

    Markup only — no page text needed, always succeeds. Adds ``about`` entities
    (entity_clarity) and a ``dateModified`` (freshness signal) so the page is
    machine-legible to the AI answer surface.
    """
    topics = _topics(ctx)
    headline = topics[0] if topics else ctx.url
    data: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": headline,
        "url": ctx.url,
        "mainEntityOfPage": {"@type": "WebPage", "@id": ctx.url},
        "dateModified": _today(),
    }
    if topics:
        data["about"] = [{"@type": "Thing", "name": t} for t in topics]

    pretty = json.dumps(data, indent=2, ensure_ascii=False)
    content = jsonld_block(ctx.url, data, pretty)
    artifact = write_artifact(ctx, "jsonld", "jsonld.html", content)
    return artifact_result(
        artifact,
        detail=f"Article JSON-LD generated ({len(topics)} entity topic(s), dateModified set) → {artifact.path}",
        json_content=pretty,
    )


def generate_faq_schema(ctx: ActionContext) -> dict[str, Any]:
    """Build a FAQPage schema: real money prompts as questions, extracted answers.

    Questions are the actual money prompts (no invented questions); each answer is
    the most relevant passage **extracted verbatim** from the page's own text. No
    page substance → honest error (never fabricate an answer).
    """
    questions = _topics(ctx)
    if not questions:
        return {
            "status": "error",
            "detail": "no money prompt/target_query available to seed FAQ questions.",
        }

    page_text = resolve_page_text(ctx)
    if not page_text:
        return {
            "status": "error",
            "detail": "no page substance to extract FAQ answers from (fetch failed / "
            "no page_text supplied) — refusing to fabricate answers.",
        }

    main_entity: list[dict[str, Any]] = []
    for q in questions:
        answer = extract_relevant_passage(page_text, q)
        if not answer:
            continue
        main_entity.append(
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": answer},
            }
        )

    if not main_entity:
        return {
            "status": "error",
            "detail": "could not extract any relevant answer passage from the page "
            "for the money prompts — refusing to fabricate.",
        }

    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": main_entity,
    }
    pretty = json.dumps(data, indent=2, ensure_ascii=False)
    content = jsonld_block(ctx.url, data, pretty)
    artifact = write_artifact(ctx, "faq_schema", "faq-schema.html", content)
    return artifact_result(
        artifact,
        detail=f"FAQPage schema generated ({len(main_entity)} Q&A, answers extracted "
        f"from page) → {artifact.path}",
        json_content=pretty,
    )
