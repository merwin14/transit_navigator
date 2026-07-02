"""Multi-criteria route classification: Fastest / Comfortable / Cheapest.

Comfort score = weighted mix of predicted crowd (dominant), transfers, and a
mode-comfort prior (metro/water > ksrtc > bus). Crowd forecasting therefore
directly powers the Comfortable label, per project objective 4.
"""
MODE_COMFORT = {"metro": 1.0, "water": 0.95, "ksrtc": 0.6, "bus": 0.45, "walk": 0.7}

def _comfort(route: dict) -> float:
    ride_legs = [l for l in route["legs"] if l["mode"] != "walk"]
    prior = (sum(MODE_COMFORT[l["mode"]] for l in ride_legs) / len(ride_legs)) if ride_legs else 1.0
    crowd_pen = route["avg_occupancy"]              # 0..1
    transfer_pen = min(route["transfers"] * 0.15, 0.45)
    return 0.55 * (1 - crowd_pen) + 0.30 * prior + 0.15 * (1 - transfer_pen)

def classify(routes: list[dict]) -> dict:
    if not routes:
        return {}
    fastest = min(routes, key=lambda r: r["total_min"])
    cheapest = min(routes, key=lambda r: (r["total_fare_inr"], r["total_min"]))
    comfortable = max(routes, key=_comfort)
    out = {}
    for label, r in (("fastest", fastest), ("comfortable", comfortable), ("cheapest", cheapest)):
        r = dict(r)
        r["comfort_score"] = round(_comfort(r), 3)
        out[label] = r
    return out
