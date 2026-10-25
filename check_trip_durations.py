
import pandas as pd
from pathlib import Path

folder = Path(
    "dataset/telangana_opendata_gtfs_tgsrtc_08_february_2026"
)

trips = pd.read_csv(folder / "trips.txt", dtype=str)
times = pd.read_csv(folder / "stop_times.txt", dtype=str)

for df in (trips, times):
    df.columns = df.columns.str.strip()

times["stop_sequence"] = pd.to_numeric(
    times["stop_sequence"], errors="coerce"
)

def to_seconds(value):
    try:
        hours, minutes, seconds = map(int, value.split(":"))
        return hours * 3600 + minutes * 60 + seconds
    except (ValueError, AttributeError):
        return None

times["arrival_seconds"] = times["arrival_time"].apply(to_seconds)
times["departure_seconds"] = times["departure_time"].apply(to_seconds)

times = times.sort_values(
    ["trip_id", "stop_sequence"]
)

first = times.groupby("trip_id").first()[
    ["departure_seconds"]
].rename(columns={"departure_seconds": "start_seconds"})

last = times.groupby("trip_id").last()[
    ["arrival_seconds"]
].rename(columns={"arrival_seconds": "end_seconds"})

durations = first.join(last)
durations["duration_hours"] = (
    durations["end_seconds"] - durations["start_seconds"]
) / 3600

print("Total trips checked:", len(durations))
print("\nDuration summary (hours):")
print(durations["duration_hours"].describe())

print("\nTrips longer than 5 hours:")
print(
    durations[durations["duration_hours"] > 5]
    .sort_values("duration_hours", ascending=False)
    .head(20)
    .to_string()
)

print("\nTrips with negative duration:")
print((durations["duration_hours"] < 0).sum())
