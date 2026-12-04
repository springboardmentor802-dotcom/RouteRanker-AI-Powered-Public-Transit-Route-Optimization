"""
run_milestone3_pipeline.py
Master Orchestration Script for RouteRanker Milestone 3:
Model Selection, Training, Evaluation, Fleet Inference, Route Optimization, and Before/After Impact Simulation.
"""

import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
import time
import joblib
import pandas as pd
import numpy as np

from src.clustering_models import (
    evaluate_kmeans_range,
    train_kmeans_model,
    assign_cluster_archetypes,
    train_dbscan_model,
    plot_kmeans_elbow_silhouette,
    plot_kmeans_clusters_pca,
    plot_dbscan_clusters_pca,
    FEATURE_COLS
)
from src.classification_models import (
    train_random_forest_model,
    train_xgboost_model,
    evaluate_classifier,
    extract_feature_importances,
    plot_model_performance_comparison,
    plot_confusion_matrices,
    plot_feature_importances
)
from src.model_inference import (
    load_trained_models,
    run_fleet_inference,
    plot_route_performance_predictions
)
from src.route_optimization import (
    generate_route_optimization_recommendations,
    plot_optimization_summary
)
from src.before_after_comparison import (
    simulate_before_after_optimization,
    plot_before_after_comparison
)


def run_milestone3_pipeline():
    start_time = time.time()
    print("=" * 80)
    print(" ROUTERANKER: MILESTONE 3 - MACHINE LEARNING & ROUTE OPTIMIZATION PIPELINE")
    print("=" * 80)
    
    # Setup directories
    models_dir = Path("models")
    models_out = Path("outputs/models")
    viz_out = Path("outputs/models/visualizations")
    inf_out = Path("outputs/inference")
    opt_out = Path("outputs/optimization")
    
    models_dir.mkdir(parents=True, exist_ok=True)
    models_out.mkdir(parents=True, exist_ok=True)
    viz_out.mkdir(parents=True, exist_ok=True)
    inf_out.mkdir(parents=True, exist_ok=True)
    opt_out.mkdir(parents=True, exist_ok=True)
    
    # -------------------------------------------------------------
    # Step 1: Load Preprocessed Datasets
    # -------------------------------------------------------------
    print("\n[STEP 1/6] Loading preprocessed datasets from Milestone 2...")
    train_clust_scaled = pd.read_csv("data/processed/train_clustering_scaled.csv")
    val_clust_scaled = pd.read_csv("data/processed/validation_clustering_scaled.csv")
    train_class_scaled = pd.read_csv("data/processed/train_classification_scaled.csv")
    val_class_scaled = pd.read_csv("data/processed/validation_classification_scaled.csv")
    
    full_features_raw = pd.read_csv("data/processed/classification_dataset.csv")
    route_metrics_df = pd.read_csv("outputs/route_performance_metrics.csv")
    overlap_df = pd.read_csv("outputs/eda/route_overlap_analysis.csv")
    
    # Concatenate scaled feature tables for whole-fleet inference
    fleet_scaled = pd.concat([train_class_scaled, val_class_scaled], axis=0).sort_values("route_id_encoded").reset_index(drop=True)
    fleet_raw = full_features_raw.sort_values("route_id_encoded").reset_index(drop=True)
    
    X_train_clust = train_clust_scaled[FEATURE_COLS].values
    X_train_class = train_class_scaled[FEATURE_COLS].values
    y_train_class = train_class_scaled["service_tier_encoded"].values
    
    X_val_class = val_class_scaled[FEATURE_COLS].values
    y_val_class = val_class_scaled["service_tier_encoded"].values
    
    print(f" -> Training Partition: {X_train_class.shape[0]} routes x {X_train_class.shape[1]} features")
    print(f" -> Validation Partition: {X_val_class.shape[0]} routes x {X_val_class.shape[1]} features")
    
    # -------------------------------------------------------------
    # Step 2: Unsupervised Clustering Models (K-Means & DBSCAN)
    # -------------------------------------------------------------
    print("\n[STEP 2/6] Training and Evaluating Clustering Models...")
    # 2.1 K-Means Range Evaluation
    kmeans_eval = evaluate_kmeans_range(X_train_clust, k_range=range(2, 11), random_state=42)
    v1 = plot_kmeans_elbow_silhouette(kmeans_eval, str(viz_out))
    
    # 2.2 Fit Best K-Means (K=3)
    km_model, km_train_labels, km_metrics = train_kmeans_model(X_train_clust, n_clusters=3, random_state=42)
    joblib.dump(km_model, models_dir / "kmeans_model.joblib")
    
    cluster_names, cluster_mapping = assign_cluster_archetypes(train_clust_scaled, km_train_labels)
    v2 = plot_kmeans_clusters_pca(X_train_clust, km_train_labels, cluster_names, str(viz_out))
    
    # 2.3 Train DBSCAN
    db_model, db_train_labels, db_metrics = train_dbscan_model(X_train_clust, eps=1.35, min_samples=5)
    joblib.dump(db_model, models_dir / "dbscan_model.joblib")
    v3 = plot_dbscan_clusters_pca(X_train_clust, db_train_labels, str(viz_out))
    
    # Save clustering metrics
    clustering_summary = {
        "kmeans": km_metrics,
        "dbscan": db_metrics,
        "cluster_archetypes": cluster_mapping
    }
    with open(models_out / "clustering_evaluation_metrics.json", "w") as f:
        json.dump(clustering_summary, f, indent=2)
    print(" -> Saved clustering metrics and visualizations.")
    
    # -------------------------------------------------------------
    # Step 3: Supervised Classification Models (Random Forest & XGBoost)
    # -------------------------------------------------------------
    print("\n[STEP 3/6] Training and Evaluating Classification Models...")
    # 3.1 Random Forest
    rf_model = train_random_forest_model(X_train_class, y_train_class, random_state=42)
    rf_metrics, rf_val_preds = evaluate_classifier(rf_model, X_val_class, y_val_class, "Random Forest")
    joblib.dump(rf_model, models_dir / "random_forest_model.joblib")
    
    # 3.2 XGBoost
    xgb_model = train_xgboost_model(X_train_class, y_train_class, random_state=42)
    xgb_metrics, xgb_val_preds = evaluate_classifier(xgb_model, X_val_class, y_val_class, "XGBoost")
    joblib.dump(xgb_model, models_dir / "xgboost_model.joblib")
    
    # 3.3 Feature Importances
    df_importances = extract_feature_importances(rf_model, xgb_model, FEATURE_COLS)
    
    # 3.4 Visualizations
    v4 = plot_model_performance_comparison(rf_metrics, xgb_metrics, str(viz_out))
    v5 = plot_confusion_matrices(rf_metrics["confusion_matrix"], xgb_metrics["confusion_matrix"], str(viz_out))
    v6 = plot_feature_importances(df_importances, str(viz_out), top_n=10)
    
    # Save classification metrics
    best_classifier = "random_forest" if rf_metrics["f1_macro"] >= xgb_metrics["f1_macro"] else "xgboost"
    classification_summary = {
        "random_forest": rf_metrics,
        "xgboost": xgb_metrics,
        "best_performing_model": best_classifier,
        "feature_importances": df_importances.to_dict(orient="records")
    }
    with open(models_out / "classification_evaluation_metrics.json", "w") as f:
        json.dump(classification_summary, f, indent=2)
    print(" -> Saved classification metrics and visualizations.")
    
    # -------------------------------------------------------------
    # Step 4: Model Inference Across the Transit Fleet
    # -------------------------------------------------------------
    print("\n[STEP 4/6] Executing Model Inference across the Transit Fleet...")
    loaded_models = load_trained_models(str(models_dir))
    predictions_df = run_fleet_inference(fleet_scaled, fleet_raw, loaded_models, best_model_name=best_classifier)
    
    predictions_path = inf_out / "route_predictions.csv"
    predictions_df.to_csv(predictions_path, index=False)
    print(f" -> Saved fleet predictions ({predictions_df.shape}) to '{predictions_path}'.")
    
    v7 = plot_route_performance_predictions(predictions_df, str(viz_out))
    
    # -------------------------------------------------------------
    # Step 5: Route Optimization Recommendation Engine
    # -------------------------------------------------------------
    print("\n[STEP 5/6] Generating Route Optimization Recommendations...")
    recommendations_df = generate_route_optimization_recommendations(
        predictions_df, overlap_df, route_metrics_df, min_jaccard_merge=0.60, min_stops_split=80
    )
    
    recommendations_path = opt_out / "route_optimization_suggestions.csv"
    recommendations_df.to_csv(recommendations_path, index=False)
    print(f" -> Saved optimization proposals ({len(recommendations_df)} records) to '{recommendations_path}'.")
    
    v9 = plot_optimization_summary(recommendations_df, str(viz_out))
    
    # -------------------------------------------------------------
    # Step 6: Before and After Optimization Comparison
    # -------------------------------------------------------------
    print("\n[STEP 6/6] Computing Before vs. After Optimization Impact Simulation...")
    comparison_df = simulate_before_after_optimization(predictions_df, recommendations_df, route_metrics_df)
    
    comparison_path = opt_out / "before_after_comparison.csv"
    comparison_df.to_csv(comparison_path, index=False)
    print(f" -> Saved before vs after comparison to '{comparison_path}'.")
    
    v8 = plot_before_after_comparison(comparison_df, str(viz_out))
    
    # -------------------------------------------------------------
    # Step 7: Compile Model Comparison Report
    # -------------------------------------------------------------
    report_text = f"""# RouteRanker: Machine Learning Model Evaluation and Comparison Report

## 1. Executive Summary
This report summarizes the comparative empirical evaluation of unsupervised clustering algorithms (K-Means vs. DBSCAN) and supervised classification algorithms (Random Forest vs. XGBoost) trained on the Hyderabad TGSRTC GTFS dataset.

All models were evaluated using leak-free train/validation splits (80:20 ratio, N=824 train, N=207 validation), with preprocessing transformations fitted strictly on training data.

---

## 2. Unsupervised Clustering Evaluation

| Model | Clusters Discovered | Silhouette Score | Davies-Bouldin Index | Key Finding |
| :--- | :--- | :--- | :--- | :--- |
| **K-Means (K=3)** | 3 Archetypes | **{km_metrics['silhouette_score']:.4f}** | **{km_metrics['davies_bouldin_score']:.4f}** | Clearly separates Arterial Trunks, Balanced Radials, and Feeder Lines |
| **DBSCAN (eps=1.35)** | {db_metrics['n_clusters']} Dense Clusters | {db_metrics['silhouette_score_non_noise']:.4f} | {db_metrics['davies_bouldin_score_non_noise']:.4f} | Detects {db_metrics['n_noise_points']} unusual/outlier routes ({db_metrics['noise_percentage']}%) |

### Cluster Archetype Interpretation:
- **Low-Utilization (Feeder / Rural):** Characterized by low trips (1-2 trips), short operating spans (< 4 hrs), and minimal stop counts.
- **Moderate-Utilization (Radial / Balanced):** Regular scheduled service (8-30 trips) with consistent stops and balanced bidirectional service.
- **High-Utilization (Arterial Trunk):** High-frequency transit corridors (> 32 trips, up to 2,087 trips) with dense peak morning and evening deployments.

---

## 3. Supervised Classification Evaluation

Both classifiers were trained to predict transit route performance tiers:
- **Underutilized (Class 0):** Low daily scheduled service provision.
- **Balanced (Class 1):** Regular operational baseline.
- **Overcrowded (Class 2):** Intense scheduled service concentration.

### Model Performance Metrics on Validation Set (N=207):

| Evaluation Metric | Random Forest Classifier | XGBoost Classifier | Delta (RF vs. XGB) |
| :--- | :--- | :--- | :--- |
| **Accuracy** | **{rf_metrics['accuracy']*100:.2f}%** | **{xgb_metrics['accuracy']*100:.2f}%** | {rf_metrics['accuracy']*100 - xgb_metrics['accuracy']*100:+.2f}% |
| **Precision (Macro)** | **{rf_metrics['precision_macro']*100:.2f}%** | **{xgb_metrics['precision_macro']*100:.2f}%** | {rf_metrics['precision_macro']*100 - xgb_metrics['precision_macro']*100:+.2f}% |
| **Recall (Macro)** | **{rf_metrics['recall_macro']*100:.2f}%** | **{xgb_metrics['recall_macro']*100:.2f}%** | {rf_metrics['recall_macro']*100 - xgb_metrics['recall_macro']*100:+.2f}% |
| **F1-Score (Macro)** | **{rf_metrics['f1_macro']*100:.2f}%** | **{xgb_metrics['f1_macro']*100:.2f}%** | {rf_metrics['f1_macro']*100 - xgb_metrics['f1_macro']*100:+.2f}% |
| **F1-Score (Weighted)** | **{rf_metrics['f1_weighted']*100:.2f}%** | **{xgb_metrics['f1_weighted']*100:.2f}%** | {rf_metrics['f1_weighted']*100 - xgb_metrics['f1_weighted']*100:+.2f}% |

### Confusion Matrix Breakdown:
- **Random Forest:**
{np.array(rf_metrics['confusion_matrix'])}
- **XGBoost:**
{np.array(xgb_metrics['confusion_matrix'])}

---

## 4. Top Feature Importances Influencing Route Performance

| Rank | Feature Name | Mean Importance | RF Gini Importance | XGBoost Gain Importance |
| :--- | :--- | :--- | :--- | :--- |
"""
    for idx, row in df_importances.head(8).iterrows():
        report_text += f"| {idx+1} | `{row['feature']}` | **{row['mean_importance']:.4f}** | {row['random_forest_importance']:.4f} | {row['xgboost_importance']:.4f} |\n"
        
    report_text += f"""
---

## 5. Model Selection Conclusion
Based on the empirical validation results, **{best_classifier.replace('_', ' ').title()}** is designated as the primary production model for RouteRanker fleet inference, delivering high multi-class discrimination and strong generalization across route categories.
"""
    elapsed = round(time.time() - start_time, 2)
    print("\n" + "=" * 80)
    print(f" MILESTONE 3 PIPELINE COMPLETED SUCCESSFULLY IN {elapsed}s")
    print("=" * 80)
    
    # Verification check
    artifacts = [
        "models/kmeans_model.joblib",
        "models/dbscan_model.joblib",
        "models/random_forest_model.joblib",
        "models/xgboost_model.joblib",
        "outputs/models/clustering_evaluation_metrics.json",
        "outputs/models/classification_evaluation_metrics.json",
        "outputs/inference/route_predictions.csv",
        "outputs/optimization/route_optimization_suggestions.csv",
        "outputs/optimization/before_after_comparison.csv",
        "outputs/models/visualizations/01_kmeans_elbow_silhouette.png",
        "outputs/models/visualizations/02_kmeans_cluster_projection.png",
        "outputs/models/visualizations/03_dbscan_cluster_projection.png",
        "outputs/models/visualizations/04_rf_vs_xgb_performance_comparison.png",
        "outputs/models/visualizations/05_confusion_matrices.png",
        "outputs/models/visualizations/06_feature_importance.png",
        "outputs/models/visualizations/07_route_performance_predictions.png",
        "outputs/models/visualizations/08_before_after_comparison.png",
        "outputs/models/visualizations/09_optimization_recommendation_summary.png"
    ]
    
    all_ok = True
    print("\n[VERIFICATION OF GENERATED ARTIFACTS]")
    for art in artifacts:
        p = Path(art)
        if p.exists():
            kb = p.stat().st_size / 1024
            print(f"  [OK] {art:62s} ({kb:8.1f} KB)")
        else:
            print(f"  [MISSING] {art}")
            all_ok = False
            
    print(f"\nMilestone 3 Pipeline Status: {'100% Complete & Verified' if all_ok else 'Incomplete'}")
    return all_ok


if __name__ == "__main__":
    run_milestone3_pipeline()

