import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

# Load datasets
routes = pd.read_csv(DATA_DIR / "route_profile.csv")
hourly = pd.read_csv(DATA_DIR / "hourly_route_profile.csv")

# Aggregate route features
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

# Load clustering results
kmeans_results = pd.read_csv(
    REPORT_DIR / "kmeans_validation_predictions.csv"
)

dbscan_results = pd.read_csv(
    REPORT_DIR / "dbscan_route_clusters.csv"
)

# K-Means: profile validation routes only
kmeans_data = data.merge(
    kmeans_results,
    on="route_id",
    how="inner"
)

kmeans_summary = kmeans_data.groupby("predicted_cluster")[features].mean().round(2)
kmeans_summary["route_count"] = kmeans_data.groupby("predicted_cluster").size()

# DBSCAN: profile all routes
dbscan_data = data.merge(
    dbscan_results,
    on="route_id",
    how="inner"
)

dbscan_summary = dbscan_data.groupby("cluster")[features].mean().round(2)
dbscan_summary["route_count"] = dbscan_data.groupby("cluster").size()

# Save summaries
kmeans_summary.to_csv(REPORT_DIR / "kmeans_cluster_summary.csv")
dbscan_summary.to_csv(REPORT_DIR / "dbscan_cluster_summary.csv")

print("\nK-MEANS CLUSTER PROFILE")
print(kmeans_summary)

print("\nDBSCAN CLUSTER PROFILE")
print(dbscan_summary)

print("\nCluster analysis completed!")
print("Summary files saved in reports folder.")