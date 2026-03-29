from __future__ import annotations

from typing import Any

import requests

from chamber_ingest.config import Settings
from chamber_ingest.schema import blank_record, utc_now_iso


GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
NEARBY_SEARCH_URL = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
PLACE_DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"


class GooglePlacesClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.api_key = settings.google_maps_api_key
        self.timeout = settings.request_timeout_seconds
        if not self.api_key:
            raise ValueError("GOOGLE_MAPS_API_KEY is required for Google ingestion.")

    def _get(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        response = requests.get(url, params=params, timeout=self.timeout)
        response.raise_for_status()
        payload = response.json()
        status = payload.get("status", "")
        if status not in {"OK", "ZERO_RESULTS"}:
            raise RuntimeError(f"Google API error: {status} - {payload.get('error_message', '')}")
        return payload

    def geocode_zip(self, zip_code: str, state: str) -> tuple[float, float, str, str, str]:
        payload = self._get(
            GEOCODE_URL,
            {
                "address": f"{zip_code}, {state}, USA",
                "key": self.api_key,
            },
        )
        if not payload.get("results"):
            raise RuntimeError(f"No geocoding results for ZIP {zip_code}")
        result = payload["results"][0]
        location = result["geometry"]["location"]
        city = ""
        resolved_state = state
        resolved_zip = zip_code
        for component in result.get("address_components", []):
            types = set(component.get("types", []))
            if "locality" in types:
                city = component.get("long_name", "")
            elif "administrative_area_level_1" in types:
                resolved_state = component.get("short_name", state)
            elif "postal_code" in types:
                resolved_zip = component.get("long_name", zip_code)
        return float(location["lat"]), float(location["lng"]), city, resolved_state, resolved_zip

    def nearby_search(self, lat: float, lng: float, keyword: str, radius_meters: int) -> list[dict[str, Any]]:
        all_results: list[dict[str, Any]] = []
        params: dict[str, Any] = {
            "key": self.api_key,
            "location": f"{lat},{lng}",
            "radius": radius_meters,
            "keyword": keyword,
        }

        while True:
            payload = self._get(NEARBY_SEARCH_URL, params)
            all_results.extend(payload.get("results", []))
            next_page_token = payload.get("next_page_token")
            if not next_page_token:
                break
            import time
            time.sleep(2.5)
            params = {
                "key": self.api_key,
                "pagetoken": next_page_token,
            }

        return all_results

    def place_details(self, place_id: str) -> dict[str, Any]:
        payload = self._get(
            PLACE_DETAILS_URL,
            {
                "key": self.api_key,
                "place_id": place_id,
                "fields": ",".join(
                    [
                        "place_id",
                        "name",
                        "types",
                        "formatted_address",
                        "formatted_phone_number",
                        "website",
                        "rating",
                        "user_ratings_total",
                        "geometry",
                        "url",
                        "business_status",
                        "opening_hours",
                        "price_level",
                        "editorial_summary",
                    ]
                ),
            },
        )
        return payload.get("result", {})

    def search_zip(self, zip_code: str, state: str) -> list[dict[str, Any]]:
        lat, lng, city, resolved_state, resolved_zip = self.geocode_zip(zip_code, state)
        seen_place_ids: set[str] = set()
        records: list[dict[str, Any]] = []

        for keyword in self.settings.google_search_terms:
            nearby_results = self.nearby_search(
                lat=lat,
                lng=lng,
                keyword=keyword,
                radius_meters=self.settings.google_search_radius_meters,
            )
            for item in nearby_results:
                place_id = item.get("place_id")
                if not place_id or place_id in seen_place_ids:
                    continue
                seen_place_ids.add(place_id)
                details = self.place_details(place_id)
                record = map_google_place_to_record(details, city=city, state=resolved_state, zip_code=resolved_zip)
                records.append(record)

        return records



def map_google_place_to_record(details: dict[str, Any], city: str, state: str, zip_code: str) -> dict[str, Any]:
    record = blank_record()
    location = details.get("geometry", {}).get("location", {})
    opening_hours = details.get("opening_hours", {}).get("weekday_text", [])
    editorial = details.get("editorial_summary", {}).get("overview", "")
    types = details.get("types", []) or []

    record.update(
        {
            "business_name": details.get("name", ""),
            "primary_category": types[0] if types else "",
            "secondary_categories": ", ".join(types[1:]) if len(types) > 1 else "",
            "description": editorial,
            "street": details.get("formatted_address", ""),
            "city": city,
            "state": state,
            "zip": zip_code,
            "latitude": location.get("lat", ""),
            "longitude": location.get("lng", ""),
            "phone": details.get("formatted_phone_number", ""),
            "website": details.get("website", ""),
            "google_place_id": details.get("place_id", ""),
            "rating": details.get("rating", ""),
            "review_count": details.get("user_ratings_total", ""),
            "hours": " | ".join(opening_hours),
            "price_level": details.get("price_level", ""),
            "source": "google_places",
            "source_url": details.get("url", ""),
            "is_chamber_member": False,
            "last_updated": utc_now_iso(),
            "outreach_status": "NEW",
        }
    )
    return record
