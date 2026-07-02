"""ML travel-time regressor.

Trains a GradientBoosting model on ridership-informed synthetic observations
(peak-hour congestion, mode speed variance). In the full FYP this is replaced
by field-verified travel-time observations; the interface stays identical.
Swap-in point for XGBoost: same fit/predict contract.
"""
import numpy as np
import joblib
from pathlib import Path
from sklearn.ensemble import GradientBoostingRegressor

MODEL_PATH = Path(__file__).resolve().parents[2] / "data" / "travel_time_model.joblib"
MODES = {"metro": 0, "bus": 1, "ksrtc": 2, "water": 3, "walk": 4}

# congestion multiplier profiles by (mode, peak)
_PEAK_MULT = {"metro": 1.05, "bus": 1.45, "ksrtc": 1.40, "water": 1.0, "walk": 1.0}

def _synth_dataset(n: int = 20000, seed: int = 42):
    rng = np.random.default_rng(seed)
    mode_ids = rng.integers(0, 5, n)
    dist = rng.uniform(0.2, 12.0, n)
    hour = rng.integers(5, 23, n)
    dow = rng.integers(0, 7, n)
    base_speed = np.array([34.0, 18.0, 22.0, 15.5, 4.5])[mode_ids]
    is_peak = (((hour >= 8) & (hour <= 10)) | ((hour >= 17) & (hour <= 19))) & (dow < 5)
    mult = np.ones(n)
    for m, idx in MODES.items():
        mult = np.where((mode_ids == idx) & is_peak, _PEAK_MULT[m], mult)
    noise = rng.normal(1.0, 0.07, n)
    y = (dist / base_speed) * 60.0 * mult * noise
    X = np.column_stack([mode_ids, dist, hour, dow, is_peak.astype(int)])
    return X, y

def train(save: bool = True) -> GradientBoostingRegressor:
    X, y = _synth_dataset()
    model = GradientBoostingRegressor(n_estimators=200, max_depth=4, random_state=42)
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

def predict_minutes(mode: str, dist_km: float, hour: int, dow: int) -> float:
    is_peak = int((8 <= hour <= 10 or 17 <= hour <= 19) and dow < 5)
    X = np.array([[MODES.get(mode, 1), dist_km, hour, dow, is_peak]])
    return float(max(0.5, get_model().predict(X)[0]))
