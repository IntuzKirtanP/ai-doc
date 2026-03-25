#!/usr/bin/env bash
# Stop Doc Agent: backend + web UI (PIDs from .run/*.pid).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_DIR="$SCRIPT_DIR/.run"

stop_one() {
  local name="$1"
  local pidfile="$RUN_DIR/${name}.pid"
  if [[ ! -f "$pidfile" ]]; then
    echo "No PID file for $name ($pidfile); skipping."
    return 0
  fi
  local pid
  pid="$(cat "$pidfile")"
  if [[ -z "$pid" ]]; then
    rm -f "$pidfile"
    return 0
  fi
  if kill -0 "$pid" 2>/dev/null; then
    echo "Stopping $name (PID $pid)..."
    kill "$pid" 2>/dev/null || true
    for _ in {1..30}; do
      if ! kill -0 "$pid" 2>/dev/null; then
        break
      fi
      sleep 0.2
    done
    if kill -0 "$pid" 2>/dev/null; then
      echo "Force killing $name (PID $pid)..."
      kill -9 "$pid" 2>/dev/null || true
    fi
  else
    echo "$name PID $pid not running; removing stale pid file."
  fi
  rm -f "$pidfile"
}

mkdir -p "$RUN_DIR"
stop_one "backend"
stop_one "web"
echo "Done."
