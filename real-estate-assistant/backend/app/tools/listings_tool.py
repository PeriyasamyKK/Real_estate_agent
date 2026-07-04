import json
import os
from langchain_core.tools import tool

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "mock_listings.json")


def _load_listings():
    with open(DATA_PATH, "r") as f:
        return json.load(f)


@tool("search_listings")
def search_listings(city: str = "", max_budget: int = 0, min_bhk: int = 0, locality: str = "") -> dict:
    """Search property listings by city, maximum budget in USD, minimum bedroom count (BHK),
    and/or locality name. Leave a field empty (or 0) to skip that filter.

    Returns a dict with a 'listings' list; each listing has id, title, price, bhk, sqft,
    locality, city, pros, cons.

    NOTE: this uses a bundled mock dataset. Swap this tool's implementation for a real
    MLS/Zillow-like API for production use (see README roadmap).
    """
    listings = _load_listings()
    results = []
    for listing in listings:
        if city and city.lower() not in listing["city"].lower():
            continue
        if max_budget and listing["price"] > max_budget:
            continue
        if min_bhk and listing["bhk_num"] < min_bhk:
            continue
        if locality and locality.lower() not in listing["locality"].lower():
            continue
        results.append({k: v for k, v in listing.items() if k != "bhk_num"})
    return {"listings": results, "count": len(results)}
