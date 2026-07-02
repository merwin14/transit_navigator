"""Kochi Transit Navigator — API entrypoint."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.routers import plan, crowd, waypoints, assistant
from app.ml import travel_time, crowd_model

STATIC_DIR = Path(__file__).resolve().parent / "static"

app = FastAPI(
    title="Kochi Transit Navigator",
    description="AI-augmented multi-modal transit planning for Kochi: "
                "buses, KSRTC, Kochi Metro and Water Metro.",
    version="0.1.0",
)
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def warm_models():
    travel_time.get_model()
    crowd_model.get_model()

@app.get("/health")
def health():
    return {"status": "ok"}

for r in (plan.router, crowd.router, waypoints.router, assistant.router):
    app.include_router(r, prefix="/api/v1")

app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="ui")
