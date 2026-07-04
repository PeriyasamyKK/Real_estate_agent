import requests
from langchain_core.tools import tool

from app.config import settings


@tool("geocode_location")
def geocode_location(location: str) -> dict:
    """Geocode a place name (city, neighborhood, or address) into latitude/longitude
    and identify candidate locality names, using the Nominatim (OpenStreetMap) API.

    Input should be a plain text location string, e.g. 'Austin, TX' or '123 Maple St, Austin'.
    Returns a dict with lat, lon, display_name, and a list of candidate nearby localities.
    """
    try:
        resp = requests.get(
            f"{settings.nominatim_base_url}/search",
            params={"q": location, "format": "json", "addressdetails": 1, "limit": 5},
            headers={"User-Agent": "real-estate-assistant/1.0"},
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json()
        if not results:
            return {"error": f"No geocoding results found for '{location}'"}

        top = results[0]
        candidates = []
        for r in results:
            addr = r.get("address", {})
            name = (
                addr.get("suburb")
                or addr.get("neighbourhood")
                or addr.get("city")
                or addr.get("town")
                or r.get("display_name")
            )
            if name and name not in candidates:
                candidates.append(name)

        return {
            "lat": float(top["lat"]),
            "lon": float(top["lon"]),
            "display_name": top.get("display_name"),
            "candidate_localities": candidates,
        }
    except requests.RequestException as e:
        return {"error": f"Nominatim request failed: {e}"}
