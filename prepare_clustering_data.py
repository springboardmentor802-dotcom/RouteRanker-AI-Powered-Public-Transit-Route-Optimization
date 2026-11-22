
import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Load datasets
routes = pd.read_csv(DATA_DIR / "route_profile.csv")
hourly = pd.read_csv(DATA_DIR / "hourly_route_profile.csv")

# Prepare route information
routes = routes.groupby("route_id", as_index=False).agg(
    trip_count=("trip_count", "max")
)

# Aggregate hourly features
hourly_features = hourly.groupby("route_id").agg(
    total_stop_events=("stop_event_count", "sum"),
    peak_hourly_events=("stop_event_count", "max"),
    average_hourly_events=("stop_event_count", "mean"),
    active_hours=("hour", "nunique")
).reset_index()

# Merge route and hourly features
df = routes.merge(
    hourly_features,
    on="route_id",
    how="left"
)

features = [
    "trip_count",
    "total_stop_events",
    "peak_hourly_events",
    "average_hourly_events",
    "active_hours"
]

# Handle missing values
df[features] = df[features].fillna(0)

# Keep route ID as an identifier
df = df[["route_id"] + features]

# Save features before scaling
# Scaling is handled during model training
df.to_csv(
    REPORT_DIR / "clustering_prepared_data.csv",
    index=False
)

print("Clustering dataset preparation completed!")
print("Dataset shape:", df.shape)
print("Duplicate route IDs:", df["route_id"].duplicated().sum())
print("Missing feature values:", df[features].isna().sum().sum())
print("Raw numerical features saved successfully!")
print(df.head())
