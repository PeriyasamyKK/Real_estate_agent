import math
from langchain_core.tools import tool

SPEED_KMH = {"walk": 5, "bike": 15, "drive": 40, "transit": 25}


def _haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(a))


@tool("estimate_commute")
def estimate_commute(
    origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float, mode: str = "drive"
) -> dict:
    """Estimate straight-line commute distance and approximate travel time between two
    lat/lon points for a given mode: 'walk', 'bike', 'drive', or 'transit'.

    This is a distance-based approximation, not real-time traffic/transit routing.
    Swap in a real routing API (e.g. OSRM, Google Directions) for production accuracy.
    """
    mode = (mode or "drive").lower()
    speed = SPEED_KMH.get(mode, SPEED_KMH["drive"])
    distance_km = round(_haversine_km(origin_lat, origin_lon, dest_lat, dest_lon), 2)
    minutes = round((distance_km / speed) * 60)
    return {"distance_km": distance_km, "estimated_minutes": minutes, "mode": mode}
