
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

# Load clustering datasets
clusters = pd.read_csv(
    REPORT_DIR / "clustering_prepared_data.csv"
)

cluster_train = pd.read_csv(
    REPORT_DIR / "clustering_train.csv"
)

cluster_val = pd.read_csv(
    REPORT_DIR / "clustering_validation.csv"
)

# Load classification datasets
classification = pd.read_csv(
    DATA_DIR / "classification_prepared_data.csv"
)

class_train = pd.read_csv(
    DATA_DIR / "classification_train.csv"
)

class_val = pd.read_csv(
    DATA_DIR / "classification_validation.csv"
)

cluster_features = [
    "trip_count",
    "total_stop_events",
    "peak_hourly_events",
    "average_hourly_events",
    "active_hours"
]

class_features = [
    "hour",
    "stop_event_count",
    "hourly_trip_count"
]

results = []

def check(description, condition):
    status = "PASS" if condition else "FAIL"
    results.append({
        "validation": description,
        "status": status
    })
    print(f"{description}: {status}")


# 1. Clustering dataset validation
print("\nCLUSTERING VALIDATION")

check(
    "Total clustering records",
    len(clusters) == 4434
)

check(
    "No duplicate route IDs",
    clusters["route_id"].is_unique
)

check(
    "Clustering features are finite",
    np.isfinite(clusters[cluster_features]).all().all()
)

check(
    "Clustering split record count",
    len(cluster_train) + len(cluster_val) == len(clusters)
)

check(
    "No clustering route overlap",
    not (
        set(cluster_train["route_id"])
        & set(cluster_val["route_id"])
    )
)

check(
    "All clustering routes retained",
    set(cluster_train["route_id"])
    | set(cluster_val["route_id"])
    == set(clusters["route_id"])
)


# 2. Classification dataset validation
print("\nCLASSIFICATION VALIDATION")

check(
    "Total classification records",
    len(classification) == 31652
)

check(
    "No duplicate route-hour records",
    not classification.duplicated(
        ["route_id", "hour"]
    ).any()
)

check(
    "Classification features are finite",
    np.isfinite(
        classification[class_features]
    ).all().all()
)

check(
    "Valid encoded labels",
    classification["target"].isin([0, 1]).all()
)

check(
    "Classification split record count",
    len(class_train) + len(class_val)
    == len(classification)
)

check(
    "No classification route overlap",
    not (
        set(class_train["route_id"])
        & set(class_val["route_id"])
    )
)

check(
    "Both classes available in training",
    class_train["target"].nunique() == 2
)

check(
    "Both classes available in validation",
    class_val["target"].nunique() == 2
)

combined = pd.concat(
    [class_train, class_val],
    ignore_index=True
)

check(
    "All classification route-hours retained",
    set(zip(combined["route_id"], combined["hour"]))
    == set(zip(classification["route_id"],
               classification["hour"]))
)

check(
    "No KSRTC-named routes in passenger dataset",
    not classification["route_id"].isin(
        pd.read_csv(
            REPORT_DIR / "passenger_scope_review.csv"
        ).query(
            "passenger_scope == 'Excluded'"
        )["route_id"]
    ).any()
)


# 3. Graph validation
print("\nVISUALIZATION VALIDATION")

graphs = [
    "route_density_heatmap.png",
    "hourly_ridership_curve.png",
    "overcrowding_distribution.png",
    "top_overcrowded_routes.png",
    "overcrowding_heatmap.png"
]

for graph in graphs:
    path = REPORT_DIR / graph

    check(
        f"{graph} exists",
        path.exists() and path.stat().st_size > 0
    )


# Save validation report
report = pd.DataFrame(results)

report.to_csv(
    REPORT_DIR / "milestone2_validation.csv",
    index=False
)

passed = (report["status"] == "PASS").sum()
failed = (report["status"] == "FAIL").sum()

print("\nFINAL MILESTONE 2 VALIDATION")
print("Total checks:", len(report))
print("Passed checks:", passed)
print("Failed checks:", failed)

if failed > 0:
    raise ValueError("Some validation checks failed.")


# 4. Generate final EDA report
status = classification[
    "overcrowding_status"
].value_counts()

hourly = classification.groupby("hour")[
    "estimated_hourly_passengers"
].sum()

summary = f"""
ROUTERANKER - MILESTONE 2 FINAL REPORT

1. EXPLORATORY DATA ANALYSIS

Total routes: {len(clusters)}
Passenger route-hour records: {len(classification)}
Estimated peak service hour: {hourly.idxmax()}

Simulated balanced records: {status.get('Balanced', 0)}
Simulated overcrowded records: {status.get('Overcrowded', 0)}

2. DATA PREPROCESSING

Clustering features: {len(cluster_features)}
Classification features: {len(class_features)}

Route IDs are retained as identifiers instead of
numerical model features.

K-Means scaling is fitted using training data only.
Classification labels are encoded as 0 and 1.
Tree-based classifiers do not require feature scaling.

3. DATASET SPLITTING

Clustering training records: {len(cluster_train)}
Clustering validation records: {len(cluster_val)}

Classification training records: {len(class_train)}
Classification validation records: {len(class_val)}

Classification datasets are split by route to
prevent route overlap.

4. VALIDATION

Total checks: {len(report)}
Passed checks: {passed}
Failed checks: {failed}

5. LIMITATIONS

Passenger estimates are based on historical BMTC
ridership and scheduled transit activity.

Overcrowding labels are simulated using an assumed
bus capacity of 60 passengers.

KSRTC-named routes are excluded from passenger
estimation using a name-based screening method.

Actual passenger demand and onboard occupancy
have not been independently validated.

DBSCAN was fitted on the full dataset, so its
existing comparison is not independent validation.

6. CONCLUSION

Milestone 2 feasible prototype implementation and
dataset consistency validation are completed.
"""

(REPORT_DIR / "milestone2_final_report.txt").write_text(
    summary,
    encoding="utf-8"
)

print("\nAll validation checks passed!")
print("Milestone 2 final report generated successfully!")
