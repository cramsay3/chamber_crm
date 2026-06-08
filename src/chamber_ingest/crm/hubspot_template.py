from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

import pandas as pd


# Header row must match HubSpot download template (company + order + activities + subscription).
# Subset for CRM → Companies import only (avoids multi-object validation noise).
HUBSPOT_COMPANY_ONLY_COLUMNS = [
    "Company Domain Name <COMPANY domain>",
    "Company name <COMPANY name>",
]


HUBSPOT_IMPORT_COLUMNS = [
    "Company Domain Name <COMPANY domain>",
    "Company name <COMPANY name>",
    "Name <ORDER hs_order_name>",
    "Pipeline <ORDER hs_pipeline>",
    "Stage <ORDER hs_pipeline_stage>",
    "Call notes <CALL hs_call_body>",
    "Activity date <CALL hs_timestamp>",
    "Email Direction <EMAIL hs_email_direction>",
    "Email body <EMAIL hs_email_html>",
    "Activity date <EMAIL hs_timestamp>",
    "Meeting description <MEETING_EVENT hs_meeting_body>",
    "Meeting end time <MEETING_EVENT hs_meeting_end_time>",
    "Meeting start time <MEETING_EVENT hs_meeting_start_time>",
    "Activity date <MEETING_EVENT hs_timestamp>",
    "Note body <NOTE hs_note_body>",
    "Activity date <NOTE hs_timestamp>",
    "Due date <TASK hs_timestamp>",
    "Task Title <TASK hs_task_subject>",
    "Name <SUBSCRIPTION hs_name>",
]


def domain_from_website(url: str) -> str:
    if not url or not str(url).strip():
        return ""
    u = str(url).strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    try:
        netloc = urlparse(u).netloc
    except Exception:
        return ""
    if netloc.lower().startswith("www."):
        netloc = netloc[4:]
    return netloc


def _cell(val: object) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    return str(val).strip()


def import_note_row(row: pd.Series) -> str:
    parts = [
        f"google_place_id: {_cell(row.get('google_place_id'))}",
        f"zip: {_cell(row.get('zip'))}",
        f"category: {_cell(row.get('primary_category'))}",
        f"source: {_cell(row.get('source'))}",
    ]
    return " | ".join(parts)


def to_hubspot_import_df(df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []
    for _, row in df.iterrows():
        domain = domain_from_website(_cell(row.get("website")))
        name = _cell(row.get("business_name"))
        note = import_note_row(row)
        rows.append(
            {
                HUBSPOT_IMPORT_COLUMNS[0]: domain,
                HUBSPOT_IMPORT_COLUMNS[1]: name,
                HUBSPOT_IMPORT_COLUMNS[2]: "",
                HUBSPOT_IMPORT_COLUMNS[3]: "",
                HUBSPOT_IMPORT_COLUMNS[4]: "",
                HUBSPOT_IMPORT_COLUMNS[5]: "",
                HUBSPOT_IMPORT_COLUMNS[6]: "",
                HUBSPOT_IMPORT_COLUMNS[7]: "",
                HUBSPOT_IMPORT_COLUMNS[8]: "",
                HUBSPOT_IMPORT_COLUMNS[9]: "",
                HUBSPOT_IMPORT_COLUMNS[10]: "",
                HUBSPOT_IMPORT_COLUMNS[11]: "",
                HUBSPOT_IMPORT_COLUMNS[12]: "",
                HUBSPOT_IMPORT_COLUMNS[13]: "",
                HUBSPOT_IMPORT_COLUMNS[14]: note,
                HUBSPOT_IMPORT_COLUMNS[15]: "",
                HUBSPOT_IMPORT_COLUMNS[16]: "",
                HUBSPOT_IMPORT_COLUMNS[17]: "",
                HUBSPOT_IMPORT_COLUMNS[18]: "",
            }
        )
    return pd.DataFrame(rows, columns=HUBSPOT_IMPORT_COLUMNS)


def to_hubspot_companies_only_df(df: pd.DataFrame) -> pd.DataFrame:
    """Company domain + name only — use for HubSpot import when you want zero activity rows."""
    full = to_hubspot_import_df(df)
    return full[HUBSPOT_COMPANY_ONLY_COLUMNS].copy()


def write_hubspot_import_csv(df: pd.DataFrame, path: Path) -> None:
    out = to_hubspot_import_df(df)
    out = out.fillna("")
    out.to_csv(path, index=False)


def write_hubspot_companies_csv(df: pd.DataFrame, path: Path) -> None:
    out = to_hubspot_companies_only_df(df)
    out = out.fillna("")
    out.to_csv(path, index=False)
