# Sivon HQ — Growth Terminal (web dashboard)

A read-only, dark, multi-panel dashboard over the live Sivon agent. Styled after
an AI-CMO terminal, but **every panel is backed by real `seo_agent` data** — no
faked agents. It's the hosted demo deliverable (`PROGRESS.md` Day 5) and doubles
as the "Sivon HQ" product teaser.

```
web/  (Next.js 16, App Router, Tailwind v4)
  │  server-side fetch (API_BASE)
  ▼
api/  (FastAPI)  ── imports ──▶  src/seo_agent/{ledger,report,models,config}
                 ── reads ────▶  data/{ledger.json, artifacts/, *.snapshot json}
```

The frontend's page is a Server Component that fetches all endpoints in parallel
and passes serializable props to the client panels (run console, analytics tabs,
copy buttons) — so the backend URL never reaches the browser and there are no
CORS hops on the read path.

## Panels (all real data)

- **Run console** — typewriter replay of the SENSE→THINK→ACT→REPORT trace.
- **Property** — Brand Blueprint + money prompts + paste-ready artifacts (FAQ
  schema / JSON-LD / citation capsule) with Copy buttons.
- **Analytics** — Traffic (GSC/GA4 funnel + top pages), SEO (rankings,
  striking-distance/decay), **GEO** (citation-gap: 0% brand-cited, competitors
  cited instead — the differentiator).
- **Growth Agent** — the single highest-ROI decision, autonomous executed
  actions, and the gated content move behind a human-approval control.
- **Recent ledger** — cross-cycle memory, with same-day duplicate moves collapsed
  into a `decided ×N` badge.

## Run locally

```bash
# 1) Backend (wired into the agent; no secrets needed on the read path)
uv pip install --python .venv -e ".[web]"
.venv/bin/uvicorn api.main:app --port 8000

# 2) Frontend (in another shell)
cd web
npm install
API_BASE=http://localhost:8000 npm run dev      # http://localhost:3000
```

## Data snapshots

The read path serves three snapshot files under `data/` (regenerate from a real
run; seeded from the 2026-06-08 cycle):

- `run-trace.json` — console lines for the replay
- `citation-checks.json` — GEO per-prompt verdicts
- `analytics.json` — GA4/GSC aggregates

`ledger.json`, `digest-*.md`, and `artifacts/<cycle>/` are read live from the
agent's own output — no duplication.

## Deploy to Cloud Run (two services)

> Outward-facing; needs your `gcloud` auth + project. Run these yourself.

```bash
PROJECT=your-gcp-project
REGION=us-central1

# Backend
gcloud run deploy sivon-api \
  --source . --dockerfile api/Dockerfile \
  --project "$PROJECT" --region "$REGION" --allow-unauthenticated

# note the printed sivon-api URL, then:
API_URL=https://sivon-api-xxxxx.a.run.app

# Frontend (point it at the backend)
gcloud run deploy sivon-web \
  --source web \
  --project "$PROJECT" --region "$REGION" --allow-unauthenticated \
  --set-env-vars "API_BASE=$API_URL"
```

The hosted backend serves only recorded/cached data — **no Gemini/Google calls on
the read path**, so the public demo needs no secrets and is deterministic.
