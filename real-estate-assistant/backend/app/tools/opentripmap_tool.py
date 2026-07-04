import requests
from langchain_core.tools import tool

from app.config import settings


@tool("find_nearby_places")
def find_nearby_places(
    lat: float,
    lon: float,
    categories: str = "education,healthcare,transport,leisure,sport,shops",
    radius_m: int = 2000,
) -> dict:
    """Find points of interest (schools, hospitals, transit hubs, gyms, parks, malls, etc.)
    near a given latitude/longitude, using the OpenTripMap API.

    'categories' should be a comma-separated list of OpenTripMap 'kinds', for example:
    'education' (schools), 'healthcare' (hospitals/clinics), 'transport' (transit hubs),
    'leisure' or 'natural' (parks), 'sport' (gyms), 'shops' (malls/shopping).

    Returns a dict with a list of nearby places (name, kinds, distance in meters).
    """
    if not settings.opentripmap_api_key:
        return {
            "error": "OPENTRIPMAP_API_KEY not configured — set it in backend/.env to enable POI lookups",
            "places": [],
        }
    try:
        resp = requests.get(
            f"{settings.opentripmap_base_url}/radius",
            params={
                "radius": radius_m,
                "lon": lon,
                "lat": lat,
                "kinds": categories,
                "format": "json",
                "limit": 20,
                "apikey": settings.opentripmap_api_key,
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        places = [
            {
                "name": p.get("name") or "Unnamed place",
                "kinds": p.get("kinds"),
                "distance_m": round(p.get("dist", 0)),
            }
            for p in data
            if p.get("name")
        ]
        places.sort(key=lambda p: p["distance_m"])
        return {"places": places, "count": len(places)}
    except requests.RequestException as e:
        return {"error": f"OpenTripMap request failed: {e}", "places": []}
