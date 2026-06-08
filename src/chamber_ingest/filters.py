from __future__ import annotations

import re
from typing import Any

# Google Places types (and close variants) for houses of worship / religious venues.
RELIGIOUS_PLACE_TYPES = frozenset(
    {
        "church",
        "hindu_temple",
        "mosque",
        "synagogue",
        "place_of_worship",
    }
)

# When Google labels an org as nonprofit / charity-style (common 501(c)(3) proxy).
NONPROFIT_PLACE_TYPES = frozenset(
    {
        "non_profit_organization",
        "nonprofit_organization",
    }
)

_501C3_PATTERNS = [
    re.compile(r"501\s*\(\s*c\s*\)\s*\(\s*3\s*\)", re.IGNORECASE),
    re.compile(r"501\s*\(\s*c\s*\)\s*3", re.IGNORECASE),
    re.compile(r"501c\s*3\b", re.IGNORECASE),
    re.compile(r"501\s*c\s*3\b", re.IGNORECASE),
]


def _place_type_tokens(record: dict[str, Any]) -> set[str]:
    primary = str(record.get("primary_category", "") or "").strip().lower()
    secondary = str(record.get("secondary_categories", "") or "").lower()
    tokens: set[str] = set()
    if primary:
        tokens.add(primary)
    for part in secondary.split(","):
        t = part.strip().lower()
        if t:
            tokens.add(t)
    return tokens


def _combined_text(record: dict[str, Any]) -> str:
    parts = [
        record.get("business_name", ""),
        record.get("description", ""),
        record.get("notes", ""),
    ]
    return " ".join(str(p) for p in parts if p)


def should_exclude_business(record: dict[str, Any]) -> bool:
    """
    True if the row looks like a church/religious venue or a 501(c)(3)-style nonprofit.
    Heuristic only: Google does not expose IRS status.
    """
    types_ = _place_type_tokens(record)
    if types_ & RELIGIOUS_PLACE_TYPES:
        return True
    if types_ & NONPROFIT_PLACE_TYPES:
        return True

    blob = _combined_text(record)
    for pat in _501C3_PATTERNS:
        if pat.search(blob):
            return True

    b = blob.lower()
    if "tax-exempt" in b or "tax exempt" in b:
        if "501" in b or "nonprofit" in b or "non-profit" in b or "charit" in b:
            return True

    return False


def filter_excluded_businesses(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    """Drop excluded rows; returns (kept, excluded_count)."""
    kept: list[dict[str, Any]] = []
    excluded = 0
    for r in records:
        if should_exclude_business(r):
            excluded += 1
        else:
            kept.append(r)
    return kept, excluded
