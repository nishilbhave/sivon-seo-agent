"""GEO-SENSE: AI-citation detection via Gemini + Google Search grounding.

The eyes-on-GEO layer. For a property's *money prompts* (its top GSC queries by
impressions), issue a grounded Gemini generation — the honest proxy for Google's
AI answer surface — and detect whether the brand is among the cited sources.

Detection is a **free domain match**, never an LLM judgement: Gemini's grounding
metadata returns, per citation, a ``web.title`` (which on the Developer API is the
publisher *domain*, e.g. ``"fotor.com"``) plus a Vertex redirect ``web.uri``. We
match the property host against the title-domain (free, no network) and, only when
needed (brand matched, or a title that isn't domain-shaped), resolve the redirect
to recover the authoritative host and the real page URL for ``brand_url``.

Pure library: parameters carry sensible defaults; callers (``geo_server`` /
``geo_sense_demo``) inject config. Mirrors the vendored sibling-import pattern.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from google import genai
from google.genai import types

# Sibling vendored modules (gsc_query uses `from google_auth import ...`).
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsc_query  # noqa: E402

# The CitationCheck schema lives in the app layer; put src/ on the path so this
# module can return it directly (importing it is side-effect free — pydantic only).
_SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)
from seo_agent.models import CitationCheck  # noqa: E402


# --- credentials -----------------------------------------------------------

def _ensure_gemini_key() -> str:
    """Return the Gemini key from the environment, loading .env if needed.

    MUST be ``GOOGLE_API_KEY`` from .env (the Gemini key) — NOT
    ``google_auth.load_config()['api_key']``, which prefers the restricted
    CrUX/PSI key that is blocked for Gemini.
    """
    key = os.environ.get("GOOGLE_API_KEY")
    if not key:
        try:
            from dotenv import load_dotenv
            # repo root is three parents up: google_api -> seo_agent -> src -> root
            from pathlib import Path
            load_dotenv(Path(__file__).resolve().parents[3] / ".env")
            key = os.environ.get("GOOGLE_API_KEY")
        except Exception:
            key = None
    if not key:
        raise RuntimeError(
            "GOOGLE_API_KEY (Gemini key) not found in environment or .env. "
            "GEO citation detection needs a working Gemini (AI Studio) key."
        )
    return key


def _genai_client() -> genai.Client:
    return genai.Client(api_key=_ensure_gemini_key())


# --- host helpers (the 'free domain match') --------------------------------

def _normalize_host(host: str | None) -> str:
    if not host:
        return ""
    h = host.strip().lower()
    if "://" in h:
        h = urlparse(h).netloc or h
    h = h.split("/")[0].split(":")[0]
    if h.startswith("www."):
        h = h[4:]
    return h


def _property_host(property: str) -> str:
    """Extract the bare host from a GSC property identifier.

    Handles 'sc-domain:example.com' and 'https://example.com/' alike.
    """
    p = (property or "").strip()
    if p.startswith("sc-domain:"):
        return _normalize_host(p.split(":", 1)[1])
    if "://" in p:
        return _normalize_host(urlparse(p).netloc)
    return _normalize_host(p)


def _hosts_match(brand_host: str, candidate_host: str) -> bool:
    """True if candidate is the brand host or a subdomain of it (normalized)."""
    b, c = _normalize_host(brand_host), _normalize_host(candidate_host)
    if not b or not c:
        return False
    return c == b or c.endswith("." + b)


def _title_to_host(title: str | None) -> str | None:
    """The grounding ``web.title`` is the publisher domain on the Developer API.

    Treat it as a host only when it looks like a bare domain (has a dot, no
    spaces or slashes); otherwise return None and let the caller resolve the
    redirect instead.
    """
    if not title:
        return None
    t = title.strip().lower()
    if not t or " " in t or "/" in t or "." not in t:
        return None
    return _normalize_host(t)


# --- redirect resolution (authoritative host + real URL; no LLM call) ------

_redirect_cache: dict[str, tuple[str | None, str | None]] = {}


def _resolve_redirect(uri: str | None) -> tuple[str | None, str | None]:
    """Best-effort resolve a Vertex grounding redirect to (host, real_url)."""
    if not uri:
        return None, None
    if uri in _redirect_cache:
        return _redirect_cache[uri]
    host, real_url = None, None
    try:
        import requests
        try:
            resp = requests.head(uri, allow_redirects=True, timeout=8)
            real_url = resp.url
        except Exception:
            resp = requests.get(uri, allow_redirects=True, timeout=8, stream=True)
            real_url = resp.url
            resp.close()
        host = _normalize_host(urlparse(real_url).netloc)
    except Exception:
        host, real_url = None, None
    _redirect_cache[uri] = (host, real_url)
    return host, real_url


# --- money prompts ---------------------------------------------------------

def money_prompts(property: str, limit: int = 25) -> list[str]:
    """Top-N money prompts for a property: its highest-impression GSC queries.

    Grounded in real demand (costs nothing to assemble) and reuses the vendored
    ``gsc_query`` Search Analytics client. 90-day window, deduped, impression-sorted.
    """
    end = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
    start = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
    data = gsc_query.query_search_analytics(
        property, start_date=start, end_date=end,
        dimensions=["query"], row_limit=1000,
    )
    if data.get("error"):
        return []
    rows = sorted(data.get("rows", []),
                  key=lambda r: r.get("impressions", 0), reverse=True)
    prompts: list[str] = []
    seen: set[str] = set()
    for r in rows:
        q = (r.get("query") or "").strip()
        if q and q.lower() not in seen:
            seen.add(q.lower())
            prompts.append(q)
        if len(prompts) >= limit:
            break
    return prompts


# --- grounded citation check ----------------------------------------------

def _grounded_once(prompt: str, model: str) -> list:
    """One grounded generation; return its grounding chunks (may be empty)."""
    client = _genai_client()
    tool = types.Tool(google_search=types.GoogleSearch())
    resp = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(tools=[tool]),
    )
    cands = resp.candidates or []
    if not cands:
        return []
    gm = cands[0].grounding_metadata
    return list(gm.grounding_chunks or []) if gm else []


def check_citation(
    prompt: str,
    brand_domain: str,
    samples: int = 3,
    model: str = "gemini-2.5-flash",
    resolve_urls: bool = True,
) -> CitationCheck:
    """Is the brand cited when Google's AI answers ``prompt``? (majority of N runs)

    Runs ``samples`` grounded generations, extracts each citation's host (free,
    from ``web.title``; redirect-resolved only when needed), and takes a majority
    vote on whether any of our hosts was cited. The verdict is a domain match —
    no LLM call is used to decide it.
    """
    brand_host = _normalize_host(brand_domain)
    votes: list[bool] = []
    all_hosts: list[str] = []
    brand_url: str | None = None
    completed = 0

    for _ in range(max(1, samples)):
        try:
            chunks = _grounded_once(prompt, model)
        except Exception:
            continue  # a failed sample contributes nothing (graceful)
        completed += 1
        sample_brand = False
        for ch in chunks:
            web = getattr(ch, "web", None)
            if not web:
                continue
            uri = getattr(web, "uri", None)
            host = _title_to_host(getattr(web, "title", None))
            real_url = None
            if host is None and resolve_urls:
                host, real_url = _resolve_redirect(uri)
            if not host:
                continue
            all_hosts.append(host)
            if _hosts_match(brand_host, host):
                sample_brand = True
                if brand_url is None:
                    if real_url:
                        brand_url = real_url
                    elif resolve_urls:
                        _, ru = _resolve_redirect(uri)
                        brand_url = ru or uri
                    else:
                        brand_url = uri
        votes.append(sample_brand)

    brand_cited = (sum(votes) > len(votes) / 2) if votes else False
    cited_sources = sorted(set(all_hosts))
    competitors = sorted(h for h in cited_sources if not _hosts_match(brand_host, h))

    return CitationCheck(
        prompt=prompt,
        engine="gemini_grounding",
        brand_cited=brand_cited,
        brand_url=brand_url,
        cited_sources=cited_sources,
        competitors_cited=competitors,
        samples=completed,
        checked_at=datetime.now(timezone.utc).isoformat(),
    )
