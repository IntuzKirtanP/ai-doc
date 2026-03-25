"""Configurable globs and ignore patterns per language. Deterministic module IDs."""

import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Set

# Default globs per language (repo-relative)
DEFAULT_GLOBS: Dict[str, List[str]] = {
    "python": ["**/*.py"],
    "typescript": ["**/*.ts", "**/*.tsx"],
    "javascript": ["**/*.js", "**/*.jsx", "**/*.mjs", "**/*.cjs"],
    "java": ["**/*.java"],
    "go": ["**/*.go"],
    "php": ["**/*.php"],
    "csharp": ["**/*.cs"],
    "ruby": ["**/*.rb"],
}

# Ignore patterns (directories and names); applied to all
DEFAULT_IGNORES: List[str] = [
    "node_modules",
    "venv",
    ".venv",
    "env",
    "__pycache__",
    "dist",
    "build",
    ".git",
    "vendor",
    "tmp",
    "temp",
    ".next",
    ".nuxt",
    "target",
    "bin",
    "obj",
    "*.min.js",
    "*.min.css",
]


def module_id_from_path(repo_root: Path, file_path: Path, content_hash: Optional[str] = None) -> str:
    """Stable module ID: repo-relative path normalized + optional content hash."""
    try:
        rel = file_path.resolve().relative_to(repo_root.resolve())
    except ValueError:
        rel = file_path
    parts = rel.parts
    # Use path with slashes, no leading .
    path_str = "/".join(parts)
    base = hashlib.sha256(path_str.encode()).hexdigest()[:16]
    if content_hash:
        base = hashlib.sha256((path_str + content_hash).encode()).hexdigest()[:16]
    return f"{path_str.replace('/', '_').replace('.', '_')}_{base}"


def should_ignore(path: Path, extra_ignores: Optional[Set[str]] = None) -> bool:
    """True if path should be ignored (binary/generated/ignore list)."""
    ignores = set(DEFAULT_IGNORES) | (extra_ignores or set())
    parts = path.parts
    for part in parts:
        if part in ignores:
            return True
    name = path.name
    for ign in ignores:
        if ign.startswith("*") and name.endswith(ign[1:]):
            return True
        if name == ign:
            return True
    return False
