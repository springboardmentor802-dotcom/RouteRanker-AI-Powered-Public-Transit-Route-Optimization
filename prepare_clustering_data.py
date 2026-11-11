import pandas as pd
from pathlib import Path
from sklearn.preprocessing import StandardScaler

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Load datasets
route_df = pd.read_csv(DATA_DIR / "route_profile.csv")
hourly_df = pd.read_csv(DATA_DIR / "hourly_route_profile.csv")

# Aggregate hourly activity for each route
hourly_features = hourly_df.groupby("route_id").agg(
    total_stop_events=("stop_event_count", "sum"),
    peak_hourly_events=("stop_event_count", "max"),
    average_hourly_events=("stop_event_count", "mean"),
    active_hours=("hour", "nunique")
).reset_index()

# Merge route and hourly features
feature_df = route_df[
    ["route_id", "trip_count"]
].merge(
    hourly_features,
    on="route_id",
    how="left"
)

# Fill missing hourly values
feature_columns = [
    "trip_count",
    "total_stop_events",
    "peak_hourly_events",
    "average_hourly_events",
    "active_hours"
]

feature_df[feature_columns] = feature_df[feature_columns].fillna(0)

# Scale numerical features
scaler = StandardScaler()
scaled_values = scaler.fit_transform(feature_df[feature_columns])

scaled_df = pd.DataFrame(
    scaled_values,
    columns=feature_columns
)

# Keep route ID for identification, not as a model feature
scaled_df.insert(0, "route_id", feature_df["route_id"])

# Save prepared dataset
output_file = REPORT_DIR / "clustering_prepared_data.csv"
scaled_df.to_csv(output_file, index=False)

print("Clustering dataset preparation completed!")
print("Dataset shape:", scaled_df.shape)
print("\nPrepared dataset:")
print(scaled_df.head())
print("\nFeature columns:", feature_columns)
print("\nSaved to:", output_file)