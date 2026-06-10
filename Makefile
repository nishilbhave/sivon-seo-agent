# Sivon — dev runbook.
# `make dev` runs the read-only API (:8000) and the dashboard (:3000) together;
# Ctrl+C stops both. Other targets run pieces on their own.

VENV     := .venv/bin
PY       := $(VENV)/python
API_PORT := 8000
WEB_PORT := 3000

.DEFAULT_GOAL := help
.PHONY: help dev api web install agent cycle dry-run spike clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

dev: ## Run API (:8000) + dashboard (:3000) together; Ctrl+C stops both
	@echo "▶ API  http://localhost:$(API_PORT)   ▶ Web  http://localhost:$(WEB_PORT)"
	@trap 'kill 0' EXIT INT TERM; \
		$(MAKE) --no-print-directory api & \
		$(MAKE) --no-print-directory web & \
		wait

api: ## Run the read-only FastAPI backend (uvicorn, auto-reload)
	$(PY) -m uvicorn api.main:app --reload --port $(API_PORT)

web: ## Run the Next.js dashboard (dev server)
	cd web && npm run dev -- -p $(WEB_PORT)

install: ## One-time setup: venv + editable install (with web extra) + npm deps
	uv venv --python 3.12 .venv
	uv pip install --python .venv -e ".[web]"
	cd web && npm install
	@test -f .env || cp .env.example .env

agent cycle: ## Run the full agent loop for real (incl. sitemap resubmit)
	$(PY) -m seo_agent.cycle

dry-run: ## Run the full agent loop with no writes
	$(PY) -m seo_agent.cycle --dry-run

spike: ## Smoke test the Gemini + ADK + MCP stack
	$(PY) -m seo_agent.spike

clean: ## Remove build/cache artifacts (keeps data/ and .venv)
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf web/.next
