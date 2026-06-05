# Build Progress & Resume Runbook

Living status for the Sivon SEO/GEO agent hackathon build. Read this first when
resuming. Strategy: `Sivon-SEO-GEO-Agent-Hackathon-Plan.md`. 6-day execution
plan: `~/.claude/plans/users-nishil-documents-work-seo-agent-s-crystalline-pudding.md`.

> **Deadline: 2026-06-11, 5:00 PM PT.** Days 0–4 done; Days 5–6 remain.

## ▶️ Paste this to resume in a new session
> Resume the Sivon SEO/GEO hackathon agent build in `/Users/nishil/Documents/work/seo-agent`.
> Read `PROGRESS.md` first. Days 0–4 (SENSE→THINK→ACT→REPORT) are done and green.
> Continue with **Day 5: hosted read-only demo (Cloud Run) + architecture diagram + 3-min video**.
> First re-verify the build with the smoke tests in PROGRESS.md.

## Status

| Day | Deliverable | Status |
|---|---|---|
| 0 | ADK + MCP + Gemini stack (spike) | ✅ green |
| 1 | SENSE servers — GSC / GA4 / CrUX (MCP) | ✅ verified live |
| 3 | THINK (structured Decision) + JSON ledger + REPORT digest | ✅ verified live |
| 4 | ACT — tiered autonomy + action registry + full cycle | ✅ verified live |
| 5 | Hosted demo (Cloud Run) + architecture diagram + 3-min video | ⬜ next |
| 6 | README polish + Devpost submission (Build / APAC) | ⬜ |

## Smoke tests (run these first when resuming)
```bash
cd /Users/nishil/Documents/work/seo-agent
# (one-time) uv venv --python 3.12 .venv && uv pip install --python .venv -e .
# (one-time) cp .env.example .env  # GOOGLE_API_KEY = a working Gemini key

.venv/bin/python -m seo_agent.spike        # Gemini+ADK+MCP end-to-end → 🟢
.venv/bin/python -m seo_agent.cycle --dry-run   # SENSE→THINK→ACT→REPORT, no write
.venv/bin/python -m seo_agent.cycle             # full loop incl. real sitemap resubmit
```
Expect: THINK picks `refresh_decaying` on the `claude-code-errors…2026-guide` page;
ACT does `request_recrawl` (sitemap resubmit, verifiable); content stays gated.

## Repo map
- `src/seo_agent/google_api/` — **vendored** from the `blog-google` skill (auth, GSC,
  GA4, CrUX, Indexing) + `gsc_sense.py` (new: URL Inspection, striking-distance, decay,
  `resubmit_sitemaps`).
- `src/seo_agent/mcp_servers/` — FastMCP servers: `gsc_server`, `ga4_server`,
  `crux_server`, `indexing_server`.
- `agent.py` — SENSE LlmAgent factory (wires the 3 MCP servers).
- `think.py` — THINK agent + ADK `SequentialAgent` loop + `run_loop()`.
- `act.py` — tiered-autonomy executor + action registry (extension seam).
- `models.py` — `Decision` schema. `ledger.py` — JSON ledger. `report.py` — digest.
- `cycle.py` — full SENSE→THINK→ACT→REPORT (`--dry-run` flag). `_run.py` — shared runner.
- `spike.py` / `sense_demo.py` / `loop_demo.py` — phase demos.
- `data/` — `ledger.json` + `digest-*.md` (gitignored).

## Key decisions (locked)
- Full ADK; Gemini 2.5-pro; MCP servers wrap Google APIs.
- v1 ACT = **request_recrawl** only (autonomous); content-publish is a registered-but-gated
  extension seam. Demo property = both (maketocreate.com data, sivonhq.com narrative).
- Hosted read-only demo for testing access.

## ⚠️ Gotchas the next session MUST know
1. **Gemini key is borrowed** from `growth-engine/backend/.env` into this repo's gitignored
   `.env`. Restricted `api_key` in `~/.config/claude-seo/google-api.json` is PageSpeed/CrUX
   only (blocked for Gemini). **Swap in a dedicated Gemini key before the public hosted demo.**
2. **Indexing API is a no-op for content pages** (job/video only). The real, verifiable
   autonomous action is **sitemap resubmission** (`last_submitted` advances). Do NOT claim
   "recrawled via Indexing API" in the video — the honest framing is in `act.py`/memory.
3. **CrUX returns no data** for maketocreate.com (low traffic). Lean the demo on **decay +
   the sitemap-recrawl action**, not CrUX. Data is thin-but-real.
4. Python **3.12** venv (system 3.14 too new for ADK). Creds: `~/.config/claude-seo/`
   (OAuth token cached, both properties `siteOwner`).

## TODO / open
- [ ] **Day 5**: Cloud Run read-only demo (pin to maketocreate.com; show ACT via **ledger
      replay**, not a live public write endpoint — avoids open Indexing/sitemap writes).
- [ ] **Day 5**: clean architecture diagram (from strategy §4) + 3-min video (script §9).
- [ ] **Day 6**: README polish, Devpost form (Theme=Build, Region=APAC), submit.
- [x] `git init` + push public repo → https://github.com/nishilbhave/sivon-seo-agent (public).
- [ ] Pre-flight (owner action): confirm hackathon registration + APAC region selectable.
- [ ] Optional (task #8): deterministic `ParallelAgent` SENSE (rubric + reliability); skip the
      bulk indexation-gap scan unless richer indexation story is wanted.
- [ ] Before public demo: swap Gemini key (see gotcha #1).
