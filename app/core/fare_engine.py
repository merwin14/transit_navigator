"""Government fare rules per mode. Exact fare before travel is a headline feature."""
from app.core.data_store import load_fares

def segment_fare(mode: str, route_id: str, dist_km: float) -> int:
    fares = load_fares()
    if mode == "metro":
        for max_km, fare in fares["metro_slabs_km"]:
            if dist_km <= max_km:
                return fare
        return fares["metro_slabs_km"][-1][1]
    if mode == "water":
        return fares["water_flat"].get(route_id, 30)
    if mode == "bus":
        extra = max(0.0, dist_km - fares["bus_min_km"])
        return round(fares["bus_min_fare"] + extra * fares["bus_per_km"])
    if mode == "ksrtc":
        extra = max(0.0, dist_km - fares["ksrtc_min_km"])
        return round(fares["ksrtc_min_fare"] + extra * fares["ksrtc_per_km"])
    return 0  # walking
