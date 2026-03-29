from __future__ import annotations

from datetime import datetime, timezone

CANONICAL_COLUMNS = [
    "business_id",
    "business_name",
    "primary_category",
    "secondary_categories",
    "description",
    "street",
    "city",
    "state",
    "zip",
    "latitude",
    "longitude",
    "phone",
    "email",
    "website",
    "google_place_id",
    "rating",
    "review_count",
    "hours",
    "price_level",
    "source",
    "source_url",
    "is_chamber_member",
    "contact_name",
    "contact_title",
    "linkedin",
    "instagram",
    "facebook",
    "last_updated",
    "notes",
    "outreach_status",
    "last_contacted",
    "reply_status",
    "open_count",
    "campaign_name",
    "tags",
]

CRM_COLUMNS = [
    "business_id",
    "business_name",
    "primary_category",
    "street",
    "city",
    "state",
    "zip",
    "phone",
    "email",
    "website",
    "is_chamber_member",
    "contact_name",
    "contact_title",
    "source",
    "source_url",
    "outreach_status",
    "last_contacted",
    "reply_status",
    "open_count",
    "campaign_name",
    "tags",
    "notes",
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()



def blank_record() -> dict[str, str]:
    return {column: "" for column in CANONICAL_COLUMNS}
