"""
backend/services/ml_service.py
Service for managing ML models (Random Forest, XGBoost, K-Means, DBSCAN)
and generating feature importances, evaluation comparisons, and live single-route predictions.
"""

from pathlib import Path
import json
import joblib
import pandas as pd
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

STANDARD_FEATURES = [
    "total_trips",
    "total_unique_stops",
    "average_stops_per_trip",
    "scheduled_service_frequency",
    "operating_span_hours",
    "morning_service_count",
    "afternoon_service_count",
    "evening_service_count",
    "route_coverage_km"
]

MINMAX_FEATURES = [
    "peak_service_ratio",
    "direction_balance_ratio"
]

FEATURE_COLS = STANDARD_FEATURES + MINMAX_FEATURES

CLASS_LABEL_MAP = {
    0: "Underutilized",
    1: "Balanced",
    2: "Overcrowded"
}

class MLService:
    def __init__(self):
        self.root = PROJECT_ROOT
        self.models_dir = self.root / "models"
        self._models = {}
        self._std_scaler = None
        self._mm_scaler = None

    def _load_model(self, name: str):
        if name not in self._models:
            model_path = self.models_dir / f"{name}_model.joblib"
            if model_path.exists():
                self._models[name] = joblib.load(model_path)
            else:
                self._models[name] = None
        return self._models[name]

    def _load_scalers(self):
        if self._std_scaler is None:
            std_path = self.root / "data" / "processed" / "scalers" / "standard_scaler.joblib"
            if std_path.exists():
                self._std_scaler = joblib.load(std_path)
        if self._mm_scaler is None:
            mm_path = self.root / "data" / "processed" / "scalers" / "minmax_scaler.joblib"
            if mm_path.exists():
                self._mm_scaler = joblib.load(mm_path)
        return self._std_scaler, self._mm_scaler

    def get_model_comparison_data(self):
        """Retrieve evaluation metrics and feature importance distributions."""
        clf_metrics_path = self.root / "outputs" / "models" / "classification_evaluation_metrics.json"
        clf_metrics = {}
        if clf_metrics_path.exists():
            with open(clf_metrics_path, "r", encoding="utf-8") as f:
                clf_metrics = json.load(f)

        # Feature importances
        rf = self._load_model("random_forest")
        xgb = self._load_model("xgboost")

        feature_importances = []
        if rf is not None and hasattr(rf, "feature_importances_"):
            rf_imp = rf.feature_importances_
            xgb_imp = xgb.feature_importances_ if (xgb is not None and hasattr(xgb, "feature_importances_")) else rf_imp
            
            for col, r_val, x_val in zip(FEATURE_COLS, rf_imp, xgb_imp):
                mean_val = (r_val + x_val) / 2.0
                feature_importances.append({
                    "feature": col.replace("_", " ").title(),
                    "raw_feature": col,
                    "random_forest": round(float(r_val), 4),
                    "xgboost": round(float(x_val), 4),
                    "mean_importance": round(float(mean_val), 4)
                })

            feature_importances.sort(key=lambda x: x["mean_importance"], reverse=True)

        return {
            "classification_metrics": clf_metrics,
            "feature_importances": feature_importances,
            "feature_count": len(FEATURE_COLS),
            "classes": ["Balanced", "Overcrowded", "Underutilized"]
        }

    def predict_route(self, features: dict):
        """Live prediction on a custom route feature dictionary."""
        rf = self._load_model("random_forest")
        xgb = self._load_model("xgboost")
        std_scaler, mm_scaler = self._load_scalers()

        if rf is None or xgb is None:
            return {"error": "Models not loaded."}

        # Vectorize standard features (9)
        std_vals = [[float(features.get(col, 10.0)) for col in STANDARD_FEATURES]]
        std_scaled = std_scaler.transform(std_vals) if std_scaler is not None else np.array(std_vals)

        # Vectorize minmax features (2)
        mm_vals = [[float(features.get(col, 0.5)) for col in MINMAX_FEATURES]]
        mm_scaled = mm_scaler.transform(mm_vals) if mm_scaler is not None else np.array(mm_vals)

        # Combined 11 features
        X_combined = np.hstack([std_scaled, mm_scaled])

        rf_pred_code = int(rf.predict(X_combined)[0])
        xgb_pred_code = int(xgb.predict(X_combined)[0])

        rf_category = CLASS_LABEL_MAP.get(rf_pred_code, "Balanced")
        xgb_category = CLASS_LABEL_MAP.get(xgb_pred_code, "Balanced")

        rf_proba = rf.predict_proba(X_combined)[0] if hasattr(rf, "predict_proba") else [0.33, 0.33, 0.33]

        probabilities = {
            CLASS_LABEL_MAP.get(i, f"Class {i}"): round(float(rf_proba[i]), 4)
            for i in range(len(rf_proba))
        }

        return {
            "random_forest_prediction": rf_category,
            "xgboost_prediction": xgb_category,
            "consensus_category": rf_category,
            "probabilities": probabilities,
            "confidence": round(float(np.max(rf_proba)), 4)
        }

ml_service = MLService()
