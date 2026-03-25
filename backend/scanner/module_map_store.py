"""Persist and load module map per connection. Output: list of module dicts."""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional


def _module_map_path(connection_id: str) -> Path:
    base = os.environ.get("DOC_AGENT_DATA", os.path.join(os.getcwd(), "data"))
    return Path(base) / "module_maps" / f"{connection_id}.json"


def save_module_map(connection_id: str, modules: List[Dict[str, Any]], dep_edges: Optional[Dict[str, List[str]]] = None) -> None:
    path = _module_map_path(connection_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"modules": modules, "dependency_edges": dep_edges or {}}
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_module_map(connection_id: str) -> tuple[List[Dict[str, Any]], Dict[str, List[str]]]:
    path = _module_map_path(connection_id)
    if not path.exists():
        return [], {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return (
        data.get("modules", []),
        data.get("dependency_edges", {}),
    )
