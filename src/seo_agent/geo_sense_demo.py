"""GEO-SENSE demo: detect whether the brand is cited on the AI answer surface.

Exercises the GEO library end-to-end against the demo data property: pull money
prompts from real GSC demand, then for each run a sampled Gemini-grounded check
and report brand-cited verdict + the competitors cited instead.

Direct library call (no LlmAgent) so the smoke test stays fast and cheap. Uses a
small prompt subset / sample count; production uses config.GEO_PROMPT_LIMIT /
config.GEO_SAMPLES.

    python -m seo_agent.geo_sense_demo
"""

from __future__ import annotations

import json
import sys

from . import config
from .google_api import geo_sense

# Keep the smoke test cheap: a few prompts, two samples each.
DEMO_PROMPTS = 3
DEMO_SAMPLES = 2


def main() -> int:
    prop = config.PROPERTY_DATA
    brand = geo_sense._property_host(prop)
    print("=== GEO SENSE DEMO ===")
    print(f"property: {prop}  (brand host: {brand})")
    print(f"engine:   gemini_grounding via {config.GEO_MODEL} "
          f"(honest proxy for Google's AI answer surface)\n")

    prompts = geo_sense.money_prompts(prop, limit=DEMO_PROMPTS)
    if not prompts:
        print("🔴 RED — no money prompts from GSC (cannot run the citation check).")
        return 1
    print(f"money prompts ({len(prompts)}): {prompts}\n")

    checks = []
    for q in prompts:
        cc = geo_sense.check_citation(q, brand_domain=brand, samples=DEMO_SAMPLES,
                                      model=config.GEO_MODEL)
        checks.append(cc)
        comp = ", ".join(cc.competitors_cited[:4]) or "—"
        print(f"  • {q!r}")
        print(f"      brand_cited={cc.brand_cited}  brand_url={cc.brand_url}")
        print(f"      samples={cc.samples}  sources={len(cc.cited_sources)}  "
              f"competitors: {comp}")

    print("\n=== FIRST CITATION CHECK (json) ===")
    print(json.dumps(checks[0].model_dump(), indent=2))

    # Green = we produced real CitationCheck rows and grounding actually returned
    # sources for at least one prompt (brand_cited may legitimately be False).
    any_sources = any(c.cited_sources for c in checks)
    all_completed = all(c.samples > 0 for c in checks)
    cited = sum(1 for c in checks if c.brand_cited)

    print("\n=== VERDICT ===")
    print(f"  prompts checked:   {len(checks)}")
    print(f"  grounded samples:  {'OK' if all_completed else 'FAIL'} "
          f"(every prompt got >=1 sample)")
    print(f"  cited sources seen: {'OK' if any_sources else 'none'}")
    print(f"  brand cited:        {cited}/{len(checks)} prompts")
    ok = bool(checks) and any_sources and all_completed
    print(f"  GEO SENSE end-to-end: {'🟢 GREEN' if ok else '🔴 RED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
