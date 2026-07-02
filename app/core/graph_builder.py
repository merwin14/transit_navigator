"""Builds the multi-modal transit graph (NetworkX MultiDiGraph).

Nodes  : physical stops.
Edges  : transit segments (per route, consecutive stops) + walking transfer
         edges between stops within TRANSFER_RADIUS_KM of each other.
Weights: minutes (heuristic base), later refined by the ML travel-time model.
"""
import networkx as nx
from functools import lru_cache
from app.core.data_store import load_stops, load_routes
from app.core.geo import haversine_km, walk_minutes

TRANSFER_RADIUS_KM = 0.45  # realistic walking transfer, e.g. Vyttila metro <-> hub

@lru_cache(maxsize=1)
def build_graph() -> nx.MultiDiGraph:
    stops = load_stops()
    g = nx.MultiDiGraph()
    for sid, s in stops.items():
        g.add_node(sid, **s)

    for route in load_routes():
        seq, speed = route["stops"], route["avg_speed_kmph"]
        for a, b in zip(seq, seq[1:]):
            sa, sb = stops[a], stops[b]
            dist = haversine_km(sa["lat"], sa["lon"], sb["lat"], sb["lon"])
            base_min = (dist / speed) * 60.0
            for u, v in ((a, b), (b, a)):
                g.add_edge(
                    u, v,
                    key=route["route_id"],
                    mode=route["mode"], route_id=route["route_id"],
                    dist_km=dist, base_min=base_min,
                    headway_min=route["headway_min"],
                )

    ids = list(stops)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            sa, sb = stops[a], stops[b]
            dist = haversine_km(sa["lat"], sa["lon"], sb["lat"], sb["lon"])
            if 0 < dist <= TRANSFER_RADIUS_KM:
                for u, v in ((a, b), (b, a)):
                    g.add_edge(
                        u, v, key="WALK",
                        mode="walk", route_id="WALK",
                        dist_km=dist, base_min=walk_minutes(dist), headway_min=0,
                    )
    return g
