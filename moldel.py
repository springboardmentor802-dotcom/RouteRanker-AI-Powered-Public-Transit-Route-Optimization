
import pandas as pd
from pathlib import Path
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent

DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Load route data
route_df = pd.read_csv(DATA_DIR / "route_profile.csv")

# Select features for clustering
features = route_df[["trip_count", "route_type"]].copy()

# Handle missing and invalid values
features = features.apply(pd.to_numeric, errors="coerce")
valid_rows = features.notna().all(axis=1) & (features["trip_count"] >= 0)

route_df = route_df.loc[valid_rows].copy()
features = features.loc[valid_rows].copy()

# Scale features
scaler = StandardScaler()
scaled_features = scaler.fit_transform(features)

# Train K-Means model
model = KMeans(n_clusters=3, random_state=42, n_init=10)
route_df["cluster"] = model.fit_predict(scaled_features)

# Save results
output_path = REPORT_DIR / "route_clusters.csv"
route_df.to_csv(output_path, index=False)

# Show cluster summary
print("Route clustering completed!")
print("\nRoutes in each cluster:")
print(route_df["cluster"].value_counts().sort_index())

print(f"\nResults saved to: {output_path}")
print("\nNote: Clusters are based on scheduled trip count and route type.")
print("They do not represent actual passenger demand.")
