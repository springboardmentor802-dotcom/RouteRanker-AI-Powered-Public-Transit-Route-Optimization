import pandas as pd
import joblib
from pathlib import Path

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import DBSCAN
from sklearn.metrics import silhouette_score

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"
MODEL_DIR = PROJECT_DIR / "models"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# Load route data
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

# Scale features
scaler = StandardScaler()
X_scaled = scaler.fit_transform(data[features])

# Train DBSCAN
dbscan = DBSCAN(
    eps=0.8,
    min_samples=5
)

clusters = dbscan.fit_predict(X_scaled)

data["cluster"] = clusters

# Evaluate DBSCAN
number_of_clusters = len(set(clusters)) - (1 if -1 in clusters else 0)
noise_count = list(clusters).count(-1)

print("\nDBSCAN Model Evaluation")
print("-----------------------")
print("Total routes:", len(data))
print("Number of clusters:", number_of_clusters)
print("Noise points:", noise_count)

# Silhouette score (excluding noise)
non_noise = clusters != -1

if number_of_clusters >= 2 and non_noise.sum() > number_of_clusters:
    score = silhouette_score(
        X_scaled[non_noise],
        clusters[non_noise]
    )
    print("Silhouette Score:", round(score, 4))
else:
    print("Silhouette Score: Not available")

# Save results
data[["route_id", "cluster"]].to_csv(
    REPORT_DIR / "dbscan_route_clusters.csv",
    index=False
)

joblib.dump(dbscan, MODEL_DIR / "dbscan_model.pkl")
joblib.dump(scaler, MODEL_DIR / "dbscan_scaler.pkl")

print("\nDBSCAN training completed!")
print("Results saved successfully.")
print("\nCluster distribution:")
print(data["cluster"].value_counts().sort_index())
eps=0.8
min_samples=5