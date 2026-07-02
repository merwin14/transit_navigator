from datetime import datetime
from fastapi import APIRouter, HTTPException
from app.schemas import PlanRequest
from app.core.data_store import resolve_stop, load_stops
from app.core.router_engine import find_routes
from app.core.scorer import classify

router = APIRouter(tags=["planning"])

@router.get("/stops")
def stops():
    return list(load_stops().values())

@router.post("/plan")
def plan(req: PlanRequest):
    o, d = resolve_stop(req.origin), resolve_stop(req.destination)
    if not o:
        raise HTTPException(404, f"Unknown origin: {req.origin}")
    if not d:
        raise HTTPException(404, f"Unknown destination: {req.destination}")
    now = datetime.now()
    hour = req.hour if req.hour is not None else now.hour
    dow = req.day_of_week if req.day_of_week is not None else now.weekday()
    routes = find_routes(o["stop_id"], d["stop_id"], hour, dow)
    if not routes:
        raise HTTPException(404, "No route found")
    return {"origin": o["name"], "destination": d["name"],
            "hour": hour, "day_of_week": dow, "options": classify(routes)}
