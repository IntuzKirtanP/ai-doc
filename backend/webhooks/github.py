"""GitHub webhook: push event -> resolve connection, run change detection, enqueue updates. Return 200 quickly."""

import hashlib
import hmac
import json
import os
from typing import Optional

from fastapi import Request, HTTPException, BackgroundTasks


def _verify_signature(payload: bytes, signature: Optional[str], secret: str) -> bool:
    if not secret or not signature:
        return False
    expected = "sha256=" + hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)


async def _run_check_updates(connection_id: str, old_commit: str, new_commit: str) -> None:
    """Background: run change detection and create pending updates."""
    import asyncio
    from pathlib import Path
    import os
    from backend.connections import get_connection_store
    from backend.connections.sync import get_workspace_path
    from backend.diff.updater import run_incremental_updates
    store = get_connection_store()
    conn = store.get(connection_id)
    if not conn:
        return
    project_root = Path(__file__).resolve().parents[2]
    workspace_root = project_root / os.environ.get("DOC_WORKSPACE_ROOT", "workspaces")
    repo_path = get_workspace_path(conn, workspace_root)
    if repo_path.exists() and (repo_path / ".git").exists():
        await asyncio.to_thread(run_incremental_updates, connection_id, repo_path, old_commit, new_commit)


async def handle_github_webhook(request: Request, background_tasks: BackgroundTasks):
    """POST /webhooks/github. Verify signature, parse push, find connection by repo URL, enqueue check-updates."""
    payload = await request.body()
    sig = request.headers.get("X-Hub-Signature-256")
    secret = os.environ.get("GITHUB_WEBHOOK_SECRET", "")
    if secret and not _verify_signature(payload, sig, secret):
        raise HTTPException(status_code=401, detail="Invalid signature")
    try:
        data = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    if data.get("zen"):
        return {"ok": True}  # Ping
    if data.get("ref") is None:
        return {"ok": True}
    ref = data["ref"]
    if not ref.startswith("refs/heads/"):
        return {"ok": True}
    branch = ref.replace("refs/heads/", "")
    repo = data.get("repository", {})
    repo_url = repo.get("clone_url") or repo.get("html_url", "").replace("https://github.com/", "https://github.com/").replace(".git", "") + ".git"
    if not repo_url:
        return {"ok": True}
    before = data.get("before", "HEAD~1")
    after = data.get("after", "HEAD")
    if before == "0" * 40:
        before = "HEAD~1"

    # Resolve connection by repo_url and branch (call API or use store)
    from backend.connections import get_connection_store
    store = get_connection_store()
    conn = None
    for c in store.list_all():
        if (repo_url in c.repo_url or c.repo_url in repo_url) and c.branch == branch:
            conn = c
            break
    if not conn:
        return {"ok": True, "message": "No matching connection"}
    background_tasks.add_task(_run_check_updates, conn.id, before, after)
    return {"ok": True, "connection_id": conn.id}
