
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
        h, m, s = map(int, str(value).split(":"))
        if h < 0 or not (0 <= m < 60 and 0 <= s < 60):
            return None
        return h * 3600 + m * 60 + s
    except (ValueError, AttributeError):
        return None

times["arrival_seconds"] = times["arrival_time"].apply(to_seconds)
times = times.sort_values(["trip_id", "stop_sequence"])

first = times.groupby("trip_id").first()
last = times.groupby("trip_id").last()

durations = pd.DataFrame({
    "start_seconds": first["arrival_seconds"],
    "end_seconds": last["arrival_seconds"],
    "stop_count": times.groupby("trip_id").size(),
})

# Correct a single midnight rollover.
durations["duration_seconds"] = (
    durations["end_seconds"] - durations["start_seconds"]
)
durations.loc[
    durations["duration_seconds"] < 0, "duration_seconds"
] += 24 * 3600

durations["duration_hours"] = (
    durations["duration_seconds"] / 3600
)

result = (
    durations.reset_index()
    .merge(
        trips[["trip_id", "route_id", "trip_short_name"]],
        on="trip_id",
        how="left",
    )
)

result["review_flag"] = result["duration_hours"] > 12

print("\nLONGEST TRIPS — REVIEW REQUIRED")
print(
    result.nlargest(15, "duration_hours")[
        ["trip_id", "route_id", "trip_short_name",
         "stop_count", "duration_hours", "review_flag"]
    ].to_string(index=False)
)

print("\nSUMMARY")
print(f"Trips checked: {len(result)}")
print(
    "Trips over 12 hours:",
    int(result["review_flag"].sum())
)
print(
    "Trips with missing duration:",
    int(result["duration_hours"].isna().sum())
)
