from __future__ import annotations

import argparse
import sys

from chamber_ingest.config import load_settings
from chamber_ingest.filters import filter_excluded_businesses
from chamber_ingest.crm.hubspot_template import write_hubspot_companies_csv, write_hubspot_import_csv
from chamber_ingest.crm.mailsuite import to_mailsuite_crm
from chamber_ingest.sources.google_places import GooglePlacesClient
from chamber_ingest.utils import dedupe_businesses, ensure_schema



def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ingest business listings by ZIP code (Google Places). Pass one or more US ZIP codes.",
    )
    parser.add_argument(
        "--zip-codes",
        nargs="+",
        required=True,
        metavar="ZIP",
        help="One or more ZIP codes (e.g. 90210 10001).",
    )
    parser.add_argument("--write-crm", action="store_true", help="Write a MailSuite CRM-ready CSV.")
    parser.add_argument(
        "--write-hubspot",
        action="store_true",
        help="Write HubSpot CSVs: businesses_hubspot_companies.csv (upload this) + full multi-object template.",
    )
    return parser.parse_args()



def main() -> int:
    args = parse_args()
    settings = load_settings()
    settings.output_dir.mkdir(parents=True, exist_ok=True)

    google_client = GooglePlacesClient(settings)
    all_records: list[dict] = []

    for zip_code in args.zip_codes:
        print(f"[google] ingesting ZIP {zip_code}")
        records = google_client.search_zip(zip_code=zip_code, state=settings.default_state)
        print(f"[google] ZIP {zip_code}: {len(records)} records")
        all_records.extend(records)

    if not all_records:
        print("No records collected. Check GOOGLE_MAPS_API_KEY and API enablement.", file=sys.stderr)
        return 1

    all_records, n_excluded = filter_excluded_businesses(all_records)
    if n_excluded:
        print(f"[filter] excluded {n_excluded} church / 501(c)(3)-style nonprofit rows")

    if not all_records:
        print("No records left after exclusion filters.", file=sys.stderr)
        return 1

    raw_df = ensure_schema(all_records)
    deduped_df = dedupe_businesses(raw_df)

    raw_path = settings.output_dir / "businesses_raw.csv"
    deduped_path = settings.output_dir / "businesses_deduped.csv"
    raw_df.to_csv(raw_path, index=False)
    deduped_df.to_csv(deduped_path, index=False)

    print(f"Wrote {raw_path}")
    print(f"Wrote {deduped_path}")

    if args.write_crm:
        crm_df = to_mailsuite_crm(deduped_df)
        crm_path = settings.output_dir / "businesses_mailsuite_crm.csv"
        crm_df.to_csv(crm_path, index=False)
        print(f"Wrote {crm_path}")

    if args.write_hubspot:
        hs_companies = settings.output_dir / "businesses_hubspot_companies.csv"
        write_hubspot_companies_csv(deduped_df, hs_companies)
        print(f"Wrote {hs_companies} (use for HubSpot company import)")
        hs_full = settings.output_dir / "businesses_hubspot_import.csv"
        write_hubspot_import_csv(deduped_df, hs_full)
        print(f"Wrote {hs_full} (full template; optional)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
