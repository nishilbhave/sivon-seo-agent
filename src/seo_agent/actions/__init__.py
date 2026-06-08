"""Structural ACT handlers — autonomous citability artifacts (Phase 3).

These are the *safe* hands of the agent: generators that emit structured data
(JSON-LD, FAQPage schema) and **extracted** (never invented) citation capsules,
delivered as copy-paste-ready files under ``data/artifacts/<cycle>/``. They clear
the slop firewall because they produce markup / metadata / extraction only — no
net-new visible prose. Net-new prose stays behind the human gate in ``act.py``.

This package module holds the pieces shared by every structural handler:

- ``ActionContext`` — the single argument every ``ACTION_REGISTRY`` handler now
  receives (url, property, the THINK decision, the cycle id, optional page text).
- ``Artifact`` + ``write_artifact`` — persist a generated artifact honoring the
  ``config.ACTION_SURFACE`` switch ("artifact" writes files; "github_pr"/"cms"
  are seams that fail loud).
- ``fetch_page_text`` / ``extract_relevant_passage`` — the deterministic
  (no-LLM) extraction primitives that keep FAQ answers and capsules sourced from
  the page's own substance.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Any, Optional

from .. import config

# --- Stopwords for the keyword-overlap extraction scorer -------------------
_STOPWORDS = frozenset(
    """a an the and or but of to in on for with at by from as is are was were be been
    being this that these those it its how what why when where which who whom whose do
    does did can could should would will shall may might must not no yes you your we our
    they their he she his her i me my mine us them""".split()
)

# Vertex/Markup-safe upper bound on fetched page text we keep for extraction.
_MAX_PAGE_CHARS = 40_000


@dataclass
class ActionContext:
    """Everything a structural handler needs, passed as one argument.

    ``page_text`` is optional: supplied directly by tests / the smoke demo
    (deterministic, no network) and left ``None`` in a real cycle so the handler
    fetches the live page itself via :func:`resolve_page_text`.
    """

    url: str
    property_url: str
    decision: dict[str, Any]
    cycle_id: str
    page_text: Optional[str] = None


@dataclass
class Artifact:
    """A generated, copy-paste-ready artifact written to the action surface."""

    kind: str  # "jsonld" | "faq_schema" | "citation_capsule"
    filename: str
    content: str
    path: str = ""  # repo-relative path once written (e.g. data/artifacts/<id>/x)


# --- artifact persistence (honors ACTION_SURFACE) --------------------------

def write_artifact(ctx: ActionContext, kind: str, filename: str, content: str) -> Artifact:
    """Persist an artifact for ``ctx``'s cycle, honoring ``config.ACTION_SURFACE``.

    "artifact" (default) writes ``data/artifacts/<cycle_id>/<filename>`` and
    returns the repo-relative path. "github_pr" / "cms" are designed seams — they
    raise ``NotImplementedError`` (operator-controlled config, fail loud) rather
    than silently doing the wrong thing.
    """
    surface = getattr(config, "ACTION_SURFACE", "artifact")
    if surface != "artifact":
        raise NotImplementedError(
            f"ACTION_SURFACE={surface!r} is a designed seam, not yet built. "
            "Only 'artifact' is implemented in v1 (writes copy-paste-ready files "
            "to data/artifacts/<cycle>/)."
        )
    cycle_dir = config.ARTIFACTS_DIR / ctx.cycle_id
    cycle_dir.mkdir(parents=True, exist_ok=True)
    out = cycle_dir / filename
    out.write_text(content)
    try:
        rel = str(out.relative_to(config.REPO_ROOT))
    except ValueError:
        rel = str(out)
    return Artifact(kind=kind, filename=filename, content=content, path=rel)


def artifact_result(artifact: Artifact, detail: str, **extra: Any) -> dict[str, Any]:
    """Build the handler return dict ``execute_decision`` files as 'executed'.

    Keeps the keys ``report.py`` reads (``status``, ``detail``) and adds the
    artifact pointers (ignored by report, used by the digest/console later).
    """
    return {
        "status": "success",
        "kind": artifact.kind,
        "artifact_path": artifact.path,
        "detail": detail,
        **extra,
    }


def jsonld_block(url: str, data: dict[str, Any], pretty: str) -> str:
    """Wrap a JSON-LD object as a copy-paste-ready ``<script>`` block."""
    return (
        f"<!-- Sivon — paste into the <head> of {url} -->\n"
        f'<script type="application/ld+json">\n{pretty}\n</script>\n'
    )


# --- deterministic page-text extraction (no LLM) ---------------------------

_TAG_RE = re.compile(r"<[^>]+>")
_SCRIPT_STYLE_RE = re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_WS_RE = re.compile(r"\s+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_WORD_RE = re.compile(r"[a-z0-9]+")


def fetch_page_text(url: str, timeout: int = 8) -> Optional[str]:
    """Best-effort fetch + regex strip of a page's visible text. None on failure.

    Regex-based (no ``bs4`` dependency): drop ``<script>``/``<style>`` bodies,
    strip remaining tags, unescape entities, collapse whitespace. Enough to feed
    the extraction scorer; not a full DOM parse.
    """
    if not url:
        return None
    try:
        import requests

        resp = requests.get(
            url, timeout=timeout, headers={"User-Agent": "SivonGEO/1.0 (+citability)"}
        )
        if resp.status_code != 200:
            return None
        ctype = resp.headers.get("Content-Type", "")
        if ctype and "html" not in ctype.lower() and "text" not in ctype.lower():
            return None
        raw = resp.text
    except Exception:
        return None
    no_scripts = _SCRIPT_STYLE_RE.sub(" ", raw)
    text = _TAG_RE.sub(" ", no_scripts)
    text = html.unescape(text)
    text = _WS_RE.sub(" ", text).strip()
    return text[:_MAX_PAGE_CHARS] or None


def resolve_page_text(ctx: ActionContext) -> Optional[str]:
    """Return ``ctx.page_text`` if supplied (test/demo), else fetch the live page."""
    if ctx.page_text:
        return ctx.page_text
    return fetch_page_text(ctx.url)


def _keywords(query: str) -> set[str]:
    return {w for w in _WORD_RE.findall((query or "").lower()) if w not in _STOPWORDS}


def _split_sentences(text: str) -> list[str]:
    parts = _SENTENCE_SPLIT_RE.split(_WS_RE.sub(" ", text).strip())
    return [s.strip() for s in parts if s.strip()]


def extract_relevant_passage(
    page_text: Optional[str], query: str, max_sentences: int = 3, min_chars: int = 40
) -> Optional[str]:
    """Extract the passage from ``page_text`` most relevant to ``query``.

    Deterministic and LLM-free: score each sentence by keyword overlap with the
    query, pick the highest-scoring contiguous window of up to ``max_sentences``.
    Falls back to the first substantive sentences when nothing overlaps. Returns
    ``None`` when there is no usable substance — the handlers fail honestly rather
    than fabricate. This is **extraction, not invention**.
    """
    if not page_text:
        return None
    sentences = _split_sentences(page_text)
    if not sentences:
        return None

    kw = _keywords(query)
    scores = [len(kw & _keywords(s)) for s in sentences]

    best_start, best_score = 0, -1
    for start in range(len(sentences)):
        window = sentences[start : start + max_sentences]
        score = sum(scores[start : start + max_sentences])
        if score > best_score:
            best_score, best_start = score, start

    if best_score > 0:
        passage = " ".join(sentences[best_start : best_start + max_sentences]).strip()
        if len(passage) >= min_chars or best_score > 0:
            return passage

    # Fallback: the first substantive sentences (a lede), still verbatim extraction.
    substantive = [s for s in sentences if len(s) >= min_chars] or sentences
    passage = " ".join(substantive[:max_sentences]).strip()
    return passage or None
