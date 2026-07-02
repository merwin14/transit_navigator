"""(Re)train and persist both ML models."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app.ml import travel_time, crowd_model

if __name__ == "__main__":
    travel_time.train()
    print(f"travel-time model -> {travel_time.MODEL_PATH}")
    crowd_model.train()
    print(f"crowd model       -> {crowd_model.MODEL_PATH}")
