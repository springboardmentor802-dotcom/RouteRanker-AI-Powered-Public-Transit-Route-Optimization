
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"

# Load GTFS files
print("Loading GTFS data...")

stop_times = pd.read_csv(
    DATA_DIR / "stop_times.txt",
    usecols=["trip_id", "arrival_time"],
    dtype=str
)

trips = pd.read_csv(
    DATA_DIR / "trips.txt",
    usecols=["trip_id", "route_id"],
    dtype=str
)

# Extract hour from arrival time
stop_times["hour"] = pd.to_numeric(
    stop_times["arrival_time"].str.split(":").str[0],
    errors="coerce"
)

stop_times = stop_times.dropna(subset=["hour"])
stop_times["hour"] = stop_times["hour"].astype(int)

# Merge route information
df = stop_times.merge(
    trips,
    on="trip_id",
    how="inner",
    validate="many_to_one"
)

# Count distinct trips per route per hour
hourly_trips = (
    df.groupby(["route_id", "hour"])["trip_id"]
    .nunique()
    .reset_index(name="hourly_trip_count")
)

# Check compatibility with existing passenger estimates
passengers = pd.read_csv(
    DATA_DIR / "estimated_hourly_passengers.csv",
    dtype={"route_id": str}
)

check = passengers.merge(
    hourly_trips,
    on=["route_id", "hour"],
    how="left"
)

# Save results
hourly_trips.to_csv(
    DATA_DIR / "hourly_trip_counts.csv",
    index=False
)

print("Hourly trip calculation completed!")
print("Total hourly records:", len(hourly_trips))
print("Unmatched passenger records:",
      check["hourly_trip_count"].isna().sum())

print("\nTop 10 hourly trip counts:")

print(
    hourly_trips.sort_values(
        "hourly_trip_count",
        ascending=False
    ).head(10).to_string(index=False)
)
