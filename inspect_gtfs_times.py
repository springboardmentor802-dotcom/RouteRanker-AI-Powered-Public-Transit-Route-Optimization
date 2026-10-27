
import pandas as pd
from pathlib import Path

folder = Path(
    "dataset/telangana_opendata_gtfs_tgsrtc_08_february_2026"
)

trips = pd.read_csv(folder / "trips.txt", dtype=str)
stop_times = pd.read_csv(folder / "stop_times.txt", dtype=str)

for df in (trips, stop_times):
    df.columns = df.columns.str.strip()

trips["route_id"] = trips["route_id"].str.strip()
trips["trip_id"] = trips["trip_id"].str.strip()
stop_times["trip_id"] = stop_times["trip_id"].str.strip()

stop_times["stop_sequence"] = pd.to_numeric(
    stop_times["stop_sequence"], errors="coerce"
)

# Find trips belonging to route 218H.
route_trips = trips.loc[
    trips["route_id"].eq("218H"), "trip_id"
]

route_times = stop_times[
    stop_times["trip_id"].isin(route_trips)
].copy()

# Sort stops in the actual sequence of each trip.
route_times = route_times.sort_values(
    ["trip_id", "stop_sequence"],
    kind="stable"
)

print("Total trips for route 218H:", len(route_trips))
print("\nFirst and last stop times for the first 10 trips:")

for trip_id, group in route_times.groupby("trip_id", sort=False):
    first = group.iloc[0]
    last = group.iloc[-1]

    print(
        f"Trip: {trip_id} | "
        f"First departure: {first['departure_time']} | "
        f"Last arrival: {last['arrival_time']} | "
        f"First sequence: {first['stop_sequence']} | "
        f"Last sequence: {last['stop_sequence']}"
    )

    if trip_id == route_times["trip_id"].drop_duplicates().iloc[9]:
        break

# Check for unusually large hour values in the raw time fields.
for column in ["arrival_time", "departure_time"]:
    values = route_times[column].dropna().astype(str).str.strip()
    hours = pd.to_numeric(
        values.str.extract(r"^(\d+):")[0],
        errors="coerce"
    )

    print(f"\n{column}:")
    print("Missing values:", route_times[column].isna().sum())
    print("Values with hours above 24:", (hours > 24).sum())
    print("Largest hour value:", hours.max())
    print("Examples with hours above 24:")
    print(values[hours > 24].head(10).to_list())
