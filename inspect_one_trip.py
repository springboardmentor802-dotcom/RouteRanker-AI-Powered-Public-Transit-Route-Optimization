
import pandas as pd
from pathlib import Path

folder = Path(
    "dataset/telangana_opendata_gtfs_tgsrtc_08_february_2026"
)

trips = pd.read_csv(folder / "trips.txt", dtype=str)
stop_times = pd.read_csv(folder / "stop_times.txt", dtype=str)

for df in (trips, stop_times):
    df.columns = df.columns.str.strip()

stop_times["stop_sequence"] = pd.to_numeric(
    stop_times["stop_sequence"], errors="coerce"
)

trip_id = "1954540"

trip = stop_times[
    stop_times["trip_id"].astype(str).str.strip() == trip_id
].copy()

trip = trip.sort_values("stop_sequence")

print("Trip ID:", trip_id)
print("Total stops:", len(trip))
print("\nFirst 10 stops:")
print(
    trip[
        ["stop_sequence", "stop_id", "arrival_time", "departure_time"]
    ].head(10).to_string(index=False)
)

print("\nLast 10 stops:")
print(
    trip[
        ["stop_sequence", "stop_id", "arrival_time", "departure_time"]
    ].tail(10).to_string(index=False)
)

print("\nTime values at every 10th stop:")
print(
    trip[
        ["stop_sequence", "arrival_time", "departure_time"]
    ].iloc[::10].to_string(index=False)
)
