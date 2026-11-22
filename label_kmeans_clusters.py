
import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
REPORT_DIR = PROJECT_DIR / "reports"

# Load K-Means validation predictions
df = pd.read_csv(
    REPORT_DIR / "kmeans_validation_predictions.csv"
)

# Load cluster summary
summary = pd.read_csv(
    REPORT_DIR / "kmeans_cluster_summary.csv"
)

# Assign activity labels based on average trip count
cluster_means = summary.set_index(
    "predicted_cluster"
)["trip_count"]

sorted_clusters = cluster_means.sort_values().index.tolist()

activity_labels = {
    sorted_clusters[0]: "Low Scheduled Activity",
    sorted_clusters[1]: "Medium Scheduled Activity",
    sorted_clusters[2]: "High Scheduled Activity"
}

# Add readable cluster labels
df["activity_level"] = df["predicted_cluster"].map(
    activity_labels
)

# Save labelled results
output_file = REPORT_DIR / "kmeans_labelled_routes.csv"

df.to_csv(output_file, index=False)

print("K-Means cluster labels assigned successfully!")
print("\nActivity Level Distribution:")
print(df["activity_level"].value_counts())

print("\nSample Results:")
print(df.head(10).to_string(index=False))

print(f"\nSaved successfully: {output_file}")
