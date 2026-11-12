"""
dataset_preparation.py
Module for normalizing features, constructing ML-ready clustering and classification datasets,
and performing train-validation splits without data leakage for RouteRanker.
Covers Week 4 Tasks 9, 10, 11, and 12.
"""

from pathlib import Path
from typing import Dict, Any, Tuple, List
import json
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, MinMaxScaler


# Features targeted for standard scaling (continuous metrics with approximate normal / skewed distributions)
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

# Features targeted for min-max scaling (naturally bounded ratio indicators)
MINMAX_FEATURES = [
    "peak_service_ratio",
    "direction_balance_ratio"
]

ALL_MODEL_FEATURES = STANDARD_FEATURES + MINMAX_FEATURES


def prepare_clustering_dataset(route_features: pd.DataFrame, output_dir: str = "data/processed") -> pd.DataFrame:
    """Prepare unscaled route-level clustering dataset with identifier metadata.
    
    Targeted algorithms: K-Means, DBSCAN, Agglomerative Hierarchical Clustering.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    cols = ["route_id", "route_long_name", "route_id_encoded"] + ALL_MODEL_FEATURES
    clustering_df = route_features[cols].copy()
    
    clustering_path = out_path / "clustering_dataset.csv"
    clustering_df.to_csv(clustering_path, index=False)
    print(f"[DATASET PREP] Saved clustering dataset ({clustering_df.shape}) to '{clustering_path}'.")
    return clustering_df


def prepare_classification_dataset(
    route_features: pd.DataFrame,
    output_dir: str = "data/processed"
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Derive explainable service tier categories based on empirical scheduled frequency distributions.
    
    Service Tier Definitions:
      - Low Scheduled Service: total_trips <= 25th percentile (1 to 2 trips)
      - Medium Scheduled Service: 25th < total_trips < 75th percentile (3 to 31 trips)
      - High Scheduled Service: total_trips >= 75th percentile (>= 32 trips)
      
    DATASET LIMITATION NOTICE:
    These tiers classify scheduled operational provision in the timetable.
    They do NOT represent actual passenger demand, vehicle occupancy, or passenger crowding.
    """
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    classification_df = route_features.copy()
    
    q25 = float(classification_df["total_trips"].quantile(0.25))
    q75 = float(classification_df["total_trips"].quantile(0.75))
    
    def assign_category(trips: int) -> Tuple[str, int]:
        if trips >= q75:
            return "High Scheduled Service", 2
        elif trips > q25:
            return "Medium Scheduled Service", 1
        else:
            return "Low Scheduled Service", 0
            
    tier_info = classification_df["total_trips"].apply(assign_category)
    classification_df["service_tier"] = [t[0] for t in tier_info]
    classification_df["service_tier_encoded"] = [t[1] for t in tier_info]
    
    cols = ["route_id", "route_long_name", "route_id_encoded"] + ALL_MODEL_FEATURES + ["service_tier", "service_tier_encoded"]
    classification_df = classification_df[cols].copy()
    
    class_path = out_path / "classification_dataset.csv"
    classification_df.to_csv(class_path, index=False)
    
    tier_counts = classification_df["service_tier"].value_counts().to_dict()
    tier_metadata = {
        "thresholds": {
            "low_service_max_trips": q25,
            "high_service_min_trips": q75
        },
        "class_distribution": tier_counts,
        "class_mapping": {
            0: "Low Scheduled Service",
            1: "Medium Scheduled Service",
            2: "High Scheduled Service"
        },
        "disclaimer": "Labels classify scheduled timetable trip frequency only; not passenger demand."
    }
    
    print(f"[DATASET PREP] Saved classification dataset ({classification_df.shape}) with distribution: {tier_counts}.")
    return classification_df, tier_metadata


def split_and_scale_datasets(
    clustering_df: pd.DataFrame,
    classification_df: pd.DataFrame,
    output_dir: str = "data/processed",
    random_state: int = 42
) -> Dict[str, Any]:
    """Execute stratified 80:20 train-validation splits and fit scalers strictly on training data.
    
    Data Leakage Prevention:
      StandardScaler and MinMaxScaler are fitted ONLY on train splits.
      Validation splits are transformed using the fitted training parameters.
    """
    out_path = Path(output_dir)
    scaler_dir = out_path / "scalers"
    scaler_dir.mkdir(parents=True, exist_ok=True)
    
    # -------------------------------------------------------------
    # 1. Clustering Split (Unsupervised - 80:20)
    # -------------------------------------------------------------
    train_clust, val_clust = train_test_split(
        clustering_df, test_size=0.20, random_state=random_state, shuffle=True
    )
    
    train_clust_path = out_path / "train_clustering.csv"
    val_clust_path = out_path / "validation_clustering.csv"
    train_clust.to_csv(train_clust_path, index=False)
    val_clust.to_csv(val_clust_path, index=False)
    
    # -------------------------------------------------------------
    # 2. Classification Split (Stratified 80:20)
    # -------------------------------------------------------------
    train_class, val_class = train_test_split(
        classification_df, test_size=0.20, random_state=random_state,
        shuffle=True, stratify=classification_df["service_tier_encoded"]
    )
    
    train_class_path = out_path / "train_classification.csv"
    val_class_path = out_path / "validation_classification.csv"
    train_class.to_csv(train_class_path, index=False)
    val_class.to_csv(val_class_path, index=False)
    
    # -------------------------------------------------------------
    # 3. Fit Scalers on Training Data ONLY
    # -------------------------------------------------------------
    print("[DATASET PREP] Fitting StandardScaler and MinMaxScaler on training partition only...")
    std_scaler = StandardScaler()
    mm_scaler = MinMaxScaler()
    
    # Fit on training features
    std_scaler.fit(train_class[STANDARD_FEATURES])
    mm_scaler.fit(train_class[MINMAX_FEATURES])
    
    # Save fitted scaler objects
    joblib.dump(std_scaler, scaler_dir / "standard_scaler.joblib")
    joblib.dump(mm_scaler, scaler_dir / "minmax_scaler.joblib")
    
    # -------------------------------------------------------------
    # 4. Transform Training and Validation Partitions
    # -------------------------------------------------------------
    def apply_scaling(df: pd.DataFrame) -> pd.DataFrame:
        df_scaled = df.copy()
        scaled_std = std_scaler.transform(df[STANDARD_FEATURES])
        scaled_mm = mm_scaler.transform(df[MINMAX_FEATURES])
        
        for idx, col in enumerate(STANDARD_FEATURES):
            df_scaled[col] = np.round(scaled_std[:, idx], 4)
        for idx, col in enumerate(MINMAX_FEATURES):
            df_scaled[col] = np.round(scaled_mm[:, idx], 4)
            
        return df_scaled
        
    train_clust_scaled = apply_scaling(train_clust)
    val_clust_scaled = apply_scaling(val_clust)
    train_class_scaled = apply_scaling(train_class)
    val_class_scaled = apply_scaling(val_class)
    
    # Save scaled versions
    train_clust_scaled.to_csv(out_path / "train_clustering_scaled.csv", index=False)
    val_clust_scaled.to_csv(out_path / "validation_clustering_scaled.csv", index=False)
    train_class_scaled.to_csv(out_path / "train_classification_scaled.csv", index=False)
    val_class_scaled.to_csv(out_path / "validation_classification_scaled.csv", index=False)
    
    # Feature Metadata
    feature_metadata = {
        "features": {
            "all_features": ALL_MODEL_FEATURES,
            "standard_scaled": STANDARD_FEATURES,
            "minmax_scaled": MINMAX_FEATURES,
            "identifiers": ["route_id", "route_long_name", "route_id_encoded"],
            "targets": ["service_tier", "service_tier_encoded"]
        },
        "scaler_parameters": {
            "standard_scaler": {
                "means": {col: float(m) for col, m in zip(STANDARD_FEATURES, std_scaler.mean_)},
                "variances": {col: float(v) for col, v in zip(STANDARD_FEATURES, std_scaler.var_)}
            },
            "minmax_scaler": {
                "data_min": {col: float(m) for col, m in zip(MINMAX_FEATURES, mm_scaler.data_min_)},
                "data_max": {col: float(m) for col, m in zip(MINMAX_FEATURES, mm_scaler.data_max_)}
            }
        },
        "dataset_shapes": {
            "total_routes": len(classification_df),
            "train_clustering": list(train_clust.shape),
            "val_clustering": list(val_clust.shape),
            "train_classification": list(train_class.shape),
            "val_classification": list(val_class.shape)
        },
        "train_validation_ratio": "80:20",
        "random_state": random_state
    }
    
    with open(out_path / "feature_metadata.json", "w") as f:
        json.dump(feature_metadata, f, indent=2)
        
    print(f"[DATASET PREP] Datasets partitioned and scaled successfully.")
    print(f"  Train: {train_class.shape[0]} routes (80%), Validation: {val_class.shape[0]} routes (20%).")
    return feature_metadata

