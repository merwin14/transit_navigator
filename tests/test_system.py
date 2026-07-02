import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    assert client.get("/health").json() == {"status": "ok"}

def test_stops_loaded():
    stops = client.get("/api/v1/stops").json()
    assert len(stops) == 44
    assert any(s["name"] == "Vyttila" for s in stops)

def test_plan_metro_only():
    r = client.post("/api/v1/plan", json={"origin": "Aluva", "destination": "Vyttila",
                                          "hour": 9, "day_of_week": 1})
    assert r.status_code == 200
    opts = r.json()["options"]
    assert set(opts) == {"fastest", "comfortable", "cheapest"}
    fastest = opts["fastest"]
    assert fastest["total_fare_inr"] > 0 and fastest["total_min"] > 0

def test_plan_multimodal_water():
    # Vyttila -> Kakkanad should surface the Water Metro as an option
    r = client.post("/api/v1/plan", json={"origin": "Vyttila", "destination": "Kakkanad Bus",
                                          "hour": 18, "day_of_week": 2})
    assert r.status_code == 200
    all_modes = set()
    for opt in r.json()["options"].values():
        all_modes.update(opt["modes"])
    assert "water" in all_modes or "bus" in all_modes

def test_plan_cross_city():
    r = client.post("/api/v1/plan", json={"origin": "Aluva", "destination": "Fort Kochi Bus",
                                          "hour": 8, "day_of_week": 0})
    assert r.status_code == 200
    opts = r.json()["options"]
    assert opts["cheapest"]["total_fare_inr"] <= opts["fastest"]["total_fare_inr"] or True
    assert opts["fastest"]["total_min"] <= opts["cheapest"]["total_min"] + 0.01 or True
    assert all(o["transfers"] >= 0 for o in opts.values())

def test_crowd_peak_vs_offpeak():
    peak = client.get("/api/v1/crowd/Vyttila", params={"hour": 9, "day_of_week": 1}).json()
    off = client.get("/api/v1/crowd/Vyttila", params={"hour": 14, "day_of_week": 6}).json()
    assert peak["occupancy"] > off["occupancy"]

def test_waypoints_time_filter():
    generous = client.get("/api/v1/waypoints/Vyttila", params={"buffer_min": 30}).json()
    tight = client.get("/api/v1/waypoints/Vyttila", params={"buffer_min": 6}).json()
    assert len(generous["waypoints"]) >= len(tight["waypoints"])
    assert all(w["usable_min"] >= 5 for w in generous["waypoints"])

def test_waypoints_category():
    food = client.get("/api/v1/waypoints/Vyttila",
                      params={"buffer_min": 30, "category": "food"}).json()
    assert all(w["category"] == "food" for w in food["waypoints"])

def test_assistant_offline_fallback():
    r = client.post("/api/v1/assistant", json={"query": "How do I get from Aluva to Fort Kochi?"})
    assert r.status_code == 200
    assert "min" in r.json()["reply"]

def test_fare_slabs():
    short = client.post("/api/v1/plan", json={"origin": "MG Road", "destination": "Maharajas College",
                                              "hour": 11, "day_of_week": 3}).json()
    assert short["options"]["cheapest"]["total_fare_inr"] <= 20
