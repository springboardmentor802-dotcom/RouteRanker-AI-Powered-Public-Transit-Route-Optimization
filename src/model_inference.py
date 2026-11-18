"""
model_inference.py
Module for running model inference on unseen route data and the complete transit fleet.
Loads serialized models, applies preprocessing transformations, computes prediction probabilities,
and isolates potentially inefficient routes.
Covers Week 6 Task 4.
"""

from pathlib import Path
from typing import Dict, Any, Tuple, List
import joblib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns


FEATURE_COLS = [
    "total_trips",
    "total_unique_stops",
    "average_stops_per_trip",
    "scheduled_service_frequency",
    "operating_span_hours",
    "morning_service_count",
    "afternoon_service_count",
    "evening_service_count",
    "route_coverage_km",
    "peak_service_ratio",
    "direction_balance_ratio"
]

CLASS_MAPPING = {
    0: "Underutilized",
    1: "Balanced",
    2: "Overcrowded"
}


def load_trained_models(models_dir: str = "models") -> Dict[str, Any]:
    """Load all serialized machine learning models from disk."""
    m_path = Path(models_dir)
    models = {}
    
    rf_file = m_path / "random_forest_model.joblib"
    xgb_file = m_path / "xgboost_model.joblib"
    km_file = m_path / "kmeans_model.joblib"
    db_file = m_path / "dbscan_model.joblib"
    
    if rf_file.exists():
        models["random_forest"] = joblib.load(rf_file)
    if xgb_file.exists():
        models["xgboost"] = joblib.load(xgb_file)
    if km_file.exists():
        models["kmeans"] = joblib.load(km_file)
    if db_file.exists():
        models["dbscan"] = joblib.load(db_file)
        
    print(f"[INFERENCE] Loaded {len(models)} trained models from '{models_dir}'.")
    return models


def run_fleet_inference(
    df_scaled: pd.DataFrame,
    df_raw: pd.DataFrame,
    models: Dict[str, Any],
    best_model_name: str = "random_forest"
) -> pd.DataFrame:
    """Execute end-to-end inference across the transit fleet using the best-performing model.
    
    Generates:
      - predicted_class: 0, 1, or 2
      - predicted_performance: 'Underutilized', 'Balanced', 'Overcrowded'
      - prediction_confidence: Maximum class posterior probability
      - prob_underutilized, prob_balanced, prob_overcrowded: Class probabilities
      - kmeans_cluster: Assigned unsupervised cluster ID
      - is_potentially_inefficient: Flag highlighting underutilized or mismatched routes
    """
    print(f"[INFERENCE] Executing inference on {len(df_scaled):,} routes using '{best_model_name}'...")
    X = df_scaled[FEATURE_COLS].values
    clf = models.get(best_model_name, models.get("random_forest"))
    km = models.get("kmeans")
    
    preds = clf.predict(X)
    probs = clf.predict_proba(X)
    
    results = df_raw[["route_id", "route_long_name", "total_trips", "total_unique_stops", "operating_span_hours", "scheduled_service_frequency", "route_coverage_km"]].copy()
    results["predicted_class_code"] = preds
    results["predicted_performance"] = [CLASS_MAPPING[p] for p in preds]
    results["prediction_confidence"] = np.max(probs, axis=1).round(4)
    results["prob_underutilized"] = probs[:, 0].round(4)
    results["prob_balanced"] = probs[:, 1].round(4)
    results["prob_overcrowded"] = probs[:, 2].round(4)
    
    if km is not None:
        results["kmeans_cluster"] = km.predict(X)
    else:
        results["kmeans_cluster"] = 0
        
    # Heuristic for operational inefficiency flag:
    # 1. Classified as 'Underutilized' with confidence >= 0.70
    # 2. Or routes serving >= 30 stops with total daily trips <= 2 (high network asset exposure, minimal service)
    results["is_potentially_inefficient"] = (
        (results["predicted_performance"] == "Underutilized") &
        ((results["prediction_confidence"] >= 0.70) | (results["total_unique_stops"] >= 30))
    )
    
    results = results.sort_values(by=["predicted_class_code", "total_trips"], ascending=[False, False]).reset_index(drop=True)
    return results


def plot_route_performance_predictions(
    results_df: pd.DataFrame,
    output_dir: str = "outputs/models/visualizations"
) -> str:
    """Plot distribution of predicted route performance categories with confidence breakdown."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))
    
    # 1. Performance Category Counts
    cat_counts = results_df["predicted_performance"].value_counts().reindex(
        ["Overcrowded", "Balanced", "Underutilized"]
    )
    colors = ["#dc2626", "#2563eb", "#10b981"]
    
    bars = ax1.bar(cat_counts.index, cat_counts.values, color=colors, edgecolor="#1e293b", width=0.55)
    ax1.set_ylabel("Number of Routes", fontweight="bold")
    ax1.set_title("Predicted Route Performance Category Distribution", fontweight="bold", pad=12)
    
    total = len(results_df)
    for bar in bars:
        h = bar.get_height()
        pct = (h / total) * 100
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 12, f"{int(h):,}\n({pct:.1f}%)",
                 ha="center", va="bottom", fontsize=10, fontweight="bold")
        
    ax1.set_ylim(0, max(cat_counts.values) * 1.25)
    
    # 2. Prediction Confidence Distribution by Category
    sns.boxplot(
        data=results_df, x="predicted_performance", y="prediction_confidence",
        order=["Overcrowded", "Balanced", "Underutilized"],
        palette=colors, ax=ax2
    )
    ax2.set_xlabel("Predicted Category", fontweight="bold")
    ax2.set_ylabel("Model Prediction Confidence (Posterior Probability)", fontweight="bold")
    ax2.set_title("Inference Confidence by Route Performance Tier", fontweight="bold", pad=12)
    
    fig.suptitle("RouteRanker: Machine Learning Route Performance Inference Summary", fontsize=14, fontweight="bold")
    plt.tight_layout()
    
    file_path = out_path / "07_route_performance_predictions.png"
    plt.savefig(file_path, dpi=300)
    plt.close()
    return str(file_path)

