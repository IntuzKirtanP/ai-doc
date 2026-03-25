"""Incremental doc updater: modified modules get AI suggestion (previous doc + diff); new/deleted handled."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.diff.changes import get_changed_paths, get_unified_diff
from backend.diff.pending_store import add_pending, load_pending
from backend.scanner.module_map_store import load_module_map
from backend.store.doc_store import load_doc
from backend.generator.llm import complete


INCREMENTAL_SYSTEM = """You are a documentation updater. Given the previous documentation and a unified diff of the code change, update ONLY the sections that are affected by the diff. Leave all other sections unchanged.

Output the complete updated Markdown (full document). Use the same section headers as the original. Do not add new sections unless the code change clearly requires it. Be precise: only change what the diff implies."""


def suggest_doc_update(
    connection_id: str,
    module_id: str,
    variant: str,
    previous_content: str,
    unified_diff: str,
    model: Optional[str] = None,
    temperature: float = 0.1,
) -> str:
    """Generate suggested doc content from previous doc + code diff. Does not save."""
    user = f"""Previous documentation:

{previous_content}

Unified diff of code change:

```
{unified_diff}
```

Output the full updated Markdown document."""
    return complete(
        system_prompt=INCREMENTAL_SYSTEM,
        user_prompt=user,
        model=model,
        temperature=temperature,
        max_tokens=4096,
    )


def run_incremental_updates(
    connection_id: str,
    repo_path: Path,
    old_commit: str,
    new_commit: str,
    author: Optional[str] = None,
    message: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Detect changed paths, map to modules, for modified modules create pending suggestions.
    Returns {modified: [...], added: [...], pending_count: n}.
    """
    repo_path = Path(repo_path)
    changed_paths = get_changed_paths(repo_path, old_commit, new_commit)
    modules, _ = load_module_map(connection_id)
    path_to_module = {m.get("path", "").replace("\\", "/"): m for m in modules}
    modified_included: List[str] = []
    added_paths: List[str] = []
    for p in changed_paths:
        pnorm = p.replace("\\", "/")
        if pnorm in path_to_module:
            mod = path_to_module[pnorm]
            mid = mod.get("id")
            for variant in ("developer", "client"):
                current = load_doc(connection_id, mid, variant)
                if not current:
                    continue
                diff_text = get_unified_diff(repo_path, old_commit, new_commit, p)
                if not diff_text.strip():
                    continue
                suggested = suggest_doc_update(connection_id, mid, variant, current, diff_text)
                add_pending(connection_id, mid, variant, suggested, new_commit, author=author, message=message)
                modified_included.append(mid)
        else:
            added_paths.append(p)
    pending = load_pending(connection_id)
    return {
        "modified_module_ids": list(set(modified_included)),
        "added_paths": added_paths,
        "pending_count": len(pending),
    }
