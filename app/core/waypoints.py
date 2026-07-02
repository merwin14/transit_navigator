"""Waypoint Assistant core: POIs near a transfer stop, filtered by the time
budget before the next leg (objective 6). walk there + dwell + walk back must
fit inside the buffer."""
from app.core.data_store import load_pois, resolve_stop
from app.core.geo import haversine_km, walk_minutes

MIN_DWELL_MIN = 5.0

def find_waypoints(stop_query: str, buffer_min: float,
                   category: str | None = None, radius_km: float = 0.6) -> dict:
    stop = resolve_stop(stop_query)
    if not stop:
        return {"error": f"Unknown stop: {stop_query}"}
    results = []
    for poi in load_pois():
        if category and poi["category"] != category:
            continue
        d = haversine_km(stop["lat"], stop["lon"], poi["lat"], poi["lon"])
        if d > radius_km:
            continue
        walk = walk_minutes(d)
        dwell = buffer_min - 2 * walk
        if dwell >= MIN_DWELL_MIN:
            results.append({**poi, "walk_min": round(walk, 1),
                            "usable_min": round(dwell, 1),
                            "distance_m": round(d * 1000)})
    results.sort(key=lambda p: p["walk_min"])
    return {"stop": stop["name"], "buffer_min": buffer_min, "waypoints": results}
