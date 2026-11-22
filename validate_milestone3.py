
import pandas as pd
import numpy as np
import joblib
from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"

results = []

def check(description, condition):
    status = "PASS" if condition else "FAIL"

    results.append({
        "validation": description,
        "status": status
    })

    print(f"{description}: {status}")


# 1. Model file validation
print("\nMODEL FILE VALIDATION")

model_files = [
    "kmeans_model.pkl",
    "kmeans_scaler.pkl",
    "dbscan_model.pkl",
    "dbscan_scaler.pkl",
    "random_forest_model.pkl",
    "xgboost_model.pkl",
    "tuned_random_forest_model.pkl",
    "tuned_xgboost_model.pkl"
]

for file in model_files:
    path = MODEL_DIR / file

    check(
        f"{file} exists",
        path.exists() and path.stat().st_size > 0
    )


# 2. Clustering validation
print("\nCLUSTERING MODEL VALIDATION")

kmeans = pd.read_csv(
    REPORT_DIR / "kmeans_validation_predictions.csv"
)

dbscan = pd.read_csv(
    REPORT_DIR / "dbscan_route_clusters.csv"
)

check(
    "K-Means validation records",
    len(kmeans) == 887
)

check(
    "K-Means three clusters",
    kmeans["predicted_cluster"].nunique() == 3
)

check(
    "DBSCAN route records",
    len(dbscan) == 4434
)

check(
    "DBSCAN noise records identified",
    (dbscan["cluster"] == -1).any()
)


# 3. Classification validation
print("\nCLASSIFICATION MODEL VALIDATION")

train = pd.read_csv(
    DATA_DIR / "classification_train.csv",
    dtype={"route_id": str}
)

val = pd.read_csv(
    DATA_DIR / "classification_validation.csv",
    dtype={"route_id": str}
)

tuned = pd.read_csv(
    REPORT_DIR / "tuned_classification_comparison.csv"
)

check(
    "Classification training records",
    len(train) == 25323
)

check(
    "Classification validation records",
    len(val) == 6329
)

check(
    "No training and validation route overlap",
    not (
        set(train["route_id"])
        & set(val["route_id"])
    )
)

check(
    "Both classification models evaluated",
    set(tuned["model"]) == {
        "Random Forest", "XGBoost"
    }
)

best = tuned.loc[
    tuned["cv_f1_score"].idxmax()
]

selected_model = best["model"]

check(
    "Selected model is XGBoost",
    selected_model == "XGBoost"
)

saved = joblib.load(
    MODEL_DIR / "tuned_xgboost_model.pkl"
)

model = saved["model"]
threshold = saved["threshold"]
features = saved["features"]

check(
    "Selected threshold matches report",
    np.isclose(threshold, best["threshold"])
)

probabilities = model.predict_proba(
    val[features]
)[:, 1]

predictions = (
    probabilities >= threshold
).astype(int)

y_val = val["target"]

metrics = {
    "accuracy": accuracy_score(y_val, predictions),

    "precision": precision_score(
        y_val, predictions, zero_division=0
    ),

    "recall": recall_score(
        y_val, predictions, zero_division=0
    ),

    "f1_score": f1_score(
        y_val, predictions, zero_division=0
    )
}

for metric, value in metrics.items():
    check(
        f"Selected model {metric} verified",
        np.isclose(
            value, best[metric], atol=0.0001
        )
    )


# 4. Inference validation
print("\nINFERENCE VALIDATION")

inference = pd.read_csv(
    REPORT_DIR / "passenger_inference_results.csv",
    dtype={"route_id": str}
)

check(
    "Inference record count",
    len(inference) == len(val)
)

check(
    "Inference routes unseen during training",
    not (
        set(train["route_id"])
        & set(inference["route_id"])
    )
)

check(
    "Inference matches validation route-hours",
    inference[["route_id", "hour"]].reset_index(drop=True)
    .equals(
        val[["route_id", "hour"]].reset_index(drop=True)
    )
)

expected_status = np.where(
    predictions == 1,
    "Overcrowded",
    "Balanced"
)

check(
    "Inference predictions match trained model",
    np.array_equal(
        inference["predicted_status"].to_numpy(),
        expected_status
    )
)

predicted_overcrowded = (
    inference["predicted_status"] == "Overcrowded"
).sum()

predicted_balanced = (
    inference["predicted_status"] == "Balanced"
).sum()

check(
    "Predicted overcrowding records",
    predicted_overcrowded == 88
)


# 5. Optimization validation
print("\nOPTIMIZATION VALIDATION")

opt = pd.read_csv(
    REPORT_DIR / "passenger_optimization_results.csv",
    dtype={"route_id": str}
)

comparison = pd.read_csv(
    REPORT_DIR / "passenger_optimization_comparison.csv"
)

check(
    "Optimization record count",
    len(opt) == 31652
)

check(
    "No duplicate optimization route-hours",
    not opt.duplicated(["route_id", "hour"]).any()
)

check(
    "Estimated passenger journeys retained",
    np.isclose(
        opt["estimated_hourly_passengers"].sum(),
        3310000,
        rtol=0,
        atol=0.01
    )
)

check(
    "No reduction in existing service slots",
    (
        opt["optimized_trip_slots"]
        >= opt["hourly_trip_count"]
    ).all()
)

check(
    "Additional trip slot calculations",
    np.allclose(
        opt["additional_trip_slots"],
        opt["optimized_trip_slots"]
        - opt["hourly_trip_count"]
    )
)

expected_occupancy = (
    opt["estimated_hourly_passengers"]
    / opt["optimized_trip_slots"]
    / opt["assumed_bus_capacity"]
    * 100
)

check(
    "Optimized occupancy calculations",
    np.allclose(
        opt["optimized_occupancy_percent"],
        expected_occupancy
    )
)

check(
    "Optimized occupancy within assumed capacity",
    (
        opt["optimized_occupancy_percent"]
        <= 100.000001
    ).all()
)

baseline_overcrowded = (
    opt["overcrowding_status"] == "Overcrowded"
).sum()

optimized_overcrowded = (
    opt["optimized_status"] == "Overcrowded"
).sum()

additional_slots = opt["additional_trip_slots"].sum()

affected_routes = opt.loc[
    opt["additional_trip_slots"] > 0,
    "route_id"
].nunique()

check(
    "Baseline simulated overcrowding records",
    baseline_overcrowded == 811
)

check(
    "Optimized simulated overcrowding records",
    optimized_overcrowded == 0
)

check(
    "Additional active trip slots",
    additional_slots == 889
)

check(
    "Affected unique routes",
    affected_routes == 438
)

check(
    "Comparison report change calculations",
    np.allclose(
        comparison["change"],
        comparison["optimized"]
        - comparison["baseline"]
    )
)


# 6. Save validation report
report = pd.DataFrame(results)

report.to_csv(
    REPORT_DIR / "milestone3_validation.csv",
    index=False
)

passed = (report["status"] == "PASS").sum()
failed = (report["status"] == "FAIL").sum()

print("\nFINAL MILESTONE 3 VALIDATION")
print("Total checks:", len(report))
print("Passed checks:", passed)
print("Failed checks:", failed)

if failed > 0:
    raise ValueError("Some validation checks failed.")


# 7. Generate final milestone report
summary = f"""
ROUTERANKER - MILESTONE 3 FINAL REPORT

WEEK 5: MODEL SELECTION AND TRAINING

1. CLUSTERING MODELS

K-Means and DBSCAN models were trained using
scheduled route activity features.

K-Means validation routes: {len(kmeans)}
K-Means validation silhouette score: 0.602

DBSCAN analyzed routes: {len(dbscan)}

K-Means was selected for route activity grouping.
DBSCAN was retained for exploratory outlier analysis.

DBSCAN was fitted on the full dataset and its
existing comparison is not independent validation.

2. CLASSIFICATION MODELS

Random Forest and XGBoost were trained using
simulation-based passenger overcrowding labels.

Training records: {len(train)}
Validation records: {len(val)}

Grouped cross-validation and threshold tuning
were performed using training data.

Selected model: {selected_model}
Selected threshold: {threshold:.2f}

Cross-validation F1: {best['cv_f1_score']:.4f}
Validation accuracy: {metrics['accuracy']:.4f}
Validation precision: {metrics['precision']:.4f}
Validation recall: {metrics['recall']:.4f}
Validation F1-score: {metrics['f1_score']:.4f}

WEEK 6: INFERENCE AND OPTIMIZATION

3. MODEL INFERENCE

Inference records: {len(inference)}
Unique held-out routes: {inference['route_id'].nunique()}
Predicted balanced records: {predicted_balanced}
Predicted overcrowded records: {predicted_overcrowded}

Potential overcrowding candidates were identified
and additional service recommendations generated.

4. ROUTE OPTIMIZATION

Estimated passenger journeys:
{opt['estimated_hourly_passengers'].sum():,.0f}

Baseline active trip slots:
{opt['hourly_trip_count'].sum():,}

Optimized active trip slots:
{opt['optimized_trip_slots'].sum():,}

Additional active trip slots: {additional_slots}
Affected unique routes: {affected_routes}

Baseline overcrowded records: {baseline_overcrowded}
Optimized overcrowded records: {optimized_overcrowded}

Baseline mean occupancy proxy:
{opt['occupancy_proxy_percent'].mean():.2f}%

Optimized mean occupancy proxy:
{opt['optimized_occupancy_percent'].mean():.2f}%

Baseline maximum occupancy proxy:
{opt['occupancy_proxy_percent'].max():.2f}%

Optimized maximum occupancy proxy:
{opt['optimized_occupancy_percent'].max():.2f}%

Trip frequency adjustment was selected as the
optimization strategy.

5. FINAL VALIDATION

Total checks: {len(report)}
Passed checks: {passed}
Failed checks: {failed}

6. LIMITATIONS

Passenger demand is estimated using historical
ridership and scheduled transit activity.

Overcrowding labels are simulated, not measured
onboard passenger occupancy.

Bus capacity is assumed to be 60 passengers.

Inference uses held-out validation routes rather
than an independent external dataset.

The selected model misses some simulated
overcrowding cases and is not operationally validated.

Optimization uses estimated passenger pressure
rather than classification predictions alone.

Fleet availability, operating cost and driver
availability constraints are not included.

Additional active trip slots do not represent
the number of additional buses required.

The simulated overcrowding reduction is achieved
by allowing sufficient additional service slots.
It does not establish actual real-world impact.

7. CONCLUSION

Milestone 3 feasible prototype implementation,
model evaluation, inference, optimization and
implemented consistency checks are completed.
"""

(REPORT_DIR / "milestone3_final_report.txt").write_text(
    summary,
    encoding="utf-8"
)

print("\nAll validation checks passed!")
print("Milestone 3 final report generated successfully!")
