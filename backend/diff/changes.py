"""Change detection: git diff old_commit..new_commit, map paths to module IDs."""

import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from backend.scanner.module_map_store import load_module_map


def get_changed_paths(repo_path: Path, old_commit: str, new_commit: str) -> List[str]:
    """Return list of repo-relative paths that changed between old and new commit."""
    repo_path = Path(repo_path)
    if not (repo_path / ".git").exists():
        return []
    try:
        r = subprocess.run(
            ["git", "diff", "--name-only", old_commit, new_commit],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if r.returncode != 0:
            return []
        return [p.strip() for p in (r.stdout or "").splitlines() if p.strip()]
    except Exception:
        return []


def get_unified_diff(repo_path: Path, old_commit: str, new_commit: str, path: Optional[str] = None) -> str:
    """Return unified diff for path (or full diff if path is None)."""
    repo_path = Path(repo_path)
    args = ["git", "diff", old_commit, new_commit]
    if path:
        args.append("--")
        args.append(path)
    try:
        r = subprocess.run(
            args,
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return r.stdout or "" if r.returncode == 0 else ""
    except Exception:
        return ""


def path_to_module_id(path: str, modules: List[Dict[str, Any]]) -> Optional[str]:
    """Map a repo-relative path to module id from module map. Normalize path separators."""
    path_norm = path.replace("\\", "/")
    for m in modules:
        if m.get("path", "").replace("\\", "/") == path_norm:
            return m.get("id")
    return None


def classify_changes(
    connection_id: str,
    changed_paths: List[str],
) -> Tuple[Dict[str, str], List[str], List[str]]:
    """
    Classify changed paths into modified, added, deleted (by module id).
    Returns (modified_path_to_id, added_ids, deleted_ids).
    modified_path_to_id: path -> module_id for modules that exist in map.
    added_ids: paths that are in changed_paths but not in current module map (new files).
    deleted_ids: module ids whose path is no longer in repo (we don't have repo state here; caller can pass deleted paths).
    For simplicity: added = path not in any module path; modified = path in module map; deleted = not computed here (use separate pass).
    """
    modules, _ = load_module_map(connection_id)
    path_to_id = {m.get("path", "").replace("\\", "/"): m.get("id") for m in modules if m.get("path")}
    modified: Dict[str, str] = {}
    added: List[str] = []
    for p in changed_paths:
        pnorm = p.replace("\\", "/")
        mid = path_to_id.get(pnorm)
        if mid:
            modified[p] = mid
        else:
            added.append(p)
    deleted: List[str] = []  # Would need list of all previous paths vs current; skip for now
    return modified, added, deleted
