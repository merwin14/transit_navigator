from datetime import datetime
from fastapi import APIRouter, HTTPException
from app.core.data_store import resolve_stop
from app.ml.crowd_model import predict_occupancy, occupancy_label

router = APIRouter(tags=["crowd"])

@router.get("/crowd/{stop}")
def crowd(stop: str, hour: int | None = None, day_of_week: int | None = None):
    s = resolve_stop(stop)
    if not s:
        raise HTTPException(404, f"Unknown stop: {stop}")
    now = datetime.now()
    hour = hour if hour is not None else now.hour
    dow = day_of_week if day_of_week is not None else now.weekday()
    mode = s["modes"].split("|")[0]
    occ = predict_occupancy(mode, s["popularity"], hour, dow)
    return {"stop": s["name"], "mode": mode, "hour": hour,
            "occupancy": round(occ, 2), "crowd": occupancy_label(occ)}
