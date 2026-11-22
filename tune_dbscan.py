import pandas as pd
from pathlib import Path
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN
from sklearn.metrics import silhouette_score

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

routes = pd.read_csv(DATA_DIR / "route_profile.csv")
hourly = pd.read_csv(DATA_DIR / "hourly_route_profile.csv")

routes = routes.groupby("route_id", as_index=False).agg(
    trip_count=("trip_count", "max")
)

hourly_features = hourly.groupby("route_id").agg(
    total_stop_events=("stop_event_count", "sum"),
    peak_hourly_events=("stop_event_count", "max"),
    average_hourly_events=("stop_event_count", "mean"),
    active_hours=("hour", "nunique")
).reset_index()

data = routes.merge(hourly_features, on="route_id", how="left")

features = [
    "trip_count",
    "total_stop_events",
    "peak_hourly_events",
    "average_hourly_events",
    "active_hours"
]

data[features] = data[features].fillna(0)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(data[features])

results = []

for eps in [0.5, 0.8, 1.0, 1.2, 1.5]:
    for min_samples in [5, 10, 15]:

        model = DBSCAN(
            eps=eps,
            min_samples=min_samples
        )

        labels = model.fit_predict(X_scaled)

        clusters = len(set(labels)) - (1 if -1 in labels else 0)
        noise = (labels == -1).sum()

        score = None
        non_noise = labels != -1

        if clusters >= 2 and non_noise.sum() > clusters:
            score = silhouette_score(
                X_scaled[non_noise],
                labels[non_noise]
            )

        results.append({
            "eps": eps,
            "min_samples": min_samples,
            "clusters": clusters,
            "noise_points": noise,
            "silhouette_score": score
        })

result_df = pd.DataFrame(results)

result_df.to_csv(
    REPORT_DIR / "dbscan_tuning_results.csv",
    index=False
)

print(result_df.to_string(index=False))
print("\nDBSCAN parameter tuning completed!")
# Check cluster distribution for selected parameters

for eps in [1.2, 1.5]:

    model = DBSCAN(
        eps=eps,
        min_samples=5
    )

    labels = model.fit_predict(X_scaled)

    print(f"\nCluster distribution for eps={eps}")

    print(
        pd.Series(labels)
        .value_counts()
        .sort_index()
    )