from __future__ import annotations

import pandas as pd

from chamber_ingest.schema import CRM_COLUMNS



def to_mailsuite_crm(df: pd.DataFrame) -> pd.DataFrame:
    crm_df = df.copy()
    if "outreach_status" in crm_df.columns:
        crm_df["outreach_status"] = crm_df["outreach_status"].replace("", "NEW")
    if "reply_status" in crm_df.columns:
        crm_df["reply_status"] = crm_df["reply_status"].replace("", "NOT_SENT")
    if "open_count" in crm_df.columns:
        crm_df["open_count"] = crm_df["open_count"].replace("", 0)

    for column in CRM_COLUMNS:
        if column not in crm_df.columns:
            crm_df[column] = ""

    return crm_df[CRM_COLUMNS]
