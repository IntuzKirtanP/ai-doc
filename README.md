# AI Documentation Agent

Industrial-grade AI documentation agent that connects to Git repositories, generates per-module documentation, and incrementally updates docs when code changes. Supports MCP server (Cursor/IDE) and optional Web UI.

## Features

- **Repo connection:** GitHub, GitLab, Bitbucket, Azure DevOps via PAT
- **Module discovery:** Configurable globs, stable module IDs, dependency graph
- **Initial doc generation:** Per-module docs (developer + client-facing)
- **Incremental updates:** Change detection on push, reviewable suggestions
- **Validation:** Symbol checks, completeness, stale detection, scoring
- **MCP server:** Tools for connect, generate_docs, pending updates, apply/reject
- **Web UI:** Dashboard, doc browser, pending updates with diff view
- **Webhooks:** GitHub/GitLab/Bitbucket push → auto change detection

## Quick start

```bash
cd doc-agent
python3 -m venv venv
source venv/bin/activate   # or venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env       # set GIT_* and LLM API keys (e.g. OPENAI_API_KEY or OPENROUTER_API_KEY)
export PYTHONPATH=.
uvicorn backend.app.main:app --reload --port 8000
```

MCP server (stdio; ensure API is running on 8000 or set DOC_AGENT_API_URL):

```bash
PYTHONPATH=. python3 -m mcp_server.server
```

Web UI:

```bash
cd web_ui && npm install && npm run dev
```

Set `VITE_API_URL=http://127.0.0.1:8000` in `web_ui/.env` if the API is on another host.

### Start / stop both servers (Linux / macOS)

From the `doc-agent` directory:

```bash
chmod +x start-doc-agent.sh stop-doc-agent.sh
./start-doc-agent.sh   # backend (default port 8001) + web UI (5173)
./stop-doc-agent.sh    # stops both using saved PIDs
```

Override backend port: `DOC_AGENT_API_PORT=8000 ./start-doc-agent.sh`  
Logs: `.run/backend.log` and `.run/web.log`.

## Publishing to GitHub

The repo is configured with `origin` → `https://github.com/IntuzKirtanP/ai-doc.git` and default branch `main`.  
**Push from your machine** (this environment cannot authenticate to GitHub):

```bash
cd doc-agent
# Optional: set your name/email for commits (repo-local)
git config user.name "Your Name"
git config user.email "you@example.com"

git push -u origin main
```

**HTTPS:** GitHub will prompt for credentials. Use a [Personal Access Token](https://github.com/settings/tokens) as the password (not your account password).  
**SSH (recommended):** add a deploy key or your SSH key to GitHub, then:

```bash
git remote set-url origin git@github.com:IntuzKirtanP/ai-doc.git
git push -u origin main
```

If the remote already has commits (e.g. a README created on GitHub), integrate without force-push:

```bash
git fetch origin
git pull origin main --rebase   # or: git pull origin main --allow-unrelated-histories
git push -u origin main
```

## Repository layout

- `backend/` — FastAPI app, connections, scanner, generator, diff, validation, store, webhooks
- `mcp_server/` — MCP server and tool definitions
- `web_ui/` — React + Vite frontend
- `workspaces/` — Cloned repos (gitignored)
- `docs/` — Generated doc output

## License

MIT
