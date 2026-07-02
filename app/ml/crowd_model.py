"""Crowd-density predictor.

Classifier over (hour, day-of-week, stop popularity, mode) trained on
synthetic ridership shaped like KMRL/bus ridership curves (AM/PM peaks,
weekend flattening). Output occupancy in [0,1] mapped to labels; directly
powers the "Comfortable" route classification.
Swap-in point for Prophet/LSTM on real ridership time-series.
"""
import numpy as np
import joblib
from pathlib import Path
from sklearn.ensemble import GradientBoostingRegressor
from app.ml.travel_time import MODES

MODEL_PATH = Path(__file__).resolve().parents[2] / "data" / "crowd_model.joblib"
LABELS = [(0.35, "Low"), (0.60, "Moderate"), (0.80, "High"), (1.01, "Very High")]

def _ridership_curve(hour, dow):
    am = np.exp(-((hour - 9.0) ** 2) / 3.0)
    pm = np.exp(-((hour - 18.0) ** 2) / 3.5)
    base = 0.15 + 0.75 * np.maximum(am, pm)
    return np.where(dow >= 5, base * 0.6 + 0.08, base)

def _synth_dataset(n: int = 20000, seed: int = 7):
    rng = np.random.default_rng(seed)
    hour = rng.integers(5, 23, n)
    dow = rng.integers(0, 7, n)
    pop = rng.uniform(0.2, 1.0, n)
    mode_ids = rng.integers(0, 4, n)
    mode_load = np.array([1.0, 1.15, 1.05, 0.8])[mode_ids]  # buses run fullest
    y = np.clip(_ridership_curve(hour, dow) * (0.5 + 0.5 * pop) * mode_load
                + rng.normal(0, 0.05, n), 0, 1)
    X = np.column_stack([hour, dow, pop, mode_ids])
    return X, y

def train(save: bool = True):
    X, y = _synth_dataset()
    model = GradientBoostingRegressor(n_estimators=150, max_depth=3, random_state=7)
    model.fit(X, y)
    if save:
        joblib.dump(model, MODEL_PATH)
    return model

_model = None

def get_model():
    global _model
    if _model is None:
        _model = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else train()
    return _model

def predict_occupancy(mode: str, popularity: float, hour: int, dow: int) -> float:
    mid = min(MODES.get(mode, 1), 3)
    X = np.array([[hour, dow, popularity, mid]])
    return float(np.clip(get_model().predict(X)[0], 0, 1))

def occupancy_label(occ: float) -> str:
    for threshold, label in LABELS:
        if occ < threshold:
            return label
    return "Very High"
