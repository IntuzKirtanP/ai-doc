"""Generate developer and client docs for one module. Idempotent per module; citations included."""

from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.generator.llm import complete
from backend.generator.prompts import (
    CLIENT_SYSTEM,
    DEVELOPER_SYSTEM,
    client_user_prompt,
    developer_user_prompt,
)
from backend.store.doc_store import save_doc


def generate_module_docs(
    connection_id: str,
    module_id: str,
    module_path: str,
    language: str,
    content: str,
    dependency_context: str = "",
    model: Optional[str] = None,
    temperature: float = 0.2,
) -> Dict[str, str]:
    """
    Generate both developer and client Markdown for one module. Persists to doc store.
    Returns {"developer": "...", "client": "..."}.
    """
    file_path_placeholder = module_path
    dev_sys = DEVELOPER_SYSTEM.format(file_path=file_path_placeholder)
    client_sys = CLIENT_SYSTEM.format(file_path=file_path_placeholder)

    dev_content = complete(
        system_prompt=dev_sys,
        user_prompt=developer_user_prompt(module_path, language, content, dependency_context),
        model=model,
        temperature=temperature,
        max_tokens=4096,
    )
    client_content = complete(
        system_prompt=client_sys,
        user_prompt=client_user_prompt(module_path, language, content, dependency_context),
        model=model,
        temperature=temperature,
        max_tokens=2048,
    )

    save_doc(connection_id, module_id, dev_content, "developer", metadata={"source_path": module_path})
    save_doc(connection_id, module_id, client_content, "client", metadata={"source_path": module_path})

    return {"developer": dev_content, "client": client_content}


def generate_all_for_connection(
    connection_id: str,
    repo_path: Path,
    modules: List[Dict[str, Any]],
    dep_edges: Optional[Dict[str, List[str]]] = None,
    model: Optional[str] = None,
    temperature: float = 0.2,
) -> List[Dict[str, Any]]:
    """
    Process modules; read file content and generate docs. Returns list of {module_id, success, error?}.
    dep_edges: optional module_id -> list of import names from load_module_map.
    """
    repo_path = Path(repo_path)
    dep_edges = dep_edges or {}
    results = []
    for mod in modules:
        mid = mod.get("id")
        path = mod.get("path")
        lang = mod.get("language", "")
        if not path:
            results.append({"module_id": mid, "success": False, "error": "missing path"})
            continue
        full_path = repo_path / path
        if not full_path.exists():
            results.append({"module_id": mid, "success": False, "error": f"file not found: {path}"})
            continue
        try:
            content = full_path.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            results.append({"module_id": mid, "success": False, "error": str(e)})
            continue
        imports = dep_edges.get(mid, [])
        dep_context = ", ".join(imports) if isinstance(imports, list) else ""
        try:
            generate_module_docs(
                connection_id=connection_id,
                module_id=mid,
                module_path=path,
                language=lang,
                content=content,
                dependency_context=dep_context,
                model=model,
                temperature=temperature,
            )
            results.append({"module_id": mid, "success": True})
        except Exception as e:
            results.append({"module_id": mid, "success": False, "error": str(e)})
    return results
