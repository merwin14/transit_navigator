"""Multi-modal route search.

A* over the transit graph with a haversine/max-speed admissible heuristic,
plus k-alternative generation by mode-set exclusion so the scorer can compare
genuinely different journeys (metro-only vs bus vs water-metro combos).
Edge cost = ML-predicted ride minutes + expected wait (headway/2) on boarding
or changing route.
"""
import networkx as nx
from itertools import combinations
from app.core.graph_builder import build_graph
from app.core.geo import haversine_km
from app.core.fare_engine import segment_fare
from app.ml.travel_time import predict_minutes
from app.ml.crowd_model import predict_occupancy, occupancy_label

MAX_SPEED_KMPH = 40.0
ALL_MODES = ("metro", "bus", "ksrtc", "water")

def _heuristic_factory(g, target):
    tlat, tlon = g.nodes[target]["lat"], g.nodes[target]["lon"]
    def h(node, _target):
        n = g.nodes[node]
        return haversine_km(n["lat"], n["lon"], tlat, tlon) / MAX_SPEED_KMPH * 60.0
    return h

def _condensed(g, hour, dow, excluded_modes=frozenset()):
    """Collapse the multigraph to a DiGraph with min ML-cost edge per pair."""
    h = nx.DiGraph()
    h.add_nodes_from(g.nodes(data=True))
    for u, v, k, d in g.edges(keys=True, data=True):
        if d["mode"] in excluded_modes:
            continue
        cost = (d["base_min"] if d["mode"] == "walk"
                else predict_minutes(d["mode"], d["dist_km"], hour, dow) + d["headway_min"] / 2.0)
        if not h.has_edge(u, v) or cost < h[u][v]["cost"]:
            h.add_edge(u, v, cost=cost, **d)
    return h

def _legs_from_path(g, path, hour, dow):
    """Merge consecutive same-route edges into legs with fare/time/crowd."""
    legs = []
    for u, v in zip(path, path[1:]):
        e = g[u][v]
        if legs and legs[-1]["route_id"] == e["route_id"] and e["route_id"] != "WALK":
            leg = legs[-1]
            leg["to"] = v
            leg["dist_km"] += e["dist_km"]
            leg["stops"] += 1
            leg["path"].append(v)
        else:
            legs.append({"from": u, "to": v, "mode": e["mode"],
                         "route_id": e["route_id"], "dist_km": e["dist_km"],
                         "stops": 1, "headway_min": e["headway_min"],
                         "path": [u, v]})
    out = []
    for leg in legs:
        mode = leg["mode"]
        ride_min = (leg["dist_km"] / 4.5 * 60.0 if mode == "walk"
                    else predict_minutes(mode, leg["dist_km"], hour, dow))
        wait_min = 0.0 if mode == "walk" else leg["headway_min"] / 2.0
        fare = segment_fare(mode, leg["route_id"], leg["dist_km"])
        pop = max(g.nodes[leg["from"]]["popularity"], g.nodes[leg["to"]]["popularity"])
        occ = 0.0 if mode == "walk" else predict_occupancy(mode, pop, hour, dow)
        out.append({
            "from_stop": g.nodes[leg["from"]]["name"], "from_id": leg["from"],
            "to_stop": g.nodes[leg["to"]]["name"], "to_id": leg["to"],
            "path": [{"id": sid, "name": g.nodes[sid]["name"],
                      "lat": g.nodes[sid]["lat"], "lon": g.nodes[sid]["lon"]}
                     for sid in leg["path"]],
            "mode": mode, "route_id": leg["route_id"],
            "distance_km": round(leg["dist_km"], 2),
            "ride_min": round(ride_min, 1), "wait_min": round(wait_min, 1),
            "fare_inr": fare,
            "occupancy": round(occ, 2), "crowd": occupancy_label(occ),
        })
    return out

def _summarise(legs):
    total_min = sum(l["ride_min"] + l["wait_min"] for l in legs)
    total_fare = sum(l["fare_inr"] for l in legs)
    ride_legs = [l for l in legs if l["mode"] != "walk"]
    avg_occ = (sum(l["occupancy"] for l in ride_legs) / len(ride_legs)) if ride_legs else 0.0
    transfers = max(0, len(ride_legs) - 1)
    return {
        "legs": legs,
        "total_min": round(total_min, 1),
        "total_fare_inr": total_fare,
        "transfers": transfers,
        "avg_occupancy": round(avg_occ, 2),
        "crowd": occupancy_label(avg_occ),
        "modes": sorted({l["mode"] for l in ride_legs}),
    }

def find_routes(origin: str, dest: str, hour: int, dow: int, k: int = 6) -> list[dict]:
    """Candidate journeys: full-network A* + alternatives with one mode excluded."""
    g = build_graph()
    candidates, seen = [], set()
    exclusion_sets = [frozenset()] + [frozenset({m}) for m in ALL_MODES]
    for excl in exclusion_sets:
        h = _condensed(g, hour, dow, excl)
        try:
            path = nx.astar_path(h, origin, dest,
                                 heuristic=_heuristic_factory(h, dest), weight="cost")
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            continue
        key = tuple(path)
        if key in seen:
            continue
        seen.add(key)
        candidates.append(_summarise(_legs_from_path(h, path, hour, dow)))
        if len(candidates) >= k:
            break
    return candidates
