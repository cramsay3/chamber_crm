from __future__ import annotations

import hashlib
import re
from typing import Any
from urllib.parse import urlparse

import pandas as pd

from chamber_ingest.schema import CANONICAL_COLUMNS, utc_now_iso


NON_DIGIT_RE = re.compile(r"\D+")
MULTISPACE_RE = re.compile(r"\s+")



def normalize_phone(phone: str) -> str:
    digits = NON_DIGIT_RE.sub("", phone or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    return digits



def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    text = MULTISPACE_RE.sub(" ", text)
    return text



def normalize_name(value: str) -> str:
    text = normalize_text(value).lower()
    text = re.sub(r"[^a-z0-9]+", "", text)
    return text



def normalize_website(value: str) -> str:
    value = normalize_text(value)
    if not value:
        return ""
    parsed = urlparse(value if "://" in value else f"https://{value}")
    host = parsed.netloc.lower().replace("www.", "")
    path = parsed.path.rstrip("/")
    return f"{host}{path}"



def canonical_business_id(record: dict[str, Any]) -> str:
    base = "|".join(
        [
            normalize_name(record.get("business_name", "")),
            normalize_phone(record.get("phone", "")),
            normalize_website(record.get("website", "")),
            normalize_name(record.get("street", "")),
            normalize_text(record.get("zip", "")),
        ]
    )
    digest = hashlib.sha1(base.encode("utf-8")).hexdigest()[:16]
    return f"biz_{digest}"



def ensure_schema(records: list[dict[str, Any]]) -> pd.DataFrame:
    if not records:
        return pd.DataFrame(columns=CANONICAL_COLUMNS)

    normalized: list[dict[str, Any]] = []
    for record in records:
        row = {column: "" for column in CANONICAL_COLUMNS}
        row.update(record)
        if not row.get("last_updated"):
            row["last_updated"] = utc_now_iso()
        row["phone"] = normalize_phone(str(row.get("phone", "")))
        if not row.get("business_id"):
            row["business_id"] = canonical_business_id(row)
        normalized.append(row)

    return pd.DataFrame(normalized, columns=CANONICAL_COLUMNS)



def dedupe_businesses(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df.copy()

    dedupe_df = df.copy()
    dedupe_df["_website_key"] = dedupe_df["website"].map(normalize_website)
    dedupe_df["_phone_key"] = dedupe_df["phone"].map(normalize_phone)
    dedupe_df["_name_key"] = dedupe_df["business_name"].map(normalize_name)
    dedupe_df["_street_key"] = dedupe_df["street"].map(normalize_name)
    dedupe_df["_dedupe_key"] = dedupe_df.apply(
        lambda row: row["_website_key"]
        or row["_phone_key"]
        or f"{row['_name_key']}|{row['_street_key']}|{row.get('zip', '')}",
        axis=1,
    )

    deduped_rows: list[dict[str, Any]] = []
    for _, group in dedupe_df.groupby("_dedupe_key", dropna=False, sort=False):
        merged = group.iloc[0].to_dict()
        for column in group.columns:
            if column.startswith("_"):
                continue
            if column == "is_chamber_member":
                merged[column] = any(str(v).strip().lower() in {"true", "1", "yes", "y"} for v in group[column])
                continue
            if column == "source":
                sources = [normalize_text(v) for v in group[column] if normalize_text(v)]
                merged[column] = " | ".join(dict.fromkeys(sources))
                continue
            if column == "tags":
                tags: list[str] = []
                for value in group[column]:
                    if normalize_text(value):
                        tags.extend([item.strip() for item in str(value).split(",") if item.strip()])
                merged[column] = ", ".join(dict.fromkeys(tags))
                continue
            current = normalize_text(merged.get(column, ""))
            if current:
                continue
            for candidate in group[column]:
                candidate_text = normalize_text(candidate)
                if candidate_text:
                    merged[column] = candidate_text
                    break

        merged["business_id"] = canonical_business_id(merged)
        deduped_rows.append({key: merged.get(key, "") for key in df.columns if not key.startswith("_")})

    result = pd.DataFrame(deduped_rows)
    cols = [column for column in df.columns if not column.startswith("_")]
    return result[cols]
