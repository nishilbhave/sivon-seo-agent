"""SENSE-layer analysis built on top of the vendored GSC primitives.

New code (not vendored): URL Inspection (indexation state) + derived signals
(striking-distance queries, week-over-week decay) that the agent's SENSE phase
consumes. Reuses `google_auth` + `gsc_query.query_search_analytics`.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta
from typing import Optional

try:
    from googleapiclient.discovery import build
except ImportError as e:  # pragma: no cover
    raise ImportError("google-api-python-client required") from e

# Sibling vendored modules.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from google_auth import get_oauth_credentials  # noqa: E402
import gsc_query  # noqa: E402

GSC_RO_SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]
GSC_WRITE_SCOPES = ["https://www.googleapis.com/auth/webmasters"]


def _gsc_service(scopes=GSC_RO_SCOPES):
    creds = get_oauth_credentials(scopes)
    if not creds:
        return None
    return build("searchconsole", "v1", credentials=creds)


def resubmit_sitemaps(property_url: str) -> dict:
    """Resubmit a property's sitemaps to nudge Google to recrawl (verifiable).

    The legitimate, API-supported crawl-request lever for content sites (unlike
    the Indexing API, which Google only honors for job/video pages). Verifiable:
    each sitemap's ``last_submitted`` timestamp advances.
    """
    before = {sm["path"]: sm.get("last_submitted") for sm in
              gsc_query.list_sitemaps(property_url).get("sitemaps", [])}
    if not before:
        return {"property": property_url, "error": "No sitemaps found to resubmit.",
                "resubmitted": [], "verifiable_change": False}

    svc = _gsc_service(GSC_WRITE_SCOPES)
    if not svc:
        return {"property": property_url, "error": "Could not build GSC write service.",
                "resubmitted": [], "verifiable_change": False}

    resubmitted, errors = [], []
    for path in before:
        try:
            svc.sitemaps().submit(siteUrl=property_url, feedpath=path).execute()
            resubmitted.append(path)
        except Exception as e:
            errors.append(f"{path}: {e}")

    after = {sm["path"]: sm.get("last_submitted") for sm in
             gsc_query.list_sitemaps(property_url).get("sitemaps", [])}
    changed = any(before.get(p) != after.get(p) for p in resubmitted)
    return {
        "property": property_url,
        "resubmitted": resubmitted,
        "errors": errors or None,
        "last_submitted_before": before,
        "last_submitted_after": after,
        "verifiable_change": changed,
    }


def inspect_url(property_url: str, page_url: str) -> dict:
    """Inspect a URL's indexation state via the GSC URL Inspection API.

    Args:
        property_url: GSC property ('https://maketocreate.com/' or 'sc-domain:...').
        page_url: The specific page URL to inspect.

    Returns coverage verdict, indexing/crawl state, and canonical info.
    """
    result = {"page": page_url, "property": property_url, "error": None}
    svc = _gsc_service()
    if not svc:
        result["error"] = "Could not build GSC service."
        return result
    try:
        resp = svc.urlInspection().index().inspect(
            body={"inspectionUrl": page_url, "siteUrl": property_url}
        ).execute()
        idx = resp.get("inspectionResult", {}).get("indexStatusResult", {})
        result.update({
            "verdict": idx.get("verdict"),
            "coverage_state": idx.get("coverageState"),
            "indexing_state": idx.get("indexingState"),
            "robots_txt_state": idx.get("robotsTxtState"),
            "page_fetch_state": idx.get("pageFetchState"),
            "last_crawl_time": idx.get("lastCrawlTime"),
            "google_canonical": idx.get("googleCanonical"),
            "user_canonical": idx.get("userCanonical"),
            "indexed": idx.get("coverageState") == "Submitted and indexed",
        })
    except Exception as e:
        msg = str(e)
        if "403" in msg:
            result["error"] = "Permission denied. Need siteOwner/full on this property."
        elif "429" in msg:
            result["error"] = "URL Inspection quota exceeded (≈2000/day, 600/min)."
        else:
            result["error"] = f"URL Inspection error: {e}"
    return result


def striking_distance(
    property_url: str,
    days: int = 28,
    min_impressions: int = 20,
    limit: int = 20,
) -> dict:
    """Queries sitting on page 2 (positions ~11-20) — one nudge from page 1.

    These are the highest-ROI ranking opportunities: real impressions, no clicks
    yet, close enough that a content refresh can move them onto page 1.
    """
    end = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
    start = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    data = gsc_query.query_search_analytics(
        property_url, start_date=start, end_date=end,
        dimensions=["query", "page"], row_limit=5000,
    )
    if data.get("error"):
        return {"property": property_url, "error": data["error"], "striking_distance": []}

    hits = []
    for row in data.get("rows", []):
        pos = row.get("position", 0)
        imp = row.get("impressions", 0)
        if 10.5 <= pos <= 20.5 and imp >= min_impressions:
            hits.append({
                "query": row.get("query"),
                "page": row.get("page"),
                "position": pos,
                "impressions": imp,
                "clicks": row.get("clicks", 0),
                "ctr": row.get("ctr", 0),
            })
    hits.sort(key=lambda r: r["impressions"], reverse=True)
    return {
        "property": property_url,
        "date_range": {"start": start, "end": end},
        "min_impressions": min_impressions,
        "count": len(hits),
        "striking_distance": hits[:limit],
    }


def decay(
    property_url: str,
    min_drop: float = 5.0,
    min_impressions: int = 30,
    limit: int = 20,
) -> dict:
    """Pages whose average position dropped week-over-week (decay watch).

    Compares a recent 7-day window to the prior 7-day window (both offset for
    GSC's ~3-day data lag) and flags pages that fell by >= ``min_drop`` positions.
    """
    recent_end = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
    recent_start = (datetime.now() - timedelta(days=10)).strftime("%Y-%m-%d")
    prior_end = (datetime.now() - timedelta(days=10)).strftime("%Y-%m-%d")
    prior_start = (datetime.now() - timedelta(days=17)).strftime("%Y-%m-%d")

    def by_page(start, end):
        d = gsc_query.query_search_analytics(
            property_url, start_date=start, end_date=end,
            dimensions=["page"], row_limit=5000,
        )
        return {r["page"]: r for r in d.get("rows", []) if r.get("page")}, d.get("error")

    recent, err = by_page(recent_start, recent_end)
    if err:
        return {"property": property_url, "error": err, "decaying": []}
    prior, _ = by_page(prior_start, prior_end)

    decaying = []
    for page, r in recent.items():
        p = prior.get(page)
        if not p:
            continue
        drop = r["position"] - p["position"]  # positive => worse
        if drop >= min_drop and r.get("impressions", 0) >= min_impressions:
            decaying.append({
                "page": page,
                "position_now": r["position"],
                "position_prior": p["position"],
                "position_drop": round(drop, 1),
                "impressions_now": r.get("impressions", 0),
                "clicks_now": r.get("clicks", 0),
            })
    decaying.sort(key=lambda x: x["position_drop"], reverse=True)
    return {
        "property": property_url,
        "recent_window": {"start": recent_start, "end": recent_end},
        "prior_window": {"start": prior_start, "end": prior_end},
        "min_drop": min_drop,
        "count": len(decaying),
        "decaying": decaying[:limit],
    }
