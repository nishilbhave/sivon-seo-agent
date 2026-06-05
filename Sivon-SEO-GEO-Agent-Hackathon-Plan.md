# Autonomous SEO/GEO Growth Agent — Hackathon Build Plan

> **Event:** Google for Startups AI Agents Challenge (Devpost)
> **Submission deadline:** June 11, 2026, 5:00 PM PT (extended)
> **Author / startup:** Nishil — Sivon HQ (sivonhq.com)
> **Region:** APAC
> **Chosen track:** Track 1 — Build (Net-New Agents)
> **Status:** 🟢 Committed to build for the hackathon. This doc is the build plan + strategy capture.
> **Date:** 2026-06-03

---

## 0. The one-liner

**An autonomous SEO/GEO growth agent that senses what's underperforming through Google's own data plane (Search Console, GA4, CrUX), decides the single highest-ROI content move, executes the safe actions itself (indexation, reporting), drafts the rest behind a human-approval gate, and reports measurable deltas — closing the SEO loop that founders never close.**

Built on **Gemini + Agent Development Kit (ADK) + Model Context Protocol (MCP)**, where MCP wraps Google's APIs as agent tools.

---

## 1. The strategic bet (read this first)

We are NOT submitting the internal Claude-skill version of this loop. That skill is the right tool for *our own* ops (it reads local keys, orchestrates the mature blog-* skill suite), but it can never be a product for our ICP and it can't be demoed to judges (it needs our private Google property).

We ARE building a **Gemini-native, OAuth-shaped version** that doubles as:
1. A hackathon submission (Track 1, Gemini/ADK/MCP — scores on the rubric).
2. A **prototype of the autonomous SEO/GEO engine** that re-homes into Sivon HQ afterward.

**Decision already made:** This engine is on the Sivon HQ roadmap regardless of whether we win. That's what makes the 8-day spend rational — the keeper parts (MCP Google tool layer + product validation + a polished demo asset) survive a loss. Only the ADK orchestration *shell* is likely throwaway, because Sivon HQ's backend already orchestrates agents.

### The positioning wedge: GEO/AEO, not "SEO"
- "SEO agent" = a knife fight with Ahrefs / Surfer / SEMrush, who sit on backlink + keyword **data moats** we cannot replicate.
- **GEO/AEO** (getting *cited* by ChatGPT, Perplexity, Google AI Overviews) = a newer category where *nobody has a data moat yet*. Winning is about content structure, citability, entity clarity, schema — pure reasoning/prompt work, exactly what an LLM agent is good at, and exactly what our `blog-geo` skill already does.
- **Honest caveat:** search demand for "AEO/GEO agent" *today* is small — emerging terminology. This is a bet on where the puck is going, not proven demand like the "seo agent" volume (720/mo) we screenshotted. We lead the product story with GEO/AEO; we still capture "SEO agent" search demand in marketing copy.

---

## 2. The hackathon, decoded

| Item | Detail |
|---|---|
| **Deadline** | June 11, 2026, 5:00 PM PT |
| **Track** | Track 1 — Build (Net-New Agents) |
| **Region** | APAC |
| **Prize pool** | $60k cash + $37.5k GCP credits |
| **Grand Prize** | $15k + $10k credits + Bay Area VIP + Addy Osmani coffee + Google social promo |
| **Best of Track** (x3) | $10k + $7.5k credits + VIP + promo |
| **Regional** (APAC, EMEA) | $5k + $2.5k credits + promo |
| **Required deliverables** | Code · Video · Architecture diagram · Testing access (link/demo/test build, with login if private) |
| **Judging** | Technical Implementation 30% · Business Case 30% · Innovation & Creativity 20% · Demo & Presentation 20% |
| **Contact** | dani@devpost.com |

**Pre-flight checks (do these TODAY):**
- [ ] Confirm we are **registered/accepted** ("limited spaces for Startups").
- [ ] Confirm region = **APAC** is selectable and correct.
- [ ] Decide the **demo property** for testing access (see §6).

---

## 3. How it maps to the judging criteria (with honest caveats)

### Technical Implementation (30%)
- ADK as the orchestration runtime; **Gemini** as the reasoning brain; **MCP** servers wrapping Google APIs (GSC, GA4, Indexing, PageSpeed) as tools.
- Multi-step reasoning: SENSE (parallel data pulls) → THINK (single highest-ROI decision) → ACT (tiered autonomy) → REPORT.
- **Tiered autonomy** is the technical sophistication signal: safe actions (Indexing API submit, reporting) execute fully autonomously; public content publish is gated. This resolves the "autonomous vs. responsible" tension instead of hiding it.

### Business Case (30%)
- The agent drives real business results for a **real startup** (Sivon HQ) — the hackathon's literal framing.
- Value: compounding organic + AI-citation traffic ⇒ falling CAC. We model this explicitly (see §8).
- **Honest caveat:** sivonhq.com is ~4 weeks old, so absolute traffic numbers are tiny. **Mitigation:** demo the loop's *reasoning + actions* on a property with real GSC history (e.g. an older Nishil property like maketocreate.com if available) so the "data moving" story has substance, and present the Sivon HQ case as the *productization* narrative.

### Innovation & Creativity (20%)
- The **closed measurement loop**: most agents "act" by generating text. Ours touches a real business outcome through Google's own measurement plane and proves causation in the report.
- The **restraint thesis**: we deliberately do NOT automate Reddit/HN/LinkedIn (platforms that punish automation) — we automate the on-site authority + measurement loop and *measure* it. **Risk:** a rubric-skimming judge may read "does less" as "less ambitious." **Mitigation:** in the video, frame restraint as a *design decision backed by platform reality*, and lead with the autonomous indexing + measurement actions so ambition is visible.

### Demo & Presentation (20%)
- Show **real data**: real striking-distance queries, a real URL going from "not indexed" → "indexed" via the Indexing API, a real weekly digest.
- **Caveat + mitigation:** see Business Case above — use a property with history for the "before/after" punch.

---

## 4. Architecture

```
                         ┌──────────────────────────────┐
                         │   ADK Orchestration Agent     │
                         │   (Gemini = reasoning brain)  │
                         │  SENSE → THINK → ACT → REPORT │
                         └───────────────┬──────────────┘
                                         │ MCP (tool calls)
        ┌────────────────────────────────┼────────────────────────────────┐
        ▼                ▼                ▼                ▼                ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│ MCP: Search  │ │ MCP: GA4     │ │ MCP: Indexing│ │ MCP: PageSpeed│ │ MCP: Publish │
│ Console      │ │ Data API     │ │ + URL Inspect│ │ / CrUX        │ │ (Dev.to)     │
│ (queries,    │ │ (sessions,   │ │ (submit URL, │ │ (Core Web     │ │ (canonical   │
│  positions)  │ │  conversions)│ │  index state)│ │  Vitals)      │ │  backlink)   │
└──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘
                                         │
                                         ▼
                         ┌──────────────────────────────┐
                         │  State Ledger (Firestore/JSON)│
                         │  every action + dedupe + dist │
                         │  history; feeds next REPORT    │
                         └──────────────────────────────┘
                                         │
                                         ▼
                         ┌──────────────────────────────┐
                         │  Human-Approval Gate (content)│
                         │  + Weekly Digest (REPORT)      │
                         └──────────────────────────────┘
```

### Components
| Component | What | Reusable in Sivon HQ later? |
|---|---|---|
| **ADK agent shell** | Orchestrates the loop; Gemini reasoning per phase | ❌ Likely throwaway (Sivon HQ has its own runner) |
| **MCP: Search Console** | Search Analytics (queries/positions/impressions/clicks) + URL Inspection | ✅ Keep |
| **MCP: GA4** | Organic sessions + conversions per page | ✅ Keep |
| **MCP: Indexing API** | Submit URL for indexation (the real autonomous ACT) | ✅ Keep |
| **MCP: PageSpeed/CrUX** | Core Web Vitals per page | ✅ Keep |
| **MCP: Dev.to publisher** | POST MDX with `canonical_url` (safe external distribution) | ✅ Keep |
| **State ledger** | Action history, dedupe, distribution log | ✅ Keep (port to Firestore) |
| **Human-approval gate** | Workflow step before public content publish | ✅ Keep (becomes UI workflow) |

### The loop logic
- **SENSE** (parallel reads): striking-distance queries (pos 11–20), decay watch (dropped >5 positions WoW), new queries this week, indexation gaps (published ≠ indexed), GA4 organic + conversions, CrUX failures.
- **THINK** (Gemini, single decision): pick the ONE highest-ROI move — resolve a cannibalization cluster, fill an impressions-with-no-post gap, refresh a decaying high-traffic page, or nudge a striking-distance post to page 1. Output a structured rationale grounded in the numbers.
- **ACT** (tiered autonomy):
  - **Auto (safe, no gate):** submit URL(s) to Indexing API; log to ledger; produce the report.
  - **Auto-draft → human gate (content):** Gemini drafts the refresh/new post; agent runs a quality self-check; **stops and shows the diff/draft** for approval; on approve → publish + Dev.to syndication with canonical backlink.
- **REPORT**: weekly digest — what moved, what the agent did autonomously, what's pending your approval, what needs manual distribution. Ledger tracks every action.

---

## 5. The credential model (the crux you identified)

The whole thing turns on credentials. Get this framing right in the video — it's a maturity signal.

- **Raw API keys cannot be shared** — true. That's why this is NOT a "paste your key" tool.
- **The correct model is OAuth-connect:** the user grants the app *scoped, revocable* delegated access to *their* Search Console / GA4. They never hand over a secret. The server runs the loop with their token. This is how every SEO SaaS integrates.
- **Implication:** a Claude skill structurally can't do per-user OAuth; a hosted backend can. The credential constraint is the argument *for* the hosted product — and the reason the hackathon build (server + MCP + OAuth) is the productizable shape, not the skill.

---

## 6. Demo & testing access (the awkward requirement)

The agent is tied to a real Google property, so "give judges a login" is non-trivial. Plan:

1. **Primary deliverable: a 3-minute video** showing the live loop running against a real property (with history) — real SENSE data, a real Indexing API submission, the human gate, the digest.
2. **Testing access options (pick one):**
   - A **read-only hosted demo** pinned to a sample/sandbox property the judges can trigger.
   - A **live OAuth connect** shown *in the video* (connect → loop runs → report), proving the per-customer model without exposing our tokens.
   - A short **Loom + repo + run instructions** if a hosted demo isn't ready in time.
3. **Demo property decision:** prefer a property with **real GSC history** for the before/after punch (e.g. an older Nishil property). Sivon HQ appears as the *productization* story, not the data showcase.

---

## 7. 8-day build plan (scoped like a sniper)

**Principle:** the feasible scope must still *act*, not just report. The minimum that "acts" = the Indexing API submission + Dev.to publish as real autonomous actions, plus Gemini-drafted content behind the gate. Do NOT try to port the full Claude blog-* suite — that's the throwaway trap.

### Phase 1 — Foundation (Days 1–2)
- [ ] Confirm hackathon registration + region.
- [ ] Stand up ADK project + Gemini wiring; "hello agent" runs.
- [ ] Decide demo property; get OAuth + service-account access to its GSC/GA4/Indexing.
- **Verify:** ADK agent makes one successful Gemini call and one tool call.

### Phase 2 — SENSE via MCP (Days 2–4)
- [ ] MCP server wrapping **Search Console** (Search Analytics + URL Inspection).
- [ ] MCP server wrapping **GA4** + **PageSpeed/CrUX**.
- [ ] Agent pulls the full SENSE payload in parallel; structured output.
- **Verify:** agent prints a real striking-distance + decay + indexation-gap report from live data.

### Phase 3 — THINK + REPORT (Days 4–5)
- [ ] Gemini THINK step: single highest-ROI decision with grounded rationale.
- [ ] State ledger (JSON for hackathon; note Firestore for Sivon HQ).
- [ ] Weekly digest generator (the REPORT artifact).
- **Verify:** end-to-end SENSE→THINK→REPORT produces a digest a human would act on.

### Phase 4 — ACT (Days 5–7)
- [ ] **Auto action:** Indexing API submit + ledger log (real, autonomous).
- [ ] **Gated action:** Gemini drafts a refresh/new post → quality self-check → human-approval gate → on approve, Dev.to publish with `canonical_url`.
- **Verify:** a URL actually moves toward "indexed"; a draft actually publishes to Dev.to after approval.

### Phase 5 — Package & submit (Days 7–8)
- [ ] Architecture diagram (clean version of §4).
- [ ] 3-min video (script in §9).
- [ ] Testing-access path live (§6).
- [ ] README + repo cleanup.
- [ ] Devpost form: Theme = **Build**, Region = **APAC**, attach all deliverables.
- **Verify:** a fresh person can follow the README + watch the video and understand + (ideally) trigger it.

> **Buffer reality:** 8 *calendar* days ≠ 8 *focused* days while running a live SaaS. If slipping, cut Phase 4's gated-content leg first (keep the Indexing API auto-action so it still "acts"), and lean the video on SENSE→THINK→REPORT + the real indexing action.

---

## 8. Business case model (for the submission)

Frame the value as a compounding loop, not a one-shot:
- **Input:** founder time = ~0 (agent runs weekly via schedule).
- **Mechanism:** each cycle resolves one ranking liability or captures one gap → incremental organic + AI-citation impressions.
- **Output:** organic/AI-referral traffic compounds → blended CAC falls as paid dependence drops.
- **Proof in the report:** every action is logged and tied to a measurable GSC/GA4 delta — the agent shows its own ROI.
- **Productization:** as a Sivon HQ engine, each customer connects their own Google property via OAuth; the same loop runs per-workspace. TAM = every SMB marketer told "do content marketing" who can't measure or sustain it.

---

## 9. Submission deliverables checklist

- [ ] **Code** — public repo, clean README, run instructions, ADK + MCP servers.
- [ ] **Architecture diagram** — polished §4.
- [ ] **Video (~3 min)** — script:
  1. The problem: founders are told "do SEO/GEO," nobody can measure or sustain it (15s).
  2. The agent: SENSE on real data — show striking-distance/decay/indexation gaps (45s).
  3. THINK: Gemini picks the one highest-ROI move, with rationale (30s).
  4. ACT: real Indexing API submission executes autonomously; content draft hits the human gate (45s).
  5. REPORT: weekly digest + ledger (20s).
  6. The credential/OAuth model + Sivon HQ productization + GEO/AEO wedge (25s).
- [ ] **Testing access** — hosted demo OR in-video OAuth flow + repo (§6).
- [ ] **Devpost form** — Theme: Build · Region: APAC · all attachments.

---

## 10. Risks & mitigations (from the pressure-test — keep honest)

| Risk | Severity | Mitigation |
|---|---|---|
| **Thin demo data** (4-week domain) undercuts "results moving" | High | Demo reasoning + actions on a property with real GSC history; present Sivon HQ as productization story |
| **Scope scissors** — feasible version too thin, full version infeasible | High | Tiered autonomy: real Indexing API action + Dev.to = genuine "acting"; don't port the Claude blog suite |
| **ADK learning curve** (recently upgraded, sparse docs) | Med | Front-load Phase 1; fall back to LangChain/CrewAI (allowed) only if ADK blocks |
| **"Autonomous" vs. human gate** reads as un-autonomous to skimmers | Med | Split ACT into auto-safe (indexing/report) + gated-content; lead with the autonomous actions |
| **Restraint reads as low ambition** | Med | Frame restraint as platform-reality-backed design decision in video |
| **Demo access friction** (tied to private property) | Med | Video-first + in-video OAuth flow; optional read-only sandbox |
| **Competition is real startups, not toys** | Med | Lean on the rare closed-measurement loop + real business; don't assume a weak field |
| **APAC competitiveness unknown** | Low | Treat regional prize as upside, not a plan |
| **Opportunity cost** (8 founder-days vs. GTM) | Med | Justified ONLY because the engine is on the roadmap anyway; keeper parts survive a loss |

---

## 11. After the hackathon

- **Re-home the keeper parts** (MCP Google tool layer, state ledger logic, OAuth model, human-gate workflow) into **Sivon HQ** as the **autonomous SEO/GEO engine** — per-workspace OAuth, Firestore state, UI, existing Gemini calls, existing publishing integrations.
- **Discard the ADK shell** — Sivon HQ already orchestrates agents (`single_agent_runner`, workflow system).
- **Keep the internal Claude `/seo-loop` skill** for our own sivonhq.com ops — it stays the smarter *brain* (mature blog-* suite) while the product wins on *delivery* (multi-tenant, scheduled, no-laptop, dashboards, OAuth).
- **Market the wedge:** "autonomous GEO/AEO agent" — early to an un-moated category, while still capturing "SEO agent" search demand in copy.

---

## 12. Open decisions

1. **Framework:** ADK (best rubric fit) vs. LangChain/CrewAI (allowed, possibly faster if ADK docs block). **Lean ADK**, fall back only if it stalls Phase 1.
2. **Demo property:** which property with real GSC history do we run the demo on?
3. **Testing access shape:** hosted read-only demo vs. in-video OAuth flow.
4. **Content ACT leg:** include Gemini-drafted-content-behind-gate in v1, or ship Indexing-API-only as the autonomous action and add content later?

---

## Related docs
- `docs/superpowers/specs/2026-06-01-seo-growth-loop-agent-design.md` — original internal-ops design (the Claude-skill version).
- `docs/sivonhq-seo-playbook.md` — Phase 7 (off-page) context.
- CLAUDE.md — Sivon HQ product positioning, ICP, design system.
