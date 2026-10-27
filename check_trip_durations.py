

import pandas as pd
from pathlib import Path

folder = Path("dataset/telangana_opendata_gtfs_tgsrtc_08_february_2026")

trips = pd.read_csv(folder / "trips.txt", dtype=str)
times = pd.read_csv(folder / "stop_times.txt", dtype=str)
routes = pd.read_csv(folder / "routes.txt", dtype=str)

for df in (trips, times, routes):
    df.columns = df.columns.str.strip()

times["stop_sequence"] = pd.to_numeric(
    times["stop_sequence"], errors="coerce"
)

def to_seconds(value):
    try:
        h, m, s = map(int, value.split(":"))
        return h * 3600 + m * 60 + s
    except (ValueError, AttributeError):
        return None

times["seconds"] = times["arrival_time"].apply(to_seconds)
times = times.sort_values(["trip_id", "stop_sequence"])

first = times.groupby("trip_id").head(1).set_index("trip_id")
last = times.groupby("trip_id").tail(1).set_index("trip_id")

durations = pd.DataFrame({
    "start_seconds": first["seconds"],
    "end_seconds": last["seconds"],
    "stop_count": times.groupby("trip_id").size(),
})

durations["duration_hours"] = (
    durations["end_seconds"] - durations["start_seconds"]
) / 3600

result = (
    durations.nlargest(10, "duration_hours")
    .reset_index()
    .merge(trips[["trip_id", "route_id", "trip_short_name"]],
           on="trip_id", how="left")
    .merge(routes[["route_id", "route_long_name"]],
           on="route_id", how="left")
)

print(result[
    ["trip_id", "route_id", "trip_short_name",
     "stop_count", "duration_hours"]
].to_string(index=False))
