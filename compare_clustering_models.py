
import pandas as pd
import joblib
from pathlib import Path
from sklearn.metrics import silhouette_score

PROJECT_DIR = Path(__file__).resolve().parent
REPORT_DIR = PROJECT_DIR / "reports"
MODEL_DIR = PROJECT_DIR / "models"

# Load model predictions
kmeans = pd.read_csv(
    REPORT_DIR / "kmeans_validation_predictions.csv"
)

dbscan = pd.read_csv(
    REPORT_DIR / "dbscan_route_clusters.csv"
)

# Merge predictions
comparison = kmeans[
    ["route_id", "predicted_cluster"]
].merge(
    dbscan[["route_id", "cluster"]],
    on="route_id",
    how="inner",
    validate="one_to_one"
)

# Load raw numerical features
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

evaluation_data = comparison.merge(
    features_df[["route_id"] + features],
    on="route_id",
    how="left",
    validate="one_to_one"
)

# Load scaler fitted on K-Means training data
scaler = joblib.load(
    MODEL_DIR / "kmeans_scaler.pkl"
)

scaled_features = scaler.transform(
    evaluation_data[features]
)

# Calculate K-Means silhouette score
kmeans_score = silhouette_score(
    scaled_features,
    evaluation_data["predicted_cluster"]
)

# Evaluate DBSCAN excluding noise
non_noise = evaluation_data["cluster"] != -1

dbscan_clusters = evaluation_data.loc[
    non_noise, "cluster"
]

if 2 <= dbscan_clusters.nunique() < len(dbscan_clusters):
    dbscan_score = silhouette_score(
        scaled_features[non_noise.to_numpy()],
        dbscan_clusters
    )
else:
    dbscan_score = None

# Display comparison
print("\nCLUSTERING MODEL COMPARISON")
print("--------------------------")

print("Common routes:", len(comparison))

print("K-Means Silhouette Score:",
      round(kmeans_score, 4))

print("DBSCAN Silhouette Score:",
      round(dbscan_score, 4)
      if dbscan_score is not None
      else "Not available")

print("\nK-Means Cluster Distribution:")
print(comparison["predicted_cluster"].value_counts())

print("\nDBSCAN Cluster Distribution:")
print(comparison["cluster"].value_counts())

# Save comparison report
comparison.to_csv(
    REPORT_DIR / "clustering_model_comparison.csv",
    index=False
)

print("\nComparison completed successfully!")
