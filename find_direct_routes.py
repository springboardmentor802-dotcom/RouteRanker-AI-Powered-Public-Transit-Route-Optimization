
from pathlib import Path
import pandas as pd

DATASET = Path(
    "dataset/telangana_opendata_gtfs_tgsrtc_08_february_2026"
)

stops = pd.read_csv(DATASET / "stops.txt", dtype=str)
routes = pd.read_csv(DATASET / "routes.txt", dtype=str)
trips = pd.read_csv(DATASET / "trips.txt", dtype=str)
times = pd.read_csv(DATASET / "stop_times.txt", dtype=str)

# Ask the user for the starting and destination stops.
start_name = input("Enter starting stop name: ").strip()
end_name = input("Enter destination stop name: ").strip()

# Search for stop names without case sensitivity.
start_matches = stops[
    stops["stop_name"].str.contains(
        start_name, case=False, na=False, regex=False
    )
]
end_matches = stops[
    stops["stop_name"].str.contains(
        end_name, case=False, na=False, regex=False
    )
]

print("\nStarting stop matches:")
print(start_matches[["stop_id", "stop_name"]].head(10).to_string(index=False))

print("\nDestination stop matches:")
print(end_matches[["stop_id", "stop_name"]].head(10).to_string(index=False))

if start_matches.empty or end_matches.empty:
    print("\nNo matching stop found. Try another name.")
    raise SystemExit

start_ids = set(start_matches["stop_id"])
end_ids = set(end_matches["stop_id"])

# Find trips that visit both stops.
start_times = times[times["stop_id"].isin(start_ids)][
    ["trip_id", "stop_sequence", "departure_time"]
].rename(columns={
    "stop_sequence": "start_sequence",
    "departure_time": "departure"
})

end_times = times[times["stop_id"].isin(end_ids)][
    ["trip_id", "stop_sequence", "arrival_time"]
].rename(columns={
    "stop_sequence": "end_sequence",
    "arrival_time": "arrival"
})

matches = start_times.merge(end_times, on="trip_id")
matches["start_sequence"] = pd.to_numeric(matches["start_sequence"])
matches["end_sequence"] = pd.to_numeric(matches["end_sequence"])

# Keep trips where the destination comes after the origin.
matches = matches[
    matches["end_sequence"] > matches["start_sequence"]
]

results = matches.merge(
    trips[["trip_id", "route_id"]], on="trip_id"
).merge(
    routes[["route_id", "route_long_name"]], on="route_id"
)

results = results.drop_duplicates(
    subset=["trip_id", "start_sequence", "end_sequence"]
)

if results.empty:
    print("\nNo direct trip found between these stops.")
else:
    print(f"\nDirect trip options found: {len(results)}")
    print(
        results[
            ["route_id", "route_long_name", "departure", "arrival"]
        ].head(20).to_string(index=False)
    )
