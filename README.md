# ZIP business directory ingestion (Google Places)

Python pipeline: **any US ZIP code(s)** you pass on the command line → geocode → Google Places discovery → deduped CSVs for CRM workflows.

**Inputs:** `GOOGLE_MAPS_API_KEY` + `DEFAULT_STATE` (for geocoding context) + optional tuning (`GOOGLE_SEARCH_TERMS`, radius). **No other URLs or per-city config required.**

## Outputs

- `output/businesses_raw.csv` — combined rows
- `output/businesses_deduped.csv` — canonical merged dataset
- `output/businesses_mailsuite_crm.csv` — if `--write-crm` (MailSuite / Sheets friendly)
- `output/businesses_hubspot_import.csv` — if `--write-hubspot` (columns aligned to HubSpot’s company + activities import template; see `company-order-call-email-meeting-note-task-subscription-import-template.csv` in the repo root)

## What it does (per ZIP)

1. Geocode the ZIP (with state from `DEFAULT_STATE`)
2. Nearby Search per configured keyword, Place Details per place
3. Normalize to one schema, dedupe

## Canonical schema

Includes `business_id`, `business_name`, address fields, `google_place_id`, `source`, outreach columns, `is_chamber_member` (always `false` for Google rows; reserved for future manual enrichment), etc. See `src/chamber_ingest/schema.py`.

## Install

```bash
pip install -r requirements.txt
```

## Environment

```bash
cp .env.example .env
```

Required:

```bash
GOOGLE_MAPS_API_KEY=your_key_here
```

Optional:

```bash
GOOGLE_SEARCH_RADIUS_METERS=15000
DEFAULT_STATE=TX
```

**Search coverage:** If you **omit** `GOOGLE_SEARCH_TERMS`, the pipeline uses a **broad default list** (~60 keywords across retail, services, food, health, trades, etc.) defined in `src/chamber_ingest/config.py`. Only set `GOOGLE_SEARCH_TERMS` in `.env` when you intentionally want to **narrow** (e.g. a campaign vertical). **Never** leave a smoke-test value like `restaurant` only—that was the bug you hit.

### Google Cloud setup

Enable **Geocoding API** and **Places API** (legacy Places web service) on your project, billing-enabled. Put the key in `.env` only; do not commit it.

## Run

From project root:

```bash
export PYTHONPATH=src
```

### One ZIP

```bash
PYTHONPATH=src python -m chamber_ingest.pipeline --zip-codes 90210 --write-crm
```

### Multiple ZIPs

```bash
PYTHONPATH=src python -m chamber_ingest.pipeline --zip-codes 10001 78704 90210 --write-crm --write-hubspot
```

There is **no** `--google` flag: ingestion runs **only** Google Places for every ZIP you list.

### HubSpot import file

`--write-hubspot` builds `businesses_hubspot_import.csv` with the **same header row** as your downloaded template: **Company domain**, **Company name**, plus empty columns for order/call/email/meeting/task/subscription. **Domain** is parsed from `website` when present. **Note body** is filled with `google_place_id`, ZIP, category, and source for traceability (omit that column in Excel before import if you want companies only without notes).

Import in HubSpot: **CRM → Import** → use this file; **delete** the instructional rows from the official HubSpot template—our file is header + data only.

## MailSuite / Sheets flow

1. Generate `businesses_mailsuite_crm.csv`
2. Import into Sheets or your CRM
3. Enrich emails where missing; outreach via Gmail + MailSuite if you use it

## Notes

- Coverage is **whatever Places returns** for your keywords and radius—not every business in existence.
- Extra enrichment (paid data, manual lists) can be merged later; keep the same schema.

## Repo layout

```text
.env.example
README.md
requirements.txt
data/
output/
src/chamber_ingest/
```
