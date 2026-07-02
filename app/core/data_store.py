"""Loads static GTFS-like seed data. Single source of truth for stops/routes/fares/POIs.

In production these load from PostgreSQL+PostGIS; CSV/JSON seed keeps the
system fully offline-capable (a core project objective).
"""
import csv, json
from pathlib import Path
from functools import lru_cache

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

@lru_cache(maxsize=1)
def load_stops() -> dict:
    with open(DATA_DIR / "stops.csv") as f:
        return {
            r["stop_id"]: {
                "stop_id": r["stop_id"], "name": r["name"],
                "lat": float(r["lat"]), "lon": float(r["lon"]),
                "modes": r["modes"], "popularity": float(r["popularity"]),
            }
            for r in csv.DictReader(f)
        }

@lru_cache(maxsize=1)
def load_routes() -> list:
    with open(DATA_DIR / "routes.csv") as f:
        return [
            {
                "route_id": r["route_id"], "mode": r["mode"],
                "stops": r["stop_sequence"].split("|"),
                "avg_speed_kmph": float(r["avg_speed_kmph"]),
                "headway_min": float(r["headway_min"]),
            }
            for r in csv.DictReader(f)
        ]

@lru_cache(maxsize=1)
def load_fares() -> dict:
    with open(DATA_DIR / "fares.json") as f:
        return json.load(f)

@lru_cache(maxsize=1)
def load_pois() -> list:
    with open(DATA_DIR / "pois.csv") as f:
        return [
            {"poi_id": r["poi_id"], "name": r["name"], "category": r["category"],
             "lat": float(r["lat"]), "lon": float(r["lon"])}
            for r in csv.DictReader(f)
        ]

def resolve_stop(query: str) -> dict | None:
    """Resolve a stop by id or (fuzzy, case-insensitive) name."""
    stops = load_stops()
    if query in stops:
        return stops[query]
    q = query.strip().lower()
    for s in stops.values():
        if s["name"].lower() == q:
            return s
    for s in stops.values():
        if q in s["name"].lower():
            return s
    return None
