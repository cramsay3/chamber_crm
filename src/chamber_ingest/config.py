from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    project_root: Path
    output_dir: Path
    data_dir: Path
    google_maps_api_key: str
    google_search_radius_meters: int
    google_search_terms: list[str]
    default_state: str
    request_timeout_seconds: int


def load_settings() -> Settings:
    project_root = Path(__file__).resolve().parents[2]
    return Settings(
        project_root=project_root,
        output_dir=project_root / "output",
        data_dir=project_root / "data",
        google_maps_api_key=os.getenv("GOOGLE_MAPS_API_KEY", "").strip(),
        google_search_radius_meters=int(os.getenv("GOOGLE_SEARCH_RADIUS_METERS", "15000")),
        google_search_terms=[
            item.strip()
            for item in os.getenv(
                "GOOGLE_SEARCH_TERMS",
                "restaurant,bar,cafe,coffee,bakery,wine,brewery,retail,clothing,jewelry,gift,bookstore,salon,spa,barber,"
                "gym,fitness,yoga,dental,medical,pharmacy,veterinary,optical,lawyer,accountant,insurance,real estate,"
                "bank,credit union,hotel,motel,auto repair,tire,car wash,gas station,contractor,plumber,electrician,"
                "hvac,landscaping,storage,moving,print,copy,sign,photography,florist,pet,grooming,church,nonprofit,"
                "grocery,liquor,furniture,appliance,electronics,hardware,beauty supply,auto parts,insurance agency",
            ).split(",")
            if item.strip()
        ],
        default_state=os.getenv("DEFAULT_STATE", "TX").strip() or "TX",
        request_timeout_seconds=int(os.getenv("REQUEST_TIMEOUT_SECONDS", "30")),
    )
