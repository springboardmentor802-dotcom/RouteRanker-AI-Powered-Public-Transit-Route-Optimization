
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"

# Load GTFS datasets
print("Loading GTFS data...")

stops = pd.read_csv(
    DATA_DIR / "stops.txt",
    usecols=["stop_id", "stop_lat", "stop_lon"],
    dtype={"stop_id": str}
)

trips = pd.read_csv(
    DATA_DIR / "trips.txt",
    usecols=["trip_id", "route_id"],
    dtype=str
)

stop_times = pd.read_csv(
    DATA_DIR / "stop_times.txt",
    usecols=["trip_id", "stop_id", "stop_sequence"],
    dtype={"trip_id": str, "stop_id": str}
)

# Convert coordinates and stop sequence
stops["stop_lat"] = pd.to_numeric(
    stops["stop_lat"], errors="coerce"
)

stops["stop_lon"] = pd.to_numeric(
    stops["stop_lon"], errors="coerce"
)

stop_times["stop_sequence"] = pd.to_numeric(
    stop_times["stop_sequence"], errors="coerce"
)

# Validate stop sequence
if stop_times["stop_sequence"].isna().any():
    raise ValueError("Invalid stop sequence found.")

if stop_times.duplicated(
    ["trip_id", "stop_sequence"]
).any():
    raise ValueError("Duplicate stop sequence found.")

# Validate coordinates
valid_coordinates = (
    stops["stop_lat"].between(-90, 90)
    & stops["stop_lon"].between(-180, 180)
)

stops.loc[
    ~valid_coordinates,
    ["stop_lat", "stop_lon"]
] = np.nan

# Merge stop coordinates
df = stop_times.merge(
    stops,
    on="stop_id",
    how="left",
    validate="many_to_one"
)

# Sort stops in travel order
df = df.sort_values(
    ["trip_id", "stop_sequence"]
)

# Identify missing coordinates
df["missing_coordinates"] = (
    df["stop_lat"].isna()
    | df["stop_lon"].isna()
)

# Get previous stop coordinates
df["previous_lat"] = (
    df.groupby("trip_id")["stop_lat"].shift(1)
)

df["previous_lon"] = (
    df.groupby("trip_id")["stop_lon"].shift(1)
)

print("Calculating stop-to-stop distances...")

# Haversine formula
lat1 = np.radians(df["previous_lat"])
lon1 = np.radians(df["previous_lon"])

lat2 = np.radians(df["stop_lat"])
lon2 = np.radians(df["stop_lon"])

dlat = lat2 - lat1
dlon = lon2 - lon1

a = (
    np.sin(dlat / 2) ** 2
    + np.cos(lat1)
    * np.cos(lat2)
    * np.sin(dlon / 2) ** 2
)

a = np.clip(a, 0, 1)

df["distance_km"] = (
    6371 * 2 * np.arcsin(np.sqrt(a))
)

# Calculate individual trip lengths
trip_lengths = df.groupby("trip_id").agg(
    trip_length_km=("distance_km", "sum"),
    stop_count=("stop_id", "size"),
    missing_coordinates=("missing_coordinates", "sum")
).reset_index()

# Exclude trips with incomplete coordinates
# or insufficient stops
valid_trips = trip_lengths[
    (trip_lengths["missing_coordinates"] == 0)
    & (trip_lengths["stop_count"] >= 2)
    & (trip_lengths["trip_length_km"] > 0)
].copy()

# Add route information
valid_trips = valid_trips.merge(
    trips,
    on="trip_id",
    how="inner",
    validate="one_to_one"
)

# Calculate route-wise distance summary
route_lengths = valid_trips.groupby("route_id").agg(
    route_length_km=("trip_length_km", "median"),
    minimum_trip_length_km=("trip_length_km", "min"),
    maximum_trip_length_km=("trip_length_km", "max"),
    average_trip_length_km=("trip_length_km", "mean"),
    trips_analyzed=("trip_id", "count")
).reset_index()

route_lengths = route_lengths.round(3)

# Save results
route_lengths.to_csv(
    DATA_DIR / "route_length_summary.csv",
    index=False
)

# Display results
print("\nRoute length calculation completed!")

print("Total scheduled trips:", len(trips))
print("Valid trips analyzed:", len(valid_trips))
print("Trips without valid length:",
      len(trips) - len(valid_trips))

print("Routes with calculated length:",
      len(route_lengths))

print("\nAverage route length (km):",
      round(route_lengths["route_length_km"].mean(), 2))

print("\nTop 10 longest routes:")

print(
    route_lengths.sort_values(
        "route_length_km",
        ascending=False
    ).head(10).to_string(index=False)
)

print("\nRoute length summary saved successfully!")
