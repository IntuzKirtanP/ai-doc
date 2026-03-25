"""Persistence for connections. Single source of truth; idempotent operations."""

import json
import os
import uuid
from pathlib import Path
from typing import List, Optional

from backend.connections.models import Connection, Provider


def _default_path() -> Path:
    base = os.environ.get("DOC_AGENT_DATA", os.path.join(os.getcwd(), "data"))
    return Path(base) / "connections.json"


class ConnectionStore:
    """In-memory + JSON file store for connections. No plaintext tokens in logs."""

    def __init__(self, path: Optional[Path] = None):
        self._path = path or _default_path()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._connections: dict[str, Connection] = {}
        self._load()

    def _load(self) -> None:
        if self._path.exists():
            try:
                raw = json.loads(self._path.read_text())
                for c in raw.get("connections", []):
                    conn = Connection.model_validate(c)
                    self._connections[conn.id] = conn
            except Exception:
                pass

    def _save(self) -> None:
        data = {
            "connections": [c.model_dump(mode="json") for c in self._connections.values()]
        }
        self._path.write_text(json.dumps(data, indent=2))

    def add(self, provider: str, repo_url: str, branch: str = "main", token_ref: Optional[str] = None) -> Connection:
        connection_id = str(uuid.uuid4())
        conn = Connection(
            id=connection_id,
            provider=Provider(provider),
            repo_url=repo_url,
            branch=branch,
            token_ref=token_ref,
        )
        self._connections[connection_id] = conn
        self._save()
        return conn

    def get(self, connection_id: str) -> Optional[Connection]:
        return self._connections.get(connection_id)

    def list_all(self) -> List[Connection]:
        return list(self._connections.values())

    def update_sync(self, connection_id: str, commit_sha: str) -> None:
        from datetime import datetime
        conn = self._connections.get(connection_id)
        if conn:
            conn.last_sync_at = datetime.utcnow()
            conn.last_sync_commit = commit_sha
            self._save()


_store: Optional[ConnectionStore] = None


def get_connection_store(path: Optional[Path] = None) -> ConnectionStore:
    global _store
    if _store is None:
        _store = ConnectionStore(path=path)
    return _store
