
import pandas as pd
import joblib
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
MODEL_DIR = PROJECT_DIR / "models"
REPORT_DIR = PROJECT_DIR / "reports"

# Load datasets
routes = pd.read_csv(DATA_DIR / "route_profile.csv")
hourly = pd.read_csv(DATA_DIR / "hourly_route_profile.csv")

# Prepare route-level features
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

# Load trained model and scaler
kmeans = joblib.load(MODEL_DIR / "kmeans_model.pkl")
scaler = joblib.load(MODEL_DIR / "kmeans_scaler.pkl")

# Transform features and predict clusters
X_scaled = scaler.transform(data[features])
data["predicted_cluster"] = kmeans.predict(X_scaled)

# Assign activity labels using cluster summary
summary = pd.read_csv(REPORT_DIR / "kmeans_cluster_summary.csv")

cluster_means = summary.set_index(
    "predicted_cluster"
)["trip_count"]

sorted_clusters = cluster_means.sort_values().index.tolist()

activity_labels = {
    sorted_clusters[0]: "Low Scheduled Activity",
    sorted_clusters[1]: "Medium Scheduled Activity",
    sorted_clusters[2]: "High Scheduled Activity"
}

data["activity_level"] = data["predicted_cluster"].map(activity_labels)

# Save inference results
output_file = REPORT_DIR / "kmeans_inference_results.csv"
data.to_csv(output_file, index=False)

print("K-Means inference completed!")
print("\nTotal routes analysed:", len(data))

print("\nPredicted Activity Distribution:")
print(data["activity_level"].value_counts())

print("\nSample Predictions:")
print(data[["route_id", "predicted_cluster", "activity_level"]].head(10))

print("\nResults saved:", output_file)
