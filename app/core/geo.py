"""Geospatial helpers."""
from math import radians, sin, cos, asin, sqrt

WALK_SPEED_KMPH = 4.5

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 points in km."""
    lat1, lon1, lat2, lon2 = map(radians, (lat1, lon1, lat2, lon2))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * 6371.0 * asin(sqrt(a))

def walk_minutes(dist_km: float) -> float:
    return (dist_km / WALK_SPEED_KMPH) * 60.0
