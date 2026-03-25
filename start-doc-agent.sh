#!/usr/bin/env bash
# Start Doc Agent: FastAPI backend + Vite web UI.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
mkdir -p .run

# Backend port (override: export DOC_AGENT_API_PORT=8000)
BACKEND_PORT="${DOC_AGENT_API_PORT:-8001}"
WEB_PORT="${DOC_AGENT_WEB_PORT:-5173}"

if [[ ! -x "$SCRIPT_DIR/venv/bin/python" ]]; then
  echo "Error: venv not found. Run: python3 -m venv venv && ./venv/bin/pip install -r requirements.txt"
  exit 1
fi

if [[ -f "$SCRIPT_DIR/.run/backend.pid" ]] && kill -0 "$(cat "$SCRIPT_DIR/.run/backend.pid")" 2>/dev/null; then
  echo "Backend already running (PID $(cat "$SCRIPT_DIR/.run/backend.pid")). Use stop-doc-agent.sh first."
  exit 1
fi

if [[ -f "$SCRIPT_DIR/.run/web.pid" ]] && kill -0 "$(cat "$SCRIPT_DIR/.run/web.pid")" 2>/dev/null; then
  echo "Web UI already running (PID $(cat "$SCRIPT_DIR/.run/web.pid")). Use stop-doc-agent.sh first."
  exit 1
fi

export PYTHONPATH="$SCRIPT_DIR"

echo "Starting backend on port $BACKEND_PORT..."
nohup "$SCRIPT_DIR/venv/bin/python" -m uvicorn backend.app.main:app \
  --host 0.0.0.0 \
  --port "$BACKEND_PORT" \
  > "$SCRIPT_DIR/.run/backend.log" 2>&1 &
echo $! > "$SCRIPT_DIR/.run/backend.pid"

if [[ ! -d "$SCRIPT_DIR/web_ui/node_modules" ]]; then
  echo "Installing web_ui dependencies..."
  (cd "$SCRIPT_DIR/web_ui" && npm install)
fi

echo "Starting web UI on port $WEB_PORT..."
cd "$SCRIPT_DIR/web_ui"
nohup ./node_modules/.bin/vite --host 127.0.0.1 --port "$WEB_PORT" \
  > "$SCRIPT_DIR/.run/web.log" 2>&1 &
echo $! > "$SCRIPT_DIR/.run/web.pid"
cd "$SCRIPT_DIR"

sleep 1
if kill -0 "$(cat "$SCRIPT_DIR/.run/backend.pid")" 2>/dev/null; then
  echo "Backend OK (PID $(cat "$SCRIPT_DIR/.run/backend.pid")) — http://127.0.0.1:$BACKEND_PORT"
else
  echo "Backend may have failed; see .run/backend.log"
fi
if kill -0 "$(cat "$SCRIPT_DIR/.run/web.pid")" 2>/dev/null; then
  echo "Web UI OK (PID $(cat "$SCRIPT_DIR/.run/web.pid")) — http://127.0.0.1:$WEB_PORT"
else
  echo "Web UI may have failed; see .run/web.log"
fi
echo ""
echo "Set web_ui/.env: VITE_API_URL=http://127.0.0.1:$BACKEND_PORT (restart web if you change it)."
echo "Logs: $SCRIPT_DIR/.run/backend.log  $SCRIPT_DIR/.run/web.log"
