"""Doc store: versioned artifacts per module (developer + client)."""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


def _docs_root() -> Path:
    root = os.environ.get("DOC_OUTPUT_ROOT", "docs")
    p = Path(root)
    if not p.is_absolute():
        # Resolve relative to project root (doc-agent/) so it works regardless of cwd
        project_root = Path(__file__).resolve().parents[2]
        p = (project_root / root).resolve()
    else:
        p = p.resolve()
    return p


def _connection_docs_path(connection_id: str) -> Path:
    return _docs_root() / "connections" / connection_id


def _module_doc_path(connection_id: str, module_id: str, variant: str = "developer") -> Path:
    """variant: developer | client"""
    base = _connection_docs_path(connection_id) / "modules" / module_id
    base.mkdir(parents=True, exist_ok=True)
    return base / ("README.md" if variant == "developer" else "client.md")


def save_doc(
    connection_id: str,
    module_id: str,
    content: str,
    variant: str = "developer",
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    path = _module_doc_path(connection_id, module_id, variant)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    meta_path = path.with_suffix(".meta.json")
    meta = {
        "connection_id": connection_id,
        "module_id": module_id,
        "variant": variant,
        "updated_at": datetime.utcnow().isoformat(),
        **(metadata or {}),
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")


def load_doc(connection_id: str, module_id: str, variant: str = "developer") -> Optional[str]:
    path = _module_doc_path(connection_id, module_id, variant)
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def load_doc_metadata(connection_id: str, module_id: str, variant: str = "developer") -> Optional[Dict[str, Any]]:
    path = _module_doc_path(connection_id, module_id, variant).with_suffix(".meta.json")
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def list_module_docs(connection_id: str) -> List[Dict[str, Any]]:
    """List all module doc dirs for a connection."""
    base = _connection_docs_path(connection_id) / "modules"
    if not base.exists():
        return []
    result = []
    for d in base.iterdir():
        if d.is_dir():
            dev = d / "README.md"
            client = d / "client.md"
            result.append({
                "module_id": d.name,
                "has_developer": dev.exists(),
                "has_client": client.exists(),
            })
    return result
