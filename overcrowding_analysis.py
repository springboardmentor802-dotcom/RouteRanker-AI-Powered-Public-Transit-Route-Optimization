
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"

# Load passenger estimates
passengers = pd.read_csv(
  DATA_DIR / "estimated_hourly_passengers_bmtc.csv",
    dtype={"route_id": str}
)

# Load hourly trip counts
trips = pd.read_csv(
    DATA_DIR / "hourly_trip_counts.csv",
    dtype={"route_id": str}
)

# Merge datasets
df = passengers.merge(
    trips,
    on=["route_id", "hour"],
    how="left",
    validate="one_to_one"
)

# Validate trip counts
if df["hourly_trip_count"].isna().any():
    raise ValueError("Missing hourly trip counts.")

if (df["hourly_trip_count"] <= 0).any():
    raise ValueError("Invalid trip counts.")

# Assumed bus capacity
BUS_CAPACITY = 60

df["assumed_bus_capacity"] = BUS_CAPACITY

# Estimated passenger pressure per active trip
df["estimated_passengers_per_trip"] = (
    df["estimated_hourly_passengers"]
    / df["hourly_trip_count"]
)

# Simulated occupancy proxy
df["occupancy_proxy_percent"] = (
    df["estimated_passengers_per_trip"]
    / df["assumed_bus_capacity"]
    * 100
)

# Simulate overcrowding labels
df["overcrowding_status"] = "Balanced"

df.loc[
    df["occupancy_proxy_percent"] > 100,
    "overcrowding_status"
] = "Overcrowded"

df["data_type"] = "Simulated"

# Save results
df.to_csv(
    DATA_DIR / "overcrowding_analysis.csv",
    index=False
)

# Display results
print("Overcrowding simulation completed!")

print("Total hourly records:", len(df))
print("Assumed bus capacity:", BUS_CAPACITY)

print("\nOvercrowding classification:")
print(df["overcrowding_status"].value_counts())

print("\nTop 10 passenger pressure records:")

print(df[[
    "route_id",
    "hour",
    "hourly_trip_count",
    "estimated_passengers_per_trip",
    "occupancy_proxy_percent",
    "overcrowding_status"
]].sort_values(
    "occupancy_proxy_percent",
    ascending=False
).head(10).round(2).to_string(index=False))
