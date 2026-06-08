"""Central configuration for the Sivon SEO/GEO growth agent.

Google API credentials (GSC / GA4 / Indexing / PageSpeed) are loaded by the
vendored ``google_api/google_auth.py`` from ``~/.config/claude-seo/`` — no
secrets live in this repo. Gemini auth comes from ``GOOGLE_API_KEY`` (.env).
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the repo root (one level above src/seo_agent).
REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(REPO_ROOT / ".env")

# --- Reasoning brain -------------------------------------------------------
MODEL = os.environ.get("SEO_AGENT_MODEL", "gemini-2.5-pro")

# --- GEO SENSE (AI citation detection) -------------------------------------
# Money prompts pulled from GSC top queries; each is checked against Google's AI
# answer surface (Gemini + Google Search grounding). Sampled for stability.
GEO_PROMPT_LIMIT = int(os.environ.get("GEO_PROMPT_LIMIT", "25"))
GEO_SAMPLES = int(os.environ.get("GEO_SAMPLES", "3"))
# Max prompts a single geo_check_citations MCP call will process — bounds one
# synchronous agent turn (each prompt = GEO_SAMPLES grounded calls) so it stays
# under the MCP stdio timeout. The full GEO_PROMPT_LIMIT set is for batch (cycle).
GEO_CHECK_MAX = int(os.environ.get("GEO_CHECK_MAX", "6"))
# Grounding is sampled GEO_SAMPLES× per prompt, so it uses a dedicated cheap,
# grounding-verified model rather than the (costlier) reasoning brain.
GEO_MODEL = os.environ.get("GEO_MODEL", "gemini-2.5-flash")

# --- Demo properties (both, per build decision) ----------------------------
# maketocreate.com carries the live before/after data story; sivonhq.com is the
# productization narrative. Strings are GSC property identifiers.
PROPERTY_DATA = "https://maketocreate.com/"   # URL-prefix property (siteOwner)
PROPERTY_PRODUCT = "sc-domain:sivonhq.com"     # domain property (siteOwner)
DEFAULT_PROPERTY = PROPERTY_DATA

# --- Vendored Google API layer / MCP servers -------------------------------
GOOGLE_API_DIR = Path(__file__).resolve().parent / "google_api"
MCP_SERVERS_DIR = Path(__file__).resolve().parent / "mcp_servers"
GSC_SERVER_PATH = MCP_SERVERS_DIR / "gsc_server.py"
GEO_SERVER_PATH = MCP_SERVERS_DIR / "geo_server.py"

# --- State ledger ----------------------------------------------------------
DATA_DIR = REPO_ROOT / "data"
LEDGER_PATH = DATA_DIR / "ledger.json"

# --- Structural ACT (autonomous citability artifacts) ----------------------
# How autonomous structural actions deliver their work. v1 default "artifact"
# writes copy-paste-ready files under data/artifacts/<cycle>/ (platform-agnostic,
# zero-risk). "github_pr" / "cms" are designed seams — selecting one raises
# NotImplementedError until built (operator-controlled config, fail loud).
ACTION_SURFACE = os.environ.get("ACTION_SURFACE", "artifact")
ARTIFACTS_DIR = DATA_DIR / "artifacts"
