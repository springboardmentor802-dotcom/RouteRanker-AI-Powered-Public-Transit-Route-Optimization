"""
classification_models.py
Module for supervised route performance classification using Random Forest and XGBoost.
Predicts transparent proxy categories: Underutilized, Balanced, and Overcrowded.
Includes comprehensive multi-class evaluation, feature importance attribution, and visual comparisons.
Covers Week 5 Task 2 and Evaluation.
"""

from pathlib import Path
from typing import Dict, Any, Tuple, List
import json
import joblib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)
import xgboost as xgb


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

CLASS_NAMES = ["Underutilized", "Balanced", "Overcrowded"]
CLASS_MAPPING = {
    0: "Underutilized",
    1: "Balanced",
    2: "Overcrowded"
}


def train_random_forest_model(
    X_train: np.ndarray,
    y_train: np.ndarray,
    random_state: int = 42
) -> RandomForestClassifier:
    """Train Random Forest Classifier with balanced class weights and regularized tree depth."""
    print("[CLASSIFICATION] Training Random Forest Classifier...")
    rf = RandomForestClassifier(
        n_estimators=150,
        max_depth=8,
        min_samples_split=4,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=random_state,
        n_jobs=-1
    )
    rf.fit(X_train, y_train)
    return rf


def train_xgboost_model(
    X_train: np.ndarray,
    y_train: np.ndarray,
    random_state: int = 42
) -> xgb.XGBClassifier:
    """Train XGBoost Multi-Class Classifier with tree gradient boosting."""
    print("[CLASSIFICATION] Training XGBoost Classifier...")
    xgb_model = xgb.XGBClassifier(
        n_estimators=150,
        max_depth=5,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        objective="multi:softprob",
        eval_metric="mlogloss",
        random_state=random_state,
        n_jobs=-1
    )
    xgb_model.fit(X_train, y_train)
    return xgb_model


def evaluate_classifier(
    model: Any,
    X_val: np.ndarray,
    y_val: np.ndarray,
    model_name: str
) -> Dict[str, Any]:
    """Compute comprehensive classification evaluation metrics on validation partition."""
    y_pred = model.predict(X_val)
    
    acc = round(float(accuracy_score(y_val, y_pred)), 4)
    prec_macro = round(float(precision_score(y_val, y_pred, average="macro", zero_division=0)), 4)
    rec_macro = round(float(recall_score(y_val, y_pred, average="macro", zero_division=0)), 4)
    f1_macro = round(float(f1_score(y_val, y_pred, average="macro", zero_division=0)), 4)
    f1_weighted = round(float(f1_score(y_val, y_pred, average="weighted", zero_division=0)), 4)
    
    cm = confusion_matrix(y_val, y_pred)
    report_dict = classification_report(y_val, y_pred, target_names=CLASS_NAMES, output_dict=True)
    
    metrics = {
        "model_name": model_name,
        "accuracy": acc,
        "precision_macro": prec_macro,
        "recall_macro": rec_macro,
        "f1_macro": f1_macro,
        "f1_weighted": f1_weighted,
        "confusion_matrix": cm.tolist(),
        "per_class_metrics": {
            cls_name: {
                "precision": round(float(report_dict[cls_name]["precision"]), 4),
                "recall": round(float(report_dict[cls_name]["recall"]), 4),
                "f1_score": round(float(report_dict[cls_name]["f1-score"]), 4),
                "support": int(report_dict[cls_name]["support"])
            }
            for cls_name in CLASS_NAMES
        }
    }
    
    print(f"[CLASSIFICATION] {model_name:18s} -> Accuracy: {acc*100:.2f}%, F1 (Macro): {f1_macro*100:.2f}%, F1 (Weighted): {f1_weighted*100:.2f}%")
    return metrics, y_pred


def extract_feature_importances(
    rf_model: RandomForestClassifier,
    xgb_model: xgb.XGBClassifier,
    feature_names: List[str] = FEATURE_COLS
) -> pd.DataFrame:
    """Extract and rank feature importances from Random Forest and XGBoost models."""
    rf_imp = rf_model.feature_importances_
    xgb_imp = xgb_model.feature_importances_
    
    df_imp = pd.DataFrame({
        "feature": feature_names,
        "random_forest_importance": rf_imp,
        "xgboost_importance": xgb_imp
    })
    
    # Calculate composite average importance rank
    df_imp["mean_importance"] = (df_imp["random_forest_importance"] + df_imp["xgboost_importance"]) / 2.0
    df_imp = df_imp.sort_values(by="mean_importance", ascending=False).reset_index(drop=True)
    return df_imp


# =====================================================================
# Visualizations
# =====================================================================

def plot_model_performance_comparison(
    rf_metrics: Dict[str, Any],
    xgb_metrics: Dict[str, Any],
    output_dir: str = "outputs/models/visualizations"
) -> str:
    """Generate comparative grouped bar chart for Random Forest vs. XGBoost across standard metrics."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    metrics_list = ["Accuracy", "Precision (Macro)", "Recall (Macro)", "F1-Score (Macro)", "F1-Score (Weighted)"]
    rf_vals = [
        rf_metrics["accuracy"] * 100,
        rf_metrics["precision_macro"] * 100,
        rf_metrics["recall_macro"] * 100,
        rf_metrics["f1_macro"] * 100,
        rf_metrics["f1_weighted"] * 100
    ]
    xgb_vals = [
        xgb_metrics["accuracy"] * 100,
        xgb_metrics["precision_macro"] * 100,
        xgb_metrics["recall_macro"] * 100,
        xgb_metrics["f1_macro"] * 100,
        xgb_metrics["f1_weighted"] * 100
    ]
    
    x = np.arange(len(metrics_list))
    width = 0.35
    
    fig, ax = plt.subplots(figsize=(12, 6))
    bars1 = ax.bar(x - width/2, rf_vals, width, label="Random Forest Classifier", color="#2563eb", edgecolor="#1e293b")
    bars2 = ax.bar(x + width/2, xgb_vals, width, label="XGBoost Classifier", color="#f97316", edgecolor="#1e293b")
    
    for bar in list(bars1) + list(bars2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 1.2, f"{h:.1f}%",
                ha="center", va="bottom", fontsize=9, fontweight="bold")
        
    ax.set_ylabel("Score (%)", fontweight="bold")
    ax.set_title("RouteRanker: Model Performance Comparison on Validation Set (Random Forest vs. XGBoost)", fontweight="bold", pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics_list, fontweight="bold")
    ax.set_ylim(0, 115)
    ax.legend(loc="upper right", frameon=True, fontsize=10.5)
    
    plt.tight_layout()
    file_path = out_path / "04_rf_vs_xgb_performance_comparison.png"
    plt.savefig(file_path, dpi=300)
    plt.close()
    return str(file_path)


def plot_confusion_matrices(
    rf_cm: List[List[int]],
    xgb_cm: List[List[int]],
    output_dir: str = "outputs/models/visualizations"
) -> str:
    """Generate side-by-side annotated confusion matrix heatmaps."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5))
    
    sns.heatmap(
        np.array(rf_cm), annot=True, fmt="d", cmap="Blues",
        xticklabels=CLASS_NAMES, yticklabels=CLASS_NAMES,
        linewidths=0.5, linecolor="#cbd5e1", ax=ax1, cbar=False
    )
    ax1.set_title("Random Forest Confusion Matrix", fontweight="bold", pad=12)
    ax1.set_xlabel("Predicted Class", fontweight="bold")
    ax1.set_ylabel("True Class", fontweight="bold")
    
    sns.heatmap(
        np.array(xgb_cm), annot=True, fmt="d", cmap="Oranges",
        xticklabels=CLASS_NAMES, yticklabels=CLASS_NAMES,
        linewidths=0.5, linecolor="#cbd5e1", ax=ax2, cbar=False
    )
    ax2.set_title("XGBoost Confusion Matrix", fontweight="bold", pad=12)
    ax2.set_xlabel("Predicted Class", fontweight="bold")
    ax2.set_ylabel("True Class", fontweight="bold")
    
    fig.suptitle("RouteRanker: Validation Confusion Matrices across Performance Proxy Tiers", fontsize=14, fontweight="bold")
    plt.tight_layout()
    
    file_path = out_path / "05_confusion_matrices.png"
    plt.savefig(file_path, dpi=300)
    plt.close()
    return str(file_path)


def plot_feature_importances(
    df_imp: pd.DataFrame,
    output_dir: str = "outputs/models/visualizations",
    top_n: int = 10
) -> str:
    """Plot horizontal comparative bar chart for top features influencing route performance."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    top_df = df_imp.head(top_n).sort_values(by="mean_importance", ascending=True)
    
    y = np.arange(len(top_df))
    height = 0.38
    
    fig, ax = plt.subplots(figsize=(12, 7))
    bars1 = ax.barh(y - height/2, top_df["random_forest_importance"], height, label="Random Forest (Gini Importance)", color="#2563eb", edgecolor="#1e293b")
    bars2 = ax.barh(y + height/2, top_df["xgboost_importance"], height, label="XGBoost (Gain Importance)", color="#f97316", edgecolor="#1e293b")
    
    ax.set_yticks(y)
    ax.set_yticklabels(top_df["feature"], fontweight="bold")
    ax.set_xlabel("Relative Importance Metric", fontweight="bold")
    ax.set_title("RouteRanker: Top Feature Importances Influencing Route Performance Classification", fontweight="bold", pad=15)
    ax.legend(loc="lower right", frameon=True, fontsize=10.5)
    
    plt.tight_layout()
    file_path = out_path / "06_feature_importance.png"
    plt.savefig(file_path, dpi=300)
    plt.close()
    return str(file_path)

