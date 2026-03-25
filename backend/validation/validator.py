"""Validation: fact checks, completeness, stale detection, scoring. Run before marking doc approved."""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


REQUIRED_SECTIONS_DEV = ["Purpose", "Public API", "Dependencies", "Usage examples", "Notes"]
REQUIRED_SECTIONS_CLIENT = ["What this does", "Why it matters", "How it fits in", "What you need to know"]


def _section_headers(md: str) -> Set[str]:
    """Extract ## Section names from markdown."""
    return set(m.group(1).strip() for m in re.finditer(r"^##\s+(.+)$", md, re.MULTILINE))


def _code_blocks(md: str) -> List[str]:
    """Extract content of ```...``` blocks."""
    return re.findall(r"```(?:\w+)?\s*\n(.*?)```", md, re.DOTALL)


def check_completeness(content: str, variant: str = "developer") -> Tuple[bool, List[str]]:
    """Required sections present and non-empty. Returns (ok, missing_or_empty)."""
    sections = REQUIRED_SECTIONS_DEV if variant == "developer" else REQUIRED_SECTIONS_CLIENT
    found = _section_headers(content)
    missing = []
    for s in sections:
        # Allow "Notes / Caveats" to satisfy "Notes"
        found_match = s in found or (s == "Notes" and any("Notes" in h for h in found))
        if not found_match:
            missing.append(f"Missing section: {s}")
        else:
            # Check non-empty: content between this ## and next ##
            pat = rf"##\s+{re.escape(s)}[\s\S]*?\n(.*?)(?=^##\s|\Z)"
            m = re.search(pat, content, re.DOTALL | re.MULTILINE)
            if not m:
                for h in found:
                    if s in h:
                        pat = rf"##\s+{re.escape(h)}\s*\n(.*?)(?=^##\s|\Z)"
                        m = re.search(pat, content, re.DOTALL | re.MULTILINE)
                        break
            if m and not (m.group(1) or "").strip():
                missing.append(f"Empty section: {s}")
    return len(missing) == 0, missing


def check_symbols_exist(content: str, symbols: List[str]) -> Tuple[bool, List[str]]:
    """Check that each symbol is mentioned in content (heuristic: symbol appears in doc)."""
    not_found = [s for s in symbols if s and s not in content]
    return len(not_found) == 0, not_found


def check_stale(doc_updated_at: Optional[str], file_modified_at: Optional[str]) -> bool:
    """True if doc is stale (doc older than file). Both in ISO format or comparable."""
    if not doc_updated_at or not file_modified_at:
        return False
    try:
        from datetime import datetime
        d = datetime.fromisoformat(doc_updated_at.replace("Z", "+00:00"))
        f = datetime.fromisoformat(file_modified_at.replace("Z", "+00:00"))
        return d < f
    except Exception:
        return False


def score_doc(
    content: str,
    variant: str,
    expected_symbols: Optional[List[str]] = None,
    doc_updated_at: Optional[str] = None,
    file_modified_at: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Per-doc score 0–100. Returns {score, passed, details}.
    passed = False if below threshold (configurable, default 80).
    """
    details = []
    score = 100
    # Completeness: 40 points
    ok, missing = check_completeness(content, variant)
    if not ok:
        score -= 40
        details.append({"check": "completeness", "missing": missing})
    # Symbols: 30 points (if provided)
    if expected_symbols:
        ok, not_found = check_symbols_exist(content, expected_symbols)
        if not ok:
            score -= 30
            details.append({"check": "symbols", "not_found": not_found})
    # Stale: 30 points
    if doc_updated_at and file_modified_at and check_stale(doc_updated_at, file_modified_at):
        score -= 30
        details.append({"check": "stale", "message": "Doc older than file"})
    score = max(0, score)
    threshold = int(__import__("os").environ.get("DOC_APPLY_THRESHOLD", "80"))
    return {
        "score": score,
        "passed": score >= threshold,
        "details": details,
    }


def validate_pending_update(
    suggested_content: str,
    module_id: str,
    variant: str,
    expected_symbols: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Validate a pending suggestion. Returns score result; block apply if not passed."""
    return score_doc(suggested_content, variant, expected_symbols=expected_symbols)
