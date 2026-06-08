# Sivon — Live 24/7 GEO Growth Agent

**Status:** Drafted 2026-06-08. Sivon's v1 loop (SENSE→THINK→ACT→REPORT) is green; this spec evolves it from a weekly batch CLI into an always-on, GEO-first growth agent a customer can watch working — and trust — around the clock.
**Owner:** Nishil.
**Run mode:** Each phase is intended to run in a fresh Claude Code session using the bootstrap prompt at the end of that phase.

---

## Why this exists

Search is being rewritten. Google AI Overviews, ChatGPT, and Perplexity now answer the query instead of sending the click, and every brand with traffic is asking the same panicked question: *"How do I still get found when the answer is an AI, not a list of blue links?"* That is GEO — Generative Engine Optimization — and almost nobody has a real product for it. Classic SEO SaaS still optimizes for the old world. That gap is the wedge.

The product is **a tireless growth employee that works while you sleep.** Not a chatbot that hands you suggestions — a system that *watches* your Google data plane and AI-citation surface 24/7, *diagnoses* the single highest-ROI move, *does* the safe structural work itself, and leaves the one risky thing (net-new prose) pre-researched and queued for a one-click human approval by morning. The defensibility is **the data integration + the autonomy + the closed loop**, never the writing — the day the value lives in a prompt, a general assistant eats us.

The hard constraint that shapes everything: **Sivon must not autonomously generate and publish content.** Auto-generated prose is slop, and slop loses in both SEO and GEO. So "the work" is reframed — ~80% of a growth team's hours are monitoring, diagnosing, fixing structure, and researching, all of which are safe to automate and slop-free. Only the small net-new-prose slice stays human-gated, and even that arrives pre-chewed (brief + outline + sourced evidence). "Done" for the whole effort: a customer connects their site, and every morning sees a console showing what Sivon caught, fixed, and queued overnight — with before/after proof that its past moves earned real lift.

---

## Shared context — read this once before any phase

### Files this work touches

- `src/seo_agent/agent.py` — SENSE `LlmAgent` factory; wires MCP servers. New GEO server gets added here.
- `src/seo_agent/think.py` — THINK agent + ADK `SequentialAgent` loop (`build_growth_loop`, `run_loop`).
- `src/seo_agent/act.py` — tiered-autonomy executor + `ACTION_REGISTRY`. The security boundary.
- `src/seo_agent/models.py` — `Decision` Pydantic schema. Gets GEO extensions.
- `src/seo_agent/ledger.py` — JSON cross-cycle memory + dedupe. Gets ROI/before-after fields.
- `src/seo_agent/report.py` — deterministic markdown digest. Gets the "while you slept" framing.
- `src/seo_agent/cycle.py` — full four-phase orchestrator (`--dry-run`). The thing that runs on a schedule.
- `src/seo_agent/config.py` — property config (`PROPERTY_DATA`, `PROPERTY_PRODUCT`), GA4 id.
- `src/seo_agent/google_api/gsc_sense.py` — vendored + new: URL Inspection, striking-distance, decay, `resubmit_sitemaps`.
- `src/seo_agent/mcp_servers/*.py` — FastMCP servers (gsc/ga4/crux/indexing) over stdio.
- **New** `src/seo_agent/google_api/geo_sense.py` — GEO citation detection via Gemini grounding.
- **New** `src/seo_agent/mcp_servers/geo_server.py` — MCP wrapper for GEO tools.
- **New** `src/seo_agent/actions/` — structural action handlers (schema, FAQ, capsule generators).
- **New** `src/seo_agent/console/` — read-only web console (Cloud Run hostable).
- **New** `src/seo_agent/scheduler.py` + `src/seo_agent/alerts.py` — always-on loop + notifications.

### The current loop today

Four phases with deliberately different execution models. **SENSE** is an ADK `LlmAgent` (Gemini 2.5-pro) wired to MCP tools — the only phase the model calls tools. **THINK** is an `LlmAgent` with no tools and a Pydantic `output_schema` (`Decision`); it reads the SENSE report from session state (`output_key="sense_report"`) and emits one structured move. **ACT** is pure Python (`act.py`) — tiered autonomy is enforced in code so the model *cannot* publish content even if it decides to. **REPORT** is deterministic markdown (`report.py`). `cycle.py` orchestrates all four; `ledger.py` (flat JSON at `data/ledger.json`, gitignored) is cross-cycle memory with dedupe. v1's only autonomous action is `request_recrawl` (sitemap resubmit); `publish_content` is registered but `is_autonomous=False`.

### Cross-cutting rules

- **The slop firewall.** Anything that emits net-new visible prose or a substantive factual claim is **gated** (`is_autonomous=False`) — agent prepares it fully, a human approves. Anything that is structured data, metadata, or markup (JSON-LD, FAQ schema, meta tags, sitemap) is **autonomous** but still delivered as a ready-to-apply artifact/patch. This is the existing `act.py` semantic; every new action must declare its tier and respect it.
- **The moat is data + autonomy, never the prompt.** Every phase must deepen the GSC/GA4/GEO data integration or the autonomous execution loop. If a feature's value is "the LLM wrote something clever," it does not belong here.
- **Honest GEO framing.** Google AI Overviews has **no official API**; Gemini + Google Search grounding is the *honest proxy* ("Google's AI answer surface"), not a claim of literal AIO scraping. ChatGPT is not directly queryable (OpenAI API ≠ the ChatGPT product) — any future ChatGPT signal is labeled a proxy.
- **Indexing API is a no-op for content pages** (job/video only). The real, *verifiable* autonomous action is **sitemap resubmission** (`gsc_sense.resubmit_sitemaps` — `last_submitted` advances). Never claim "recrawled via Indexing API" for content.
- **Credentials are split.** Gemini *brain* uses `GOOGLE_API_KEY` from `.env`. Google *SEO APIs* use OAuth at `~/.config/claude-seo/google-api.json` + `oauth-token.json`. The current Gemini key is **borrowed** and must be swapped for a dedicated key before any public/hosted demo. No secrets in the repo.
- **GA4 property id is read from config, never chosen by the model** (`ga4_server._configured_property`) — model-chosen ids produced hallucinated 403s. Keep this for any new tool.
- **Vendored modules use sibling imports** (`from google_auth import ...`). Any module importing from `google_api/` must `sys.path.insert(...)` that dir first (see existing MCP servers, `act.py`, `gsc_sense.py`). Mirror this pattern; do not "fix" the imports.
- **Smoke entrypoints are the tests.** `tests/` is empty. Each phase ships a `python -m seo_agent.<demo>` entrypoint that prints a 🟢/🔴 verdict, following `spike.py` / `sense_demo.py` / `loop_demo.py`. That is the verification.
- **CrUX returns no data for low-traffic sites** (maketocreate.com). Lean GEO + decay, not CrUX. Sitemap `indexed` counts are deprecated (always 0) — authoritative index state comes only from `gsc_url_inspect`.

---

## Phase order

- Phase 1 — GEO SENSE (citation detection): run money prompts against Gemini grounding, detect whether the brand is cited, capture who is.
- Phase 2 — GEO THINK (gap diagnosis): for a missing/lost citation, diagnose *why* — what the cited competitor has that we don't.
- Phase 3 — Structural ACT (autonomous citability): generate JSON-LD / FAQ schema / citation capsules as ready-to-apply artifacts; prose stays gated.
- Phase 4 — Closed-loop ROI: track before/after of every move in the ledger and attribute lift ("I did X → +18%").
- Phase 5 — Glass-box console: read-only web dashboard of the latest cycle, citation map, "while you slept" digest, and approval queue. Cloud Run hostable.
- Phase 6 — Always-on loop: scheduled/event-driven runs + anomaly alerts + the human-approval execution path. This is the 24/7 delivery.
- Phase 7 — Multi-engine expansion (optional / "pro"): add Perplexity Sonar as a second citation engine; optional real-AIO scrape adapter.

Phases 1→4 are sequential (each consumes the prior's output). Phase 5 renders 1–4. Phase 6 schedules the whole loop and wires approval back to Phase 3 actions. Phase 7 is independent and can land any time after Phase 1.

---

## Phase 1 — GEO SENSE: AI citation detection

### Problem

Sivon senses Google's classic data plane (GSC/GA4/CrUX) but is blind to the AI-answer surface — it cannot tell whether the brand is cited when an AI answers the customer's money queries. This phase gives Sivon eyes on GEO. It is the foundation every later phase consumes.

### Approach

1. Derive the **money prompts** from real demand, not guesses: pull the top N queries the property already gets impressions for from GSC (`gsc_sense`), so the prompt list is grounded in actual intent and costs nothing to assemble.
2. For each prompt, issue **one grounded generation** through Gemini + Google Search grounding (the `google_search` tool), which returns an answer *with its cited sources*. This is the honest proxy for "Google's AI answer."
3. **Detection is a free domain match**, not an LLM call: check whether any of the property's URLs appear in the returned citations. Record `brand_cited`, our cited URL (if any), and the full competitor citation set.
4. Sample 2–3 runs per prompt for stability (AI answers are non-deterministic) and take majority on `brand_cited`.
5. Expose the whole thing as an MCP tool so SENSE's `LlmAgent` can call it alongside the GSC/GA4 tools — keeping the three-layer stack consistent.

### Files to touch

- `src/seo_agent/google_api/geo_sense.py` — **new.** Grounded query runner + citation extraction + domain match. Sibling-import + `sys.path` pattern.
- `src/seo_agent/mcp_servers/geo_server.py` — **new.** FastMCP server exposing `geo_check_citations(prompts: list[str])` and `geo_money_prompts(property, limit)`.
- `src/seo_agent/agent.py` — wire the GEO MCP server into the SENSE toolset (`_stdio_toolset`).
- `src/seo_agent/models.py` — add `CitationCheck` model.
- `src/seo_agent/config.py` — add `GEO_PROMPT_LIMIT` (default 25) and `GEO_SAMPLES` (default 3).
- `src/seo_agent/geo_sense_demo.py` — **new.** Smoke entrypoint → 🟢/🔴.

### Implementation details

```python
# models.py
class CitationCheck(BaseModel):
    prompt: str                      # the money query (from GSC top queries)
    engine: str = "gemini_grounding" # honest proxy for Google's AI answer surface
    brand_cited: bool
    brand_url: str | None = None     # which of our URLs was cited, if any
    cited_sources: list[str] = []    # all domains/URLs the engine cited
    competitors_cited: list[str] = []# cited sources that are not ours
    samples: int = 3                 # runs aggregated for this verdict
    checked_at: str                  # ISO8601
```

```python
# geo_sense.py — shape only
def money_prompts(property: str, limit: int = 25) -> list[str]: ...      # top GSC queries by impressions
def check_citation(prompt: str, brand_domain: str, samples: int = 3) -> CitationCheck: ...
# uses google.genai with the google_search grounding tool; parses grounding_metadata for cited URIs
```

Grounding pricing note for the executing session: Gemini Google-Search grounding has a free daily tier; beyond it, cost is per grounded query. At 25 prompts × weekly this is cents-to-free. Do **not** add other vendor engines here — that is Phase 7.

### Acceptance checklist

- [x] `CitationCheck` model added to `src/seo_agent/models.py` with the fields above.
- [x] `geo_sense.money_prompts()` returns the top-N GSC queries for a property by impressions (reuses `gsc_sense`/`gsc_query`).
- [x] `geo_sense.check_citation()` issues a Gemini grounded query, extracts cited source URIs from grounding metadata, and returns a populated `CitationCheck`.
- [x] Brand-cited detection is a domain match against the property host — no LLM call used for the match.
- [x] `geo_sense.check_citation()` aggregates `GEO_SAMPLES` runs and takes majority on `brand_cited`.
- [x] `mcp_servers/geo_server.py` exposes `geo_check_citations` and `geo_money_prompts` over stdio; property/limit come from config, not the model.
- [x] `agent.py` wires the GEO server into the SENSE toolset and the agent instruction mentions the citation signal.
- [x] `geo_sense_demo.py` runs end-to-end against `PROPERTY_DATA` and prints 🟢 with at least one real `CitationCheck`.

### Implementation notes (done 2026-06-08 — read before Phase 2)

- **`web.domain` is `None` on the Gemini *Developer* API** (AI Studio key). Citation
  detection therefore reads `web.title` (which IS the publisher domain there, e.g.
  `"redis.io"`) for a free match, and best-effort resolves the Vertex redirect
  `web.uri` only when needed (brand matched → real `brand_url`, or a non-domain
  title). Do **not** rely on `web.domain`. If Phase 7 adds Vertex/other engines,
  `web.domain` may be populated there — keep the title+redirect fallback.
- **Grounding key:** `geo_sense` reads `os.environ["GOOGLE_API_KEY"]` (the Gemini
  key from `.env`), never `google_auth.load_config()["api_key"]` (the restricted
  CrUX/PSI key, blocked for Gemini).
- **Config added beyond the spec's two:** `GEO_MODEL` (default `gemini-2.5-flash` —
  grounding is sampled `GEO_SAMPLES`× per prompt; cheaper/verified vs the brain
  model) and `GEO_CHECK_MAX` (default 6 — caps prompts per `geo_check_citations`
  call so one synchronous agent turn stays under the MCP timeout). The GEO MCP
  toolset also gets a longer stdio timeout (240s) in `agent.py`. The full
  `GEO_PROMPT_LIMIT` set is for the batch `cycle`, not one interactive call.
- **Verified GEO story on `maketocreate.com`:** brand cited 0/N; AI answers owned by
  `redis.io`, `amazon.com`, `prisma.io`, `geeksforgeeks.org`, etc. — the exact
  citation-gap input Phase 2 diagnoses.

### Verification

```bash
cd /Users/nishil/Documents/work/seo-agent
.venv/bin/python -m seo_agent.geo_sense_demo            # → 🟢, prints real CitationCheck rows
.venv/bin/python -m seo_agent.mcp_servers.geo_server &  # server boots without import errors
.venv/bin/python -m seo_agent.sense_demo                # SENSE agent now references citation signal
```

### Bootstrap prompt for new session

```
Execute Phase 1 of docs/specs/2026-06-08-sivon-live-geo-growth-agent.md
(GEO SENSE: AI citation detection).

Read the shared context section + Phase 1 in full. Plan first, then implement.
Hit every checkbox in the acceptance checklist. Verify with the commands at
the end of the phase. Do not start Phase 2 — stop after verification passes.
```

---

## Phase 2 — GEO THINK: citation gap diagnosis

### Problem

Knowing you're *not* cited is useless without knowing *why*. This phase makes THINK diagnose the gap: when a money prompt has a competitor cited and we are not, identify exactly what the winning page has that ours lacks — the structured-data, the answer-first passage, the comparison table, the sourced stat, the freshness — and recommend a specific, registry-backed action. This turns "you lost a citation" into "add this FAQ schema."

### Approach

1. Extend the `Decision` schema with a structured `CitationGap` so THINK emits a diagnosis, not prose.
2. Feed THINK both the GSC decay/striking-distance signals **and** the Phase 1 `CitationCheck` set via session state, so it weighs classic-SEO and GEO moves in one ranking and still emits a single highest-ROI move.
3. Constrain the diagnosis to a **fixed taxonomy of missing elements** (enum-like) so downstream ACT can map each to a concrete handler — no free-form "improve the content."
4. Keep THINK tool-less and schema-bound (it must not fetch competitor pages itself — that fetching, if needed, is a SENSE/MCP concern to add later; for v1 the diagnosis reasons over the citation set + page metadata already in state).

### Files to touch

- `src/seo_agent/models.py` — add `CitationGap`; extend `Decision` with optional `citation_gap` and broaden `action` enum.
- `src/seo_agent/think.py` — update THINK instruction to consume `CitationCheck` data and emit a `CitationGap` when the move is GEO-driven.
- `src/seo_agent/loop_demo.py` — extend to show the GEO diagnosis path.

### Implementation details

```python
# models.py
class MissingElement(str, Enum):
    faq_schema = "faq_schema"
    jsonld = "jsonld"
    answer_first_passage = "answer_first_passage"
    comparison_table = "comparison_table"
    sourced_stat = "sourced_stat"
    citation_capsule = "citation_capsule"
    freshness = "freshness"
    entity_clarity = "entity_clarity"

class CitationGap(BaseModel):
    prompt: str
    our_url: str | None
    winning_competitor: str | None      # cited source we're losing to
    missing_elements: list[MissingElement]
    recommended_action: str             # must be a key in ACT's registry
    rationale: str                      # one honest sentence; not marketing copy
```

`Decision` gains `citation_gap: CitationGap | None = None`. THINK's instruction gets an explicit rule: prefer the move with the clearest evidence and the safest (autonomous) action when ROI is comparable.

### Acceptance checklist

- [x] `MissingElement` enum and `CitationGap` model added to `models.py`.
- [x] `Decision` extended with optional `citation_gap`; `action` enum includes the new structural actions named in Phase 3.
- [x] THINK instruction in `think.py` injects the `CitationCheck` set from session state alongside the SENSE report.
- [x] THINK emits a `CitationGap` (with `missing_elements` from the enum and a registry-valid `recommended_action`) when it picks a GEO move.
- [x] THINK still emits exactly one `Decision` and never fetches tools (remains tool-less, schema-bound).
- [x] `recommended_action` is validated against `ACTION_REGISTRY` keys (fail loud if THINK invents one).
- [x] `loop_demo.py` shows a run where THINK diagnoses a real citation gap on `PROPERTY_DATA` and prints 🟢.

### Implementation notes (done 2026-06-08 — read before Phase 3)

- **Citation data reaches THINK via a deterministic pre-pass, not the SENSE tool
  call.** `think.run_loop` now runs `_geo_pre_pass()` (direct `geo_sense` calls,
  no LLM/MCP) BEFORE the agents, and seeds the result into the initial session
  state with `create_session(state={"citation_checks": [...]})`. THINK's callable
  instruction reads `ctx.state["citation_checks"]`. SENSE *still* runs its own
  `geo_check_citations` MCP call for its prose report, so **grounding runs twice
  per cycle** — accepted tradeoff for deterministic THINK input; a later
  cost-dedupe (have SENSE consume the pre-pass result) is an obvious seam.
  `run_loop` now returns a **4-tuple** `(sense_report, decision, tool_calls,
  citation_checks)`; both `loop_demo.py` and `cycle.py` were updated to match.
- **Phase-3 action names are registered NOW as stubs in `act.py`** (deviation
  from this phase's files-to-touch, required by the "validate against
  ACTION_REGISTRY keys" checkbox). `_handle_structural_stub` (autonomous,
  returns `status="not_implemented"`) backs `generate_jsonld` /
  `generate_faq_schema` / `generate_citation_capsule`; `_handle_gated_prose_stub`
  (gated) backs `refresh_body_copy` / `draft_new_content`. **Phase 3 just swaps
  these stub handlers for real artifact generators** — tiers and the firewall are
  already declared. In a real (non-dry) cycle a structural pick currently routes
  to `skipped` (not_implemented); `--dry-run` shows it as executed.
- **THINK needed strong steering to actually emit `citation_gap`.** First run it
  read the citation data, chose `generate_faq_schema`, but left `citation_gap`
  null — reframing the fix as a classic SERP-snippet play on a striking-distance
  page. The instruction now makes the diagnosis a **HARD REQUIREMENT** when any
  checked prompt is uncited-with-competitor, and requires the gap be **grounded
  in a real checks row** (verbatim prompt + an actual listed competitor).
  Competitor strength is reflected in `confidence` (observed 0.15 vs giants like
  amazon.com), never by skipping the diagnosis.
- **Verified GEO diagnosis on `maketocreate.com`:** money prompts (`database
  caching`, `database caching strategies`, …) are cited 0/N; THINK diagnoses
  `winning_competitor="amazon.com"`, `missing_elements=[faq_schema,
  answer_first_passage, entity_clarity]`, `recommended_action="generate_faq_
  schema"` (registry-valid), and `cycle --dry-run` gates the prose
  `content_suggestion` while the structural action runs — slop firewall intact.
- **Minor honest nit (not blocking):** THINK occasionally name-drops a competitor
  in the free-text `evidence`/`rationale` that wasn't in this run's checks (e.g.
  `redis.io`). The *structured* `citation_gap.winning_competitor` is grounded;
  only the prose embellishes. Tighten the "cite only competitors from the checks"
  rule if it bothers a reviewer.

### Verification

```bash
cd /Users/nishil/Documents/work/seo-agent
.venv/bin/python -m seo_agent.loop_demo                 # SENSE→THINK, prints a CitationGap → 🟢
.venv/bin/python -c "from seo_agent.models import Decision, CitationGap; print('models ok')"
```

### Bootstrap prompt for new session

```
Execute Phase 2 of docs/specs/2026-06-08-sivon-live-geo-growth-agent.md
(GEO THINK: citation gap diagnosis).

Read the shared context section + Phase 2 in full. Plan first, then implement.
Hit every checkbox in the acceptance checklist. Verify with the commands at
the end of the phase. Do not start Phase 3 — stop after verification passes.
```

---

## Phase 3 — Structural ACT: autonomous citability actions

### Problem

A diagnosis with no action is just advice. This phase gives Sivon hands for the *safe* GEO work: generate the JSON-LD, FAQ schema, and citation capsules that make existing human content citable — and deliver them as ready-to-apply artifacts. Net-new prose stays behind the human gate. This is where the slop firewall earns its keep.

### Approach

1. Add structural action handlers under `actions/`, each producing a **complete, ready-to-apply artifact** (a JSON-LD block, an FAQ schema, a `<meta>` patch, a citation capsule extracted from the page's *own* substance).
2. Register them in `ACTION_REGISTRY` with `is_autonomous=True` — they emit markup/metadata, not visible prose, so they clear the firewall. Register the prose-producing moves (refresh body copy, draft net-new) with `is_autonomous=False`.
3. Choose the **action surface**: for v1, the artifact is written to `data/artifacts/` and surfaced in the digest/console as a copy-paste-ready block (platform-agnostic, zero-risk). A GitHub-PR adapter and a CMS adapter are seams for later, behind a config switch. *(Open decision — default is `artifact`; confirm before executing Phase 3.)*
4. Preserve the existing dedupe (24h per-URL recrawl, 14-day per-move) and route every gated action to `pending_approval` exactly as today.

### Files to touch

- `src/seo_agent/actions/__init__.py` — **new.** Handler registry helpers.
- `src/seo_agent/actions/schema.py` — **new.** `generate_jsonld`, `generate_faq_schema` (autonomous).
- `src/seo_agent/actions/capsule.py` — **new.** `generate_citation_capsule` from existing page substance (autonomous; extraction, not invention).
- `src/seo_agent/act.py` — register new handlers in `ACTION_REGISTRY` with correct tiers; write artifacts to `data/artifacts/`.
- `src/seo_agent/config.py` — add `ACTION_SURFACE` (`"artifact" | "github_pr" | "cms"`, default `"artifact"`).
- `src/seo_agent/act_demo.py` — **new.** Smoke entrypoint → 🟢/🔴.

### Implementation details

```python
# act.py — registry shape (extends existing ACTION_REGISTRY)
ACTION_REGISTRY = {
    "request_recrawl":        (handle_recrawl,        True),   # existing, verifiable
    "generate_jsonld":        (handle_jsonld,         True),   # markup → autonomous
    "generate_faq_schema":    (handle_faq_schema,     True),   # schema → autonomous
    "generate_citation_capsule": (handle_capsule,     True),   # extraction → autonomous
    "refresh_body_copy":      (handle_refresh_draft,  False),  # prose → GATED
    "draft_new_content":      (handle_new_draft,      False),  # prose → GATED
    "publish_content":        (handle_publish,        False),  # existing, GATED
}
```

Each autonomous handler returns an `Artifact` (path + kind + the content) written under `data/artifacts/<cycle>/`. Gated handlers return a `pending_approval` record carrying the pre-researched draft/brief — never executing on their own.

### Acceptance checklist

- [x] `actions/schema.py` produces valid JSON-LD and FAQPage schema as strings, validated as parseable JSON.
- [x] `actions/capsule.py` produces a citation capsule sourced from supplied page text (extraction only — no fabricated claims).
- [x] New autonomous handlers registered in `ACTION_REGISTRY` with `is_autonomous=True`; prose handlers registered `is_autonomous=False`.
- [x] `execute_decision` writes autonomous artifacts to `data/artifacts/<cycle>/` and still routes all gated actions to `pending_approval`.
- [x] No prose-producing action can run autonomously (assert: every `True`-tier handler emits only markup/metadata/extraction).
- [x] Existing dedupe (24h per-URL recrawl, 14-day per-move) still enforced.
- [x] `ACTION_SURFACE` config switch present; default `"artifact"` writes copy-paste-ready files.
- [x] `act_demo.py` runs a Decision with a `generate_faq_schema` move end-to-end and prints 🟢 with the artifact path.

### Implementation notes (done 2026-06-08 — read before Phase 4)

- **All `ACTION_REGISTRY` handlers now take ONE argument, an `ActionContext`**
  (`actions/__init__.py`): `url`, `property_url`, `decision` (the THINK dict),
  `cycle_id`, and optional `page_text`. `_handle_recrawl` / `_handle_content_publish`
  were migrated to this signature; `execute_decision` builds the ctx and calls
  `handler(ctx)`. The old `(url, property_url)` signature is gone — mirror the ctx
  shape for any new handler (Phase 6's `approve_and_execute` will reuse it).
- **Artifacts** land in `data/artifacts/<cycle_id>/` (cycle_id = UTC
  `%Y%m%d-%H%M%S`), **gitignored** as runtime data. Each autonomous action dict
  now carries `cycle_id` + `artifact_path` (repo-relative) — that's the hook
  Phase 5's console reads. Files are copy-paste-ready: schema actions write a
  `<script type="application/ld+json">…</script>` block (`jsonld.html` /
  `faq-schema.html`); the capsule writes `citation-capsule.md`.
- **`ACTION_SURFACE` default `"artifact"`; `github_pr` / `cms` raise
  `NotImplementedError`** in `write_artifact` (operator-controlled config, fail
  loud — confirmed decision). The GitHub-PR / CMS adapters are the seam Phase 5+
  fills.
- **Extraction is deterministic + regex-based — `bs4` is NOT in the venv.**
  `fetch_page_text` strips tags via regex; `extract_relevant_passage` scores
  sentences by keyword overlap with the money prompt and returns the best window
  (no LLM). FAQ **questions are the real money prompts verbatim** (no invented
  questions — so a question's `name` may be a keyword phrase like `"database
  caching"`, not a literal "What is…?"; honest over polished). FAQ answers + the
  capsule are **extracted verbatim**; if there is no page substance, the handler
  returns `status="error"` and never fabricates.
- **`--dry-run` writes nothing.** `execute_decision` still short-circuits before
  the handler (`status="dry_run"`), so no artifact/no page fetch in a dry cycle —
  the structural pick shows as `dry_run`/executed. A **real (non-dry) cycle**
  fetches the live `target_url` itself (`page_text=None` → `resolve_page_text`).
  `cycle.py` was NOT changed (it already passed the decision through unchanged);
  `page_text` is a new optional `execute_decision` kwarg the demo uses to stay
  network-free.
- **`act_demo.py`** passes `entry=None` (no real-ledger write) + a deterministic
  `SAMPLE_PAGE_TEXT`, so it needs neither network nor ledger. It validates the
  on-disk artifacts (parses FAQPage + Article JSON-LD out of the `<script>`
  block), asserts the capsule is verbatim-from-page, and proves the firewall by
  feeding a gated registry key as `autonomous_action` and asserting it routes to
  `pending_approval` and never executes.
- **Verified on `maketocreate.com`:** `act_demo` 🟢 (6/6 checks). `cycle --dry-run`
  🟢 — THINK diagnosed `database caching` → `amazon.com` →
  `recommended_action=generate_faq_schema` (registry-valid), ACT showed it as
  `dry_run`, and the net-new-prose `content_suggestion` was gated to
  `pending_approval`. Slop firewall intact end-to-end.

### Verification

```bash
cd /Users/nishil/Documents/work/seo-agent
.venv/bin/python -m seo_agent.act_demo                  # → 🟢, prints artifact path
ls data/artifacts/                                      # artifact files exist
.venv/bin/python -m seo_agent.cycle --dry-run           # full loop still green, gated stays gated
```

### Bootstrap prompt for new session

```
Execute Phase 3 of docs/specs/2026-06-08-sivon-live-geo-growth-agent.md
(Structural ACT: autonomous citability actions).

Read the shared context section + Phase 3 in full. Plan first, then implement.
Hit every checkbox in the acceptance checklist. Verify with the commands at
the end of the phase. Do not start Phase 4 — stop after verification passes.
```

---

## Phase 4 — Closed-loop ROI attribution

### Problem

Customers keep paying for *proof*, not activity. Today the ledger records what Sivon did but not what it earned. This phase closes the loop: snapshot the metric state at the moment of each move, re-measure after N days, and attribute the delta — so the digest can say "I resubmitted this page three weeks ago → +18% impressions." This is the retention engine.

### Approach

1. On every executed move, write a **before snapshot** to the ledger (impressions/clicks/position for the affected query+page, and `brand_cited` state for GEO moves) with the timestamp.
2. Add a **measurement pass** that, for moves older than the attribution window, pulls the current metrics and computes the delta, storing an `outcome` block on the ledger entry.
3. `report.py` reads outcomes and renders a "results so far" section — honest about attribution limits (correlation, not proof; note confounders).
4. Keep it Firestore-portable: the ledger stays a flat JSON shape that maps cleanly to documents.

### Files to touch

- `src/seo_agent/ledger.py` — add `before` snapshot on write; add `measure_outcomes(window_days)` and `outcome` block.
- `src/seo_agent/report.py` — render a "results so far" section from outcomes.
- `src/seo_agent/config.py` — add `ATTRIBUTION_WINDOW_DAYS` (default 21).
- `src/seo_agent/cycle.py` — call `measure_outcomes()` each run before REPORT.
- `src/seo_agent/roi_demo.py` — **new.** Smoke entrypoint → 🟢/🔴.

### Implementation details

```python
# ledger.py — entry shape additions
{
  "move": "generate_faq_schema",
  "url": "...",
  "before": {"impressions": 1200, "clicks": 38, "position": 8.4, "brand_cited": false, "at": "2026-06-08T..."},
  "outcome": {"impressions": 1416, "clicks": 47, "position": 6.1, "brand_cited": true,
              "delta_impressions_pct": 18.0, "measured_at": "2026-06-29T...", "window_days": 21}
}
```

`measure_outcomes()` re-queries GSC (and re-runs the Phase 1 citation check for GEO moves) for entries whose `before.at` is older than the window and lack an `outcome`.

### Acceptance checklist

- [ ] `ledger.py` writes a `before` snapshot (GSC metrics + `brand_cited` for GEO moves) on every executed move.
- [ ] `measure_outcomes(window_days)` finds entries past the window without an `outcome` and fills it with current metrics + computed deltas.
- [ ] `delta_impressions_pct` (and click/position deltas) computed correctly from before/after.
- [ ] GEO moves re-run the Phase 1 citation check to record `brand_cited` transition in the outcome.
- [ ] `cycle.py` invokes `measure_outcomes()` before REPORT each run.
- [ ] `report.py` renders a "results so far" section listing moves with their attributed deltas and an honest attribution caveat.
- [ ] Ledger JSON shape remains flat/document-portable (no nested objects that wouldn't map to Firestore).
- [ ] `roi_demo.py` seeds a past move, runs measurement, and prints 🟢 with a computed delta.

### Verification

```bash
cd /Users/nishil/Documents/work/seo-agent
.venv/bin/python -m seo_agent.roi_demo                  # → 🟢, prints attributed delta
.venv/bin/python -m seo_agent.cycle --dry-run           # digest now includes "results so far"
```

### Bootstrap prompt for new session

```
Execute Phase 4 of docs/specs/2026-06-08-sivon-live-geo-growth-agent.md
(Closed-loop ROI attribution).

Read the shared context section + Phase 4 in full. Plan first, then implement.
Hit every checkbox in the acceptance checklist. Verify with the commands at
the end of the phase. Do not start Phase 5 — stop after verification passes.
```

---

## Phase 5 — Glass-box console (read-only web UI)

### Problem

The agent's intelligence is invisible — it lives in `ledger.json` and markdown digests. A customer (and a hackathon judge) can't *see* it working. This phase renders the loop: a read-only web console showing the latest cycle's SENSE signals, the citation map, the chosen move with its diagnosis, the autonomous actions taken, the ROI so far, and the approval queue. It is the "while you slept" feeling made visible, and it doubles as the hosted demo.

### Approach

1. Build a small **read-only** web app (FastAPI serving JSON + a single static page, or server-rendered) that reads `data/ledger.json`, `data/artifacts/`, and the latest digest — no live writes, no auth surface that can mutate the site.
2. Surface four panels: **Watchman** (decay / striking-distance / citation-loss signals), **Decision** (the one move + `CitationGap` rationale), **Actions** (autonomous artifacts done + gated items pending), **Results** (ROI deltas).
3. Drive ACT via **ledger replay**, not a public write endpoint — avoids exposing open Indexing/sitemap writes (per PROGRESS.md Day-5 plan).
4. Make it **Cloud Run hostable**: stateless, reads a mounted/synced data dir, pinned to `PROPERTY_DATA` for the demo.

### Files to touch

- `src/seo_agent/console/app.py` — **new.** FastAPI read-only endpoints (`/api/cycle`, `/api/ledger`, `/api/artifacts`).
- `src/seo_agent/console/static/index.html` — **new.** Single-page dashboard (four panels).
- `src/seo_agent/console/__init__.py` — **new.**
- `Dockerfile` — **new.** Cloud Run container (Python 3.12, read-only).
- `src/seo_agent/config.py` — add `CONSOLE_PROPERTY` (demo pin) and data-dir path.

### Implementation details

Endpoints are pure reads over existing artifacts; no endpoint writes to GSC, the Indexing API, or the customer site. The page polls `/api/cycle` and renders the four panels. Keep dependencies minimal (FastAPI + uvicorn already ADK-adjacent). Auth: none needed for a read-only demo, but the container must expose **no** mutation route.

### Acceptance checklist

- [ ] `console/app.py` serves `/api/cycle`, `/api/ledger`, `/api/artifacts` as read-only JSON from the data dir.
- [ ] No console endpoint can trigger a GSC/Indexing/sitemap write or a cycle run (read-only proven by route audit).
- [ ] `static/index.html` renders four panels: Watchman, Decision (+CitationGap), Actions (done + pending), Results (ROI).
- [ ] The page shows the latest cycle for `CONSOLE_PROPERTY` from real ledger/artifact data.
- [ ] Pending gated items render in an "awaiting approval" queue (display-only in this phase).
- [ ] `Dockerfile` builds a Python 3.12 image that boots the console and serves the page.
- [ ] App reads data from a configurable dir so Cloud Run can mount/sync it.
- [ ] Local run renders the dashboard end-to-end with no console errors.

### Verification

```bash
cd /Users/nishil/Documents/work/seo-agent
.venv/bin/uvicorn seo_agent.console.app:app --port 8080 &   # boots
curl -s localhost:8080/api/cycle | head                      # returns real cycle JSON
# open http://localhost:8080 — four panels render with real data
docker build -t sivon-console . && docker run -p 8080:8080 sivon-console   # container serves page
```

### Bootstrap prompt for new session

```
Execute Phase 5 of docs/specs/2026-06-08-sivon-live-geo-growth-agent.md
(Glass-box console: read-only web UI).

Read the shared context section + Phase 5 in full. Plan first, then implement.
Hit every checkbox in the acceptance checklist. Verify with the commands at
the end of the phase. Do not start Phase 6 — stop after verification passes.
```

---

## Phase 6 — Always-on loop: scheduling, alerts & approval execution

### Problem

A weekly CLI run isn't a 24/7 employee. This phase makes Sivon *always on*: it runs the loop on a schedule, pushes an alert the moment something decays or a citation is lost, and gives the human a real one-click path to approve a gated move — which then executes. This is the "works while you sleep, you wake up to finished work + one decision" delivery.

### Approach

1. Add a **scheduler** entrypoint runnable as a cron / Cloud Scheduler target that invokes `cycle.py` and persists results.
2. Add an **alerts** module that fires on threshold events (decay > X%, citation lost, index drop) to email/Slack with a deep link to the console.
3. Wire the **approval execution path**: a gated `pending_approval` item, once approved (via a signed token / authenticated action — *not* an open public endpoint), runs its handler. This is the only place a gated move ever executes, and it requires an explicit human act.
4. Keep the write surface tight: approval execution is authenticated and scoped to the owner; the public console stays read-only.

### Files to touch

- `src/seo_agent/scheduler.py` — **new.** Schedulable entrypoint wrapping `cycle.run()`.
- `src/seo_agent/alerts.py` — **new.** Threshold detection + email/Slack push with console deep link.
- `src/seo_agent/act.py` — add `approve_and_execute(approval_id, token)` honoring the slop firewall (only runs the specific approved handler).
- `src/seo_agent/console/app.py` — add an **authenticated** approval action (separate from the read-only API).
- `src/seo_agent/config.py` — alert thresholds, channel webhooks, approval secret.
- `src/seo_agent/scheduler_demo.py` — **new.** Smoke entrypoint → 🟢/🔴.

### Implementation details

```python
# act.py
def approve_and_execute(approval_id: str, token: str) -> ActionResult:
    """Verify token + owner, load the pending_approval record, run ONLY its
    handler. Gated prose still required a human to reach this point."""
```

Scheduler is intentionally thin — all logic stays in `cycle.py`; the scheduler just invokes and records. Alerts are best-effort and never block a cycle.

### Acceptance checklist

- [ ] `scheduler.py` runs a full cycle headless and records the result; suitable as a cron/Cloud Scheduler target.
- [ ] `alerts.py` detects decay/citation-loss/index-drop threshold events and pushes a notification with a console deep link.
- [ ] `act.approve_and_execute()` runs only the specific approved handler and requires a valid token + owner check.
- [ ] No gated prose action can execute without passing through `approve_and_execute` (firewall preserved).
- [ ] The console's approval action is authenticated and separate from all read-only routes.
- [ ] Alerts are best-effort and never block or fail a cycle.
- [ ] `scheduler_demo.py` runs a scheduled cycle + simulated approval execution and prints 🟢.

### Verification

```bash
cd /Users/nishil/Documents/work/seo-agent
.venv/bin/python -m seo_agent.scheduler_demo            # → 🟢, runs cycle + approval path
.venv/bin/python -m seo_agent.scheduler --once          # single scheduled run completes
# trigger a threshold event in test data → alert fires to configured channel
```

### Bootstrap prompt for new session

```
Execute Phase 6 of docs/specs/2026-06-08-sivon-live-geo-growth-agent.md
(Always-on loop: scheduling, alerts & approval execution).

Read the shared context section + Phase 6 in full. Plan first, then implement.
Hit every checkbox in the acceptance checklist. Verify with the commands at
the end of the phase. Do not start Phase 7 — stop after verification passes.
```

---

## Phase 7 — Multi-engine expansion (optional / "pro tier")

### Problem

v1 reads one AI surface (Gemini grounding ≈ Google's AI answer). A richer "where am I cited across the AI web" story wants a second independent engine. This phase adds Perplexity Sonar (native citations, cheap) and leaves a seam for a real-AIO scrape adapter — gated behind a pro tier so base cost stays near zero.

### Approach

1. Add a Perplexity Sonar engine behind the same `CitationCheck` interface, so detection and diagnosis are engine-agnostic.
2. Aggregate per-engine results into a single citation map; THINK weighs "cited in 0/2 engines" vs "1/2."
3. Add an optional SERP-provider adapter (DataForSEO/SerpApi) for true AI Overviews — config-gated, off by default, documented as a paid add-on.
4. Label every engine honestly (Perplexity = Perplexity; AIO scrape = real AIO; Gemini grounding = Google AI proxy).

### Files to touch

- `src/seo_agent/google_api/geo_sense.py` — generalize to multiple engines behind one interface.
- `src/seo_agent/config.py` — `GEO_ENGINES` list + per-engine API keys (Perplexity, optional SERP provider).
- `src/seo_agent/models.py` — `CitationCheck.engine` already supports this; add a `CitationMap` aggregate if useful.
- `src/seo_agent/geo_sense_demo.py` — extend to show multi-engine output.

### Implementation details

Keep each engine a small adapter returning a `CitationCheck`. The aggregate is a simple per-prompt rollup. No engine is required — the system degrades to whatever keys are present (progressive availability, like the existing credential tiers).

### Acceptance checklist

- [ ] Perplexity Sonar adapter returns a populated `CitationCheck` with native citations.
- [ ] `geo_sense` runs all engines listed in `GEO_ENGINES` and aggregates per-prompt results.
- [ ] System degrades gracefully when an engine's key is absent (no crash, just fewer engines).
- [ ] Optional SERP/AIO adapter present but off by default and clearly labeled as a paid add-on.
- [ ] Every engine is labeled honestly in output (no "ChatGPT" claim without a real source).
- [ ] `geo_sense_demo.py` shows a multi-engine citation map and prints 🟢.

### Verification

```bash
cd /Users/nishil/Documents/work/seo-agent
.venv/bin/python -m seo_agent.geo_sense_demo            # → 🟢, multi-engine map when keys present
# with only GOOGLE_API_KEY set → still 🟢 with Gemini-only (graceful degrade)
```

### Bootstrap prompt for new session

```
Execute Phase 7 of docs/specs/2026-06-08-sivon-live-geo-growth-agent.md
(Multi-engine expansion).

Read the shared context section + Phase 7 in full. Plan first, then implement.
Hit every checkbox in the acceptance checklist. Verify with the commands at
the end of the phase. This is the final phase — stop after verification passes.
```

---

## Out of scope

- **Autonomous publishing of net-new prose.** Permanently gated by design — not a phase, a boundary.
- **Literal ChatGPT citation tracking.** The OpenAI API is not the ChatGPT product; any ChatGPT signal would be a labeled proxy, not in this spec.
- **Full multi-tenant SaaS** (per-customer auth, billing, onboarding, Firestore migration). The ledger is *designed* to port to Firestore, but the migration is "Sivon HQ," a separate initiative.
- **Rank tracking at SERP scale / daily polling.** GEO state moves weekly; we deliberately don't poll daily.
- **A CMS/WordPress write integration as default.** Left as a Phase 3 seam (`ACTION_SURFACE`), not built in v1.

## Known limitations

- **Gemini grounding is a proxy for AI Overviews,** not literal AIO data — honest, but not identical. True AIO needs the Phase 7 paid adapter.
- **AI answers are non-deterministic;** sampling reduces but doesn't eliminate citation-detection noise.
- **ROI attribution is correlation, not proof** — confounders (algorithm updates, seasonality) exist; the report says so.
- **Structure can't rescue genuinely thin content** — schema and capsules make *real* content citable; they don't manufacture substance. That requires the human/proprietary data behind the gate.
- **The Gemini key is borrowed** and PageSpeed/CrUX `api_key` is blocked for Gemini — swap in a dedicated key before any public/hosted run (Phases 5–6).

## Done criteria

When all phases are checked off: a customer connects their property and Sivon runs on its own schedule, sensing both Google's classic data plane and its AI-citation surface. Each cycle it detects whether the brand is cited for its money prompts, diagnoses any gap against the winning competitor, autonomously ships the safe structural fixes (JSON-LD, FAQ schema, citation capsules) as ready-to-apply artifacts, and queues the one prose move for a one-click human approval. It alerts the moment something decays or a citation is lost, and it proves the before/after lift of everything it did. The owner watches all of it in a read-only glass-box console — the visible, trustable, 24/7 growth employee the slop-firewalled architecture was built to be.
