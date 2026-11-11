
import pandas as pd
from pathlib import Path
from sklearn.metrics import silhouette_score

PROJECT_DIR = Path(__file__).resolve().parent
REPORT_DIR = PROJECT_DIR / "reports"

# Load K-Means validation predictions
kmeans = pd.read_csv(
    REPORT_DIR / "kmeans_validation_predictions.csv"
)

# Load DBSCAN predictions
dbscan = pd.read_csv(
    REPORT_DIR / "dbscan_route_clusters.csv"
)

# Check column names
print("K-Means columns:", kmeans.columns.tolist())
print("DBSCAN columns:", dbscan.columns.tolist())

# Merge both model predictions using route_id
comparison = kmeans[["route_id", "predicted_cluster"]].merge(
    dbscan[["route_id", "cluster"]],
    on="route_id",
    how="inner"
)

print("\nCommon validation routes:", len(comparison))

# Load prepared features
features_df = pd.read_csv(
    REPORT_DIR / "clustering_prepared_data.csv"
)

features = [
    "trip_count",
    "total_stop_events",
    "peak_hourly_events",
    "average_hourly_events",
    "active_hours"
]

# Merge features with common routes
evaluation_data = comparison.merge(
    features_df[["route_id"] + features],
    on="route_id",
    how="left"
)

# Calculate K-Means silhouette score
kmeans_score = silhouette_score(
    evaluation_data[features],
    evaluation_data["predicted_cluster"]
)

# Calculate DBSCAN silhouette score excluding noise
non_noise = evaluation_data["cluster"] != -1

dbscan_clusters = evaluation_data.loc[
    non_noise, "cluster"
]

if dbscan_clusters.nunique() >= 2:
    dbscan_score = silhouette_score(
        evaluation_data.loc[non_noise, features],
        dbscan_clusters
    )
else:
    dbscan_score = None

print("\nCLUSTERING MODEL COMPARISON")
print("--------------------------")
print("Common routes:", len(comparison))
print("K-Means Silhouette Score:", round(kmeans_score, 4))
print("DBSCAN Silhouette Score:", 
      round(dbscan_score, 4) if dbscan_score is not None else "Not available")

print("\nK-Means Cluster Distribution:")
print(comparison["predicted_cluster"].value_counts().sort_index())

print("\nDBSCAN Cluster Distribution:")
print(comparison["cluster"].value_counts().sort_index())

# Save comparison results
comparison.to_csv(
    REPORT_DIR / "clustering_model_comparison.csv",
    index=False
)

print("\nComparison completed!")
print("Saved: reports/clustering_model_comparison.csv")
