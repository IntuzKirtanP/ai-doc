"""Pending doc update suggestions: store, apply, reject. Traceability (commit, author, timestamp)."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.store.doc_store import save_doc


def _pending_root() -> Path:
    base = os.environ.get("DOC_AGENT_DATA", os.path.join(os.getcwd(), "data"))
    return Path(base) / "pending_updates"


def _pending_path(connection_id: str) -> Path:
    p = _pending_root() / f"{connection_id}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def load_pending(connection_id: str) -> List[Dict[str, Any]]:
    path = _pending_path(connection_id)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("updates", [])
    except Exception:
        return []


def save_pending(connection_id: str, updates: List[Dict[str, Any]]) -> None:
    path = _pending_path(connection_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"updates": updates}, indent=2), encoding="utf-8")


def add_pending(
    connection_id: str,
    module_id: str,
    variant: str,
    suggested_content: str,
    commit_sha: str,
    author: Optional[str] = None,
    message: Optional[str] = None,
) -> str:
    """Add a pending suggestion. Returns update_id."""
    import uuid
    updates = load_pending(connection_id)
    update_id = str(uuid.uuid4())
    updates.append({
        "id": update_id,
        "module_id": module_id,
        "variant": variant,
        "suggested_content": suggested_content,
        "commit_sha": commit_sha,
        "author": author,
        "message": message,
        "created_at": datetime.utcnow().isoformat(),
    })
    save_pending(connection_id, updates)
    return update_id


def get_pending_by_id(connection_id: str, update_id: str) -> Optional[Dict[str, Any]]:
    for u in load_pending(connection_id):
        if u.get("id") == update_id:
            return u
    return None


def apply_pending(connection_id: str, update_id: str) -> bool:
    """Apply suggestion to doc store; remove from pending. Returns True if found and applied."""
    updates = load_pending(connection_id)
    for i, u in enumerate(updates):
        if u.get("id") == update_id:
            save_doc(
                connection_id,
                u["module_id"],
                u["suggested_content"],
                u["variant"],
                metadata={
                    "applied_from": update_id,
                    "commit_sha": u.get("commit_sha"),
                    "applied_at": datetime.utcnow().isoformat(),
                },
            )
            updates.pop(i)
            save_pending(connection_id, updates)
            return True
    return False


def reject_pending(connection_id: str, update_id: str) -> bool:
    """Remove suggestion from pending. Returns True if found."""
    updates = load_pending(connection_id)
    for i, u in enumerate(updates):
        if u.get("id") == update_id:
            updates.pop(i)
            save_pending(connection_id, updates)
            return True
    return False
