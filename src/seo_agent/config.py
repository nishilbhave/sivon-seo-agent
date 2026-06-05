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

# --- State ledger ----------------------------------------------------------
DATA_DIR = REPO_ROOT / "data"
LEDGER_PATH = DATA_DIR / "ledger.json"
