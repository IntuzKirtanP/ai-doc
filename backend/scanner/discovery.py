"""Module discovery: file-level modules, groups, export symbols, dependency graph."""

import hashlib
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from backend.scanner.config import (
    DEFAULT_GLOBS,
    DEFAULT_IGNORES,
    module_id_from_path,
    should_ignore,
)


def _get_language(path: Path) -> Optional[str]:
    suffix = path.suffix.lower()
    mapping = {
        ".py": "python",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".js": "javascript",
        ".jsx": "javascript",
        ".mjs": "javascript",
        ".cjs": "javascript",
        ".java": "java",
        ".go": "go",
        ".php": "php",
        ".cs": "csharp",
        ".rb": "ruby",
    }
    return mapping.get(suffix)


def _export_symbols_python(content: str) -> List[str]:
    """Heuristic: def, class, async def at module level."""
    symbols = []
    for m in re.finditer(r"^\s*(async\s+)?def\s+(\w+)\s*\(", content, re.MULTILINE):
        symbols.append(m.group(2))
    for m in re.finditer(r"^\s*class\s+(\w+)\s*[:\(]", content, re.MULTILINE):
        symbols.append(m.group(1))
    return symbols


def _export_symbols_ts_js(content: str) -> List[str]:
    """Heuristic: export function/const/class, export default."""
    symbols = []
    for m in re.finditer(r"export\s+(?:function|const|let|var|class)\s+(\w+)", content):
        symbols.append(m.group(1))
    for m in re.finditer(r"export\s+default\s+(?:function\s+)?(\w+)?", content):
        if m.group(1):
            symbols.append(m.group(1))
    return symbols


def _export_symbols_java(content: str) -> List[str]:
    """Heuristic: public class, interface, enum, method signatures."""
    symbols = []
    for m in re.finditer(r"public\s+(?:static\s+)?(?:class|interface|enum)\s+(\w+)", content):
        symbols.append(m.group(1))
    return symbols


def _export_symbols_go(content: str) -> List[str]:
    """Heuristic: func (receiver )? Name."""
    symbols = []
    for m in re.finditer(r"func\s+(?:\([^)]+\)\s+)?(\w+)\s*\(", content):
        symbols.append(m.group(1))
    return symbols


def extract_export_symbols(path: Path, content: str, language: Optional[str]) -> List[str]:
    """Extract public/exported symbols from file content."""
    lang = language or _get_language(path)
    if lang == "python":
        return _export_symbols_python(content)
    if lang in ("typescript", "javascript"):
        return _export_symbols_ts_js(content)
    if lang == "java":
        return _export_symbols_java(content)
    if lang == "go":
        return _export_symbols_go(content)
    return []


def _imports_python(content: str) -> List[str]:
    """Import module names (top-level)."""
    imports = []
    for m in re.finditer(r"^\s*(?:from\s+(\S+)\s+import|import\s+(\S+))", content, re.MULTILINE):
        imports.append((m.group(1) or m.group(2) or "").split(".")[0])
    return [i for i in imports if i and not i.startswith("_")]


def _imports_ts_js(content: str) -> List[str]:
    """Import from 'path' or "path"."""
    imports = []
    for m in re.finditer(r"import\s+.*?\s+from\s+['\"]([^'\"]+)['\"]", content):
        imports.append(m.group(1))
    for m in re.finditer(r"require\s*\(\s*['\"]([^'\"]+)['\"]\s*\)", content):
        imports.append(m.group(1))
    return imports


def extract_imports(content: str, language: Optional[str]) -> List[str]:
    """Extract import targets for dependency graph."""
    if language == "python":
        return _imports_python(content)
    if language in ("typescript", "javascript"):
        return _imports_ts_js(content)
    return []


def discover_modules(
    repo_root: Path,
    globs: Optional[Dict[str, List[str]]] = None,
    extra_ignores: Optional[Set[str]] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, List[str]]]:
    """
    Discover modules: one per file (or export boundary). Returns (module_list, dependency_edges).
    dependency_edges: module_id -> list of imported module_ids (best-effort).
    """
    globs = globs or DEFAULT_GLOBS
    repo_root = Path(repo_root).resolve()
    if not repo_root.is_dir():
        return [], {}

    seen_paths: Set[Path] = set()
    modules: List[Dict[str, Any]] = []
    dep_edges: Dict[str, List[str]] = {}

    for lang, patterns in globs.items():
        for pattern in patterns:
            for path in repo_root.glob(pattern):
                if not path.is_file():
                    continue
                try:
                    rel = path.relative_to(repo_root)
                except ValueError:
                    continue
                if should_ignore(rel, extra_ignores):
                    continue
                if path in seen_paths:
                    continue
                seen_paths.add(path)

                try:
                    content = path.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    content = ""
                content_hash = hashlib.sha256(content.encode()).hexdigest()[:12]
                mid = module_id_from_path(repo_root, path, content_hash=None)  # stable by path first
                symbols = extract_export_symbols(path, content, lang)
                imports = extract_imports(content, lang)

                # Group = first directory under repo (e.g. src/auth -> auth)
                parts = rel.parts
                group = parts[0] if len(parts) > 1 else "root"

                modules.append({
                    "id": mid,
                    "path": str(rel),
                    "language": lang,
                    "group": group,
                    "files": [str(rel)],
                    "export_symbols": symbols,
                    "content_hash": content_hash,
                })
                dep_edges[mid] = imports  # store raw import names; resolve to module_id later if needed

    # Optional: resolve import names to module_ids by path (e.g. "./foo" -> same dir foo)
    # For now we keep raw names; dependency graph can be built from this.

    return modules, dep_edges
