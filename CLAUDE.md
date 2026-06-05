# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Sivon — an autonomous SEO/GEO growth agent submitted to the Google for Startups AI Agents Challenge. It runs a weekly loop: **SENSE** Google's data plane (Search Console, GA4, CrUX) → **THINK** the single highest-ROI move (Gemini) → **ACT** on the safe parts itself → **REPORT** a digest. Built on **Gemini + Agent Development Kit (ADK) + Model Context Protocol (MCP)**.

`PROGRESS.md` is the living status/runbook — read it first when resuming. `Sivon-SEO-GEO-Agent-Hackathon-Plan.md` is the full strategy.

## Commands

```bash
# One-time setup (Python 3.12 — system 3.14 is too new for ADK)
uv venv --python 3.12 .venv
uv pip install --python .venv -e .
cp .env.example .env          # set GOOGLE_API_KEY to a working Gemini (AI Studio) key

# Smoke tests — run these first when resuming, in this order:
.venv/bin/python -m seo_agent.spike            # Gemini+ADK+MCP end-to-end → 🟢/🔴
.venv/bin/python -m seo_agent.cycle --dry-run  # full SENSE→THINK→ACT→REPORT, no writes
.venv/bin/python -m seo_agent.cycle            # full loop incl. real sitemap resubmit

# Phase demos
.venv/bin/python -m seo_agent.sense_demo       # SENSE agent only
.venv/bin/python -m seo_agent.loop_demo        # SENSE→THINK only

# Override the target property (default: maketocreate.com)
.venv/bin/python -m seo_agent.cycle --property "sc-domain:sivonhq.com" --dry-run

# ADK conventions (agent.py exposes module-level root_agent)
.venv/bin/adk run seo_agent      # or: adk web
```

There is no test suite yet (`tests/` is empty); `pytest` is configured with `pythonpath = ["src"]` but unused. The smoke entrypoints above are the de-facto tests — each prints a GREEN/RED verdict.

## Architecture

The loop is **four phases with deliberately different execution models** — don't assume the LLM drives all of them:

- **SENSE** = an ADK `LlmAgent` (Gemini) wired to MCP tools. This is the only phase the model calls tools in.
- **THINK** = an ADK `LlmAgent` with **no tools** and a Pydantic `output_schema` (`Decision`). It reasons over the SENSE report (injected from session state via a callable instruction) and emits one structured move.
- **ACT** = **pure Python, not the LLM** (`act.py`). Tiered autonomy is enforced in code so the model *cannot* publish content even if it decides to. This is a security boundary, not a convention.
- **REPORT** = **deterministic markdown** (`report.py`), not LLM-generated, so the digest is reliable and cheap.

SENSE→THINK are composed with an ADK `SequentialAgent` (`think.build_growth_loop`); the handoff is via `output_key="sense_report"` written to session state, then read back by THINK's instruction. `cycle.py` orchestrates the full four-phase run and is the artifact meant to run on a schedule.

### Three-layer tool stack

```
ADK LlmAgent (Gemini)
   └─ MCPToolset over stdio (agent.py: _stdio_toolset)
        └─ mcp_servers/*.py   FastMCP servers (gsc/ga4/crux/indexing)
             └─ google_api/*.py   vendored Google API clients + auth
```

- `google_api/` is **vendored from the `blog-google` skill** (auth, GSC, GA4, CrUX, Indexing). New code there is `gsc_sense.py` (URL Inspection, striking-distance, week-over-week decay, `resubmit_sitemaps`).
- `mcp_servers/` are thin FastMCP wrappers exposing those clients as agent tools over stdio.
- `agent.py` launches each server as a subprocess (`sys.executable <server_path>`) and hands the toolset to the agent.

### Code-gated tiered autonomy (act.py)

`ACTION_REGISTRY` maps action name → `(handler, is_autonomous)`:
- `request_recrawl` → autonomous (runs with no human gate).
- `publish_content` → registered but `is_autonomous=False` — a designed **extension seam**, always routed to the human-approval gate in v1.

`execute_decision` always sends `decision.content_suggestion` to `pending_approval` and only ever auto-runs registered autonomous handlers. 24h per-URL recrawl dedupe lives here; 14-day per-move dedupe lives in `ledger.py`.

### State

`ledger.py` is a flat JSON file (`data/ledger.json`, gitignored) — the agent's cross-cycle memory, with dedupe so it doesn't re-decide the same move. `report.py` writes timestamped digests to `data/digest-*.md`. The ledger is designed to port to Firestore in the productized "Sivon HQ".

## Critical gotchas (these will bite you)

1. **Credentials are split across two sources.** The Gemini *brain* uses `GOOGLE_API_KEY` from `.env`. The Google *SEO APIs* (GSC/GA4/Indexing/CrUX) authenticate via OAuth token at `~/.config/claude-seo/google-api.json` + `oauth-token.json` (loaded by vendored `google_auth.py`). **No secrets live in this repo.** The restricted `api_key` in that config is PageSpeed/CrUX-only and is blocked for Gemini — the Gemini key in `.env` is currently borrowed from another project and must be swapped for a dedicated key before any public/hosted demo.

2. **The Indexing API is a no-op for content pages** (Google honors it for job/video pages only). The real, *verifiable* autonomous action is **sitemap resubmission** (`gsc_sense.resubmit_sitemaps` — `last_submitted` advances). `act.py` reports the Indexing ping honestly as "best-effort". Do not claim "recrawled via Indexing API" for content.

3. **Vendored modules use sibling imports**, not package-relative ones (`from google_auth import ...`, not `from .google_auth import ...`). Any module importing from `google_api/` must first put that dir on `sys.path` (see the `sys.path.insert(...)` blocks in the MCP servers, `act.py`, and `gsc_sense.py`). Mirror that pattern in new code rather than fixing the imports.

4. **MCP servers deliberately don't let the model choose the GA4 property id** — it's read from config (`ga4_server._configured_property`) because letting the model pass it produced hallucinated ids and 403s. Keep this constraint when adding tools.

5. **CrUX returns no data for low-traffic sites** (e.g. maketocreate.com). Lean demos on decay + the sitemap-recrawl action, not CrUX. The agent instruction (`agent.py`) already tells Gemini to say "no data" plainly rather than guess.

6. **Sitemap `indexed` counts are deprecated** by Google (always 0). `gsc_server.gsc_list_sitemaps` strips them; THINK's instruction warns against concluding deindexation from sitemap counts. Authoritative per-URL index state comes only from `gsc_url_inspect`.

7. **Not yet a git repo.** A public repo is a required hackathon deliverable but `git init` hasn't been run.

## Demo properties

Two are used intentionally (`config.py`): `PROPERTY_DATA = https://maketocreate.com/` carries the real before/after data story (URL-prefix property); `PROPERTY_PRODUCT = sc-domain:sivonhq.com` carries the productization narrative. Both are `siteOwner`.
