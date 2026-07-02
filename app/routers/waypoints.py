from fastapi import APIRouter, HTTPException
from app.core.waypoints import find_waypoints

router = APIRouter(tags=["waypoints"])

@router.get("/waypoints/{stop}")
def waypoints(stop: str, buffer_min: float = 20, category: str | None = None):
    result = find_waypoints(stop, buffer_min, category)
    if "error" in result:
        raise HTTPException(404, result["error"])
    return result
