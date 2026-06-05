# Sivon — Autonomous SEO/GEO Growth Agent

An autonomous SEO/GEO growth agent that **senses** what's underperforming through
Google's own data plane (Search Console, GA4, CrUX), **decides** the single
highest-ROI content move, **acts** on the safe parts itself (Indexing API,
reporting), and **reports** measurable deltas — closing the SEO loop that
founders never close.

Built on **Gemini + Agent Development Kit (ADK) + Model Context Protocol (MCP)**,
where MCP servers wrap Google's APIs as agent tools.

> Submission for the Google for Startups AI Agents Challenge — Track 1 (Build).

## The loop

```
SENSE  →  THINK  →  ACT  →  REPORT   (weekly)
```

- **SENSE** (parallel reads via MCP): striking-distance queries (pos 11–20),
  decaying pages, new queries, indexation gaps, GA4 organic + conversions, CrUX.
- **THINK** (Gemini): pick the ONE highest-ROI move with a rationale grounded in
  the numbers, plus a concrete content suggestion.
- **ACT** (tiered autonomy): submit URLs to the Indexing API autonomously and log
  every action. The content-publish leg (draft → human gate → Dev.to) is a
  designed extension seam, not enabled in v1.
- **REPORT**: a weekly digest of what moved, what the agent did, and what's pending.

## Architecture

```
ADK Orchestration Agent (Gemini brain)  —  SENSE → THINK → ACT → REPORT
        │ MCP tool calls
        ├── MCP: Search Console   (Search Analytics + URL Inspection)
        ├── MCP: GA4              (organic sessions + conversions / page)
        ├── MCP: PageSpeed/CrUX   (Core Web Vitals / page)
        └── MCP: Indexing API     (submit URL — the autonomous action)
        │
   State Ledger (JSON)  →  Weekly Digest (REPORT)
```

The Google API layer under `src/seo_agent/google_api/` is vendored from the
`blog-google` toolkit; it authenticates via OAuth token (with refresh) against
`~/.config/claude-seo/`, so **no secrets live in this repo**.

## Setup

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv -e .
cp .env.example .env          # add a Gemini (AI Studio) GOOGLE_API_KEY
```

Google SEO credentials (GSC / GA4 / Indexing / PageSpeed) are read from
`~/.config/claude-seo/google-api.json` + `oauth-token.json`.

## Verify the stack (Gemini + ADK + MCP)

```bash
.venv/bin/python -m seo_agent.spike
```

Runs the agent against live Search Console, forcing one Gemini turn + one MCP
tool call, and prints a GREEN/RED end-to-end verdict.
