"""FastAPI application: connections API and future routes."""

import os
from pathlib import Path

# Load .env from project root (doc-agent/)
_path = Path(__file__).resolve().parents[2]
PROJECT_ROOT = _path
_env = _path / ".env"
if _env.exists():
    from dotenv import load_dotenv
    load_dotenv(_env)

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

from backend.app.schemas import ConnectionCreate, ConnectionResponse, SyncResponse
from backend.connections import get_connection_store, sync_connection
from backend.connections.models import Connection
from backend.connections.sync import get_workspace_path
from backend.scanner.discovery import discover_modules
from backend.scanner.module_map_store import load_module_map, save_module_map
from backend.generator.generate import generate_all_for_connection
from backend.store.doc_store import list_module_docs, load_doc
from backend.diff.pending_store import load_pending, apply_pending, reject_pending, get_pending_by_id
from backend.diff.updater import run_incremental_updates
from backend.validation.validator import validate_pending_update, score_doc
from backend.webhooks.github import handle_github_webhook


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    # Optional: close store / connections


app = FastAPI(
    title="Doc Agent API",
    description="AI documentation agent: repo connection, doc generation, incremental updates",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _to_response(c: Connection) -> ConnectionResponse:
    return ConnectionResponse(
        id=c.id,
        provider=c.provider,
        repo_url=c.repo_url,
        branch=c.branch,
        token_ref=c.token_ref,
        created_at=c.created_at,
        last_sync_at=c.last_sync_at,
        last_sync_commit=c.last_sync_commit,
    )


@app.post("/connections", response_model=ConnectionResponse)
async def create_connection(body: ConnectionCreate):
    """Register a repo connection. Token via token_ref (env var name)."""
    store = get_connection_store()
    conn = store.add(
        provider=body.provider,
        repo_url=body.repo_url,
        branch=body.branch,
        token_ref=body.token_ref,
    )
    return _to_response(conn)


@app.get("/connections", response_model=list[ConnectionResponse])
async def list_connections():
    """List all connected repositories."""
    store = get_connection_store()
    return [_to_response(c) for c in store.list_all()]


@app.get("/connections/{connection_id}", response_model=ConnectionResponse)
async def get_connection(connection_id: str):
    """Get a single connection by ID."""
    store = get_connection_store()
    conn = store.get(connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    return _to_response(conn)


@app.post("/connections/{connection_id}/sync", response_model=SyncResponse)
async def connection_sync(connection_id: str):
    """Clone or update the repo (idempotent). Returns commit SHA on success."""
    store = get_connection_store()
    conn = store.get(connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    workspace_root = PROJECT_ROOT / os.environ.get("DOC_WORKSPACE_ROOT", "workspaces")
    success, msg = sync_connection(
        conn,
        workspace_root=workspace_root,
    )
    if success:
        store.update_sync(connection_id, msg)
        return SyncResponse(success=True, message="Synced", commit_sha=msg)
    return SyncResponse(success=False, message=msg)


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/connections/{connection_id}/scan")
async def scan_connection(connection_id: str):
    """Run module discovery on cloned repo and persist module map."""
    store = get_connection_store()
    conn = store.get(connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    workspace_root = PROJECT_ROOT / os.environ.get("DOC_WORKSPACE_ROOT", "workspaces")
    repo_path = get_workspace_path(conn, workspace_root)
    if not repo_path.exists() or not (repo_path / ".git").exists():
        raise HTTPException(status_code=400, detail="Repo not cloned; run sync first")
    modules, dep_edges = discover_modules(repo_path)
    save_module_map(connection_id, modules, dep_edges)
    return {"success": True, "module_count": len(modules), "modules": modules}


@app.get("/connections/{connection_id}/modules")
async def get_connection_modules(connection_id: str):
    """Return persisted module map for connection (after scan)."""
    store = get_connection_store()
    if not store.get(connection_id):
        raise HTTPException(status_code=404, detail="Connection not found")
    modules, dep_edges = load_module_map(connection_id)
    return {"modules": modules, "dependency_edges": dep_edges}


@app.post("/connections/{connection_id}/generate-docs")
async def generate_docs(connection_id: str):
    """Generate docs for all scanned modules. Run scan first."""
    store = get_connection_store()
    conn = store.get(connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    modules, dep_edges = load_module_map(connection_id)
    if not modules:
        raise HTTPException(status_code=400, detail="No modules; run scan first")
    workspace_root = PROJECT_ROOT / os.environ.get("DOC_WORKSPACE_ROOT", "workspaces")
    repo_path = get_workspace_path(conn, workspace_root)
    if not repo_path.exists():
        raise HTTPException(status_code=400, detail="Repo not cloned; run sync first")
    results = generate_all_for_connection(connection_id, repo_path, modules, dep_edges=dep_edges)
    succeeded = sum(1 for r in results if r.get("success"))
    failed = len(results) - succeeded
    return {
        "success": True,
        "results": results,
        "succeeded": succeeded,
        "failed": failed,
        "total": len(results),
    }


@app.get("/connections/{connection_id}/docs")
async def list_docs(connection_id: str):
    """List generated doc modules for a connection."""
    store = get_connection_store()
    if not store.get(connection_id):
        raise HTTPException(status_code=404, detail="Connection not found")
    items = list_module_docs(connection_id)
    return {"docs": items}


@app.get("/connections/{connection_id}/docs/{module_id}")
async def get_doc(connection_id: str, module_id: str, variant: str = "developer"):
    """Get doc content for a module (developer or client variant)."""
    store = get_connection_store()
    if not store.get(connection_id):
        raise HTTPException(status_code=404, detail="Connection not found")
    content = load_doc(connection_id, module_id, variant)
    if content is None:
        raise HTTPException(status_code=404, detail="Doc not found")
    return {"content": content, "module_id": module_id, "variant": variant}


@app.get("/connections/{connection_id}/pending-updates")
async def get_pending_updates(connection_id: str):
    """List pending doc update suggestions (reviewable)."""
    store = get_connection_store()
    if not store.get(connection_id):
        raise HTTPException(status_code=404, detail="Connection not found")
    updates = load_pending(connection_id)
    return {"pending_updates": updates}


@app.post("/connections/{connection_id}/pending-updates/{update_id}/apply")
async def apply_doc_update(connection_id: str, update_id: str):
    """Apply a pending doc suggestion. Validation runs first; apply blocked if score below threshold."""
    store = get_connection_store()
    if not store.get(connection_id):
        raise HTTPException(status_code=404, detail="Connection not found")
    pending = get_pending_by_id(connection_id, update_id)
    if not pending:
        raise HTTPException(status_code=404, detail="Pending update not found")
    # Validate before apply
    result = validate_pending_update(
        pending["suggested_content"],
        pending["module_id"],
        pending["variant"],
    )
    if not result.get("passed"):
        raise HTTPException(
            status_code=400,
            detail=f"Validation failed: score {result.get('score', 0)} below threshold. Details: {result.get('details', [])}",
        )
    if not apply_pending(connection_id, update_id):
        raise HTTPException(status_code=404, detail="Pending update not found")
    return {"success": True, "message": "Applied", "validation_score": result.get("score")}


@app.post("/connections/{connection_id}/pending-updates/{update_id}/reject")
async def reject_doc_update(connection_id: str, update_id: str):
    """Reject a pending doc suggestion."""
    if not get_connection_store().get(connection_id):
        raise HTTPException(status_code=404, detail="Connection not found")
    if not reject_pending(connection_id, update_id):
        raise HTTPException(status_code=404, detail="Pending update not found")
    return {"success": True, "message": "Rejected"}


@app.post("/connections/{connection_id}/check-updates")
async def check_updates(
    connection_id: str,
    old_commit: Optional[str] = None,
    new_commit: Optional[str] = None,
):
    """Run change detection and create pending suggestions. If commits omitted, use last_sync_commit vs HEAD."""
    store = get_connection_store()
    conn = store.get(connection_id)
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    workspace_root = PROJECT_ROOT / os.environ.get("DOC_WORKSPACE_ROOT", "workspaces")
    repo_path = get_workspace_path(conn, workspace_root)
    if not repo_path.exists() or not (repo_path / ".git").exists():
        raise HTTPException(status_code=400, detail="Repo not cloned")
    old = old_commit or conn.last_sync_commit or "HEAD~1"
    new = new_commit or "HEAD"
    import subprocess
    try:
        r = subprocess.run(["git", "rev-parse", new], cwd=repo_path, capture_output=True, text=True, timeout=5)
        if r.returncode != 0:
            new = "HEAD"
    except Exception:
        pass
    result = run_incremental_updates(connection_id, repo_path, old, new)
    return {"success": True, **result}


@app.post("/webhooks/github")
async def webhook_github(request: Request, background_tasks: BackgroundTasks):
    """GitHub push webhook. Verify signature; enqueue check-updates. Return 200 quickly."""
    return await handle_github_webhook(request, background_tasks)
