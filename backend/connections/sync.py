"""Clone or update repo. Idempotent sync with rate limiting and timeouts."""

import os
import re
import subprocess
import time
from pathlib import Path
from typing import Optional, Tuple

from backend.connections.models import Connection

# Rate limit: min seconds between clone/fetch per connection (optional)
SYNC_RATE_LIMIT_SEC = 1.0
_last_sync_time: dict[str, float] = {}


def _repo_slug(repo_url: str) -> str:
    """e.g. https://github.com/org/repo.git -> org-repo"""
    s = repo_url.rstrip("/").rstrip(".git")
    parts = s.split("/")
    if len(parts) >= 2:
        return re.sub(r"[^a-zA-Z0-9_-]", "-", "-".join(parts[-2:]))
    return re.sub(r"[^a-zA-Z0-9_-]", "-", s.split("/")[-1] or "repo")


def _env_with_token(connection: Connection) -> dict:
    """Build env with token from token_ref (env var). Never log token."""
    env = os.environ.copy()
    if connection.token_ref:
        token = os.environ.get(connection.token_ref)
        if token and "github" in connection.provider.lower():
            env["GIT_ASKPASS"] = "echo"
            # Use URL with token for HTTPS
            if "https://" in connection.repo_url and "@" not in connection.repo_url:
                # Insert token into URL (simplified; production may use credential helper)
                env["DOC_AGENT_GIT_URL"] = connection.repo_url.replace(
                    "https://", f"https://x-access-token:{token}@"
                )
    return env


def _clone_url(connection: Connection) -> str:
    """Resolve clone URL (with token if set)."""
    if connection.token_ref:
        token = os.environ.get(connection.token_ref)
        if token and connection.repo_url.startswith("https://"):
            return connection.repo_url.replace(
                "https://", f"https://x-access-token:{token}@"
            )
    return connection.repo_url


def sync_connection(
    connection: Connection,
    workspace_root: Optional[Path] = None,
    depth: Optional[int] = None,
    timeout_sec: Optional[int] = None,
) -> Tuple[bool, str]:
    """
    Clone or fetch repo. Returns (success, message_or_commit_sha).
    Idempotent: existing clone is updated with fetch.
    """
    global _last_sync_time
    now = time.time()
    if now - _last_sync_time.get(connection.id, 0) < SYNC_RATE_LIMIT_SEC:
        time.sleep(SYNC_RATE_LIMIT_SEC - (now - _last_sync_time[connection.id]))
    _last_sync_time[connection.id] = time.time()

    root = Path(workspace_root or os.environ.get("DOC_WORKSPACE_ROOT", "workspaces"))
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    work_dir = root / connection.id / _repo_slug(connection.repo_url)
    depth = depth or int(os.environ.get("GIT_CLONE_DEPTH", "100"))
    timeout = timeout_sec or int(os.environ.get("GIT_DEFAULT_TIMEOUT", "60"))

    url = _clone_url(connection)

    if work_dir.exists() and (work_dir / ".git").exists():
        try:
            result = subprocess.run(
                ["git", "fetch", "--depth", str(depth), "origin", connection.branch],
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=timeout,
                env=_env_with_token(connection),
            )
            if result.returncode != 0:
                return False, result.stderr or result.stdout or "fetch failed"
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=5,
            )
            commit = (result.stdout or "").strip() if result.returncode == 0 else ""
            return True, commit or "unknown"
        except subprocess.TimeoutExpired:
            return False, "sync timeout"
        except Exception as e:
            return False, str(e)

    work_dir.mkdir(parents=True, exist_ok=True)
    try:
        cmd = [
            "git", "clone", "--branch", connection.branch,
            "--depth", str(depth), url, str(work_dir)
        ]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=_env_with_token(connection),
        )
        if result.returncode != 0:
            return False, result.stderr or result.stdout or "clone failed"
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=work_dir,
            capture_output=True,
            text=True,
            timeout=5,
        )
        commit = (result.stdout or "").strip() if result.returncode == 0 else ""
        return True, commit or "unknown"
    except subprocess.TimeoutExpired:
        return False, "clone timeout"
    except Exception as e:
        return False, str(e)


def get_workspace_path(connection: Connection, workspace_root: Optional[Path] = None) -> Path:
    """Return the path where the repo is (or will be) cloned."""
    root = Path(workspace_root or os.environ.get("DOC_WORKSPACE_ROOT", "workspaces"))
    return root.resolve() / connection.id / _repo_slug(connection.repo_url)
