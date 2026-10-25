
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

for trip_id in ["41738902", "41738901", "41850404"]:
    trip = times[
        times["trip_id"].astype(str).str.strip() == trip_id
    ].copy()

    trip = trip.sort_values("stop_sequence")

    route = trips.loc[
        trips["trip_id"].astype(str).str.strip() == trip_id,
        "route_id"
    ]

    print("\n" + "=" * 60)
    print("Trip ID:", trip_id)
    print("Route ID:", route.iloc[0] if not route.empty else "Unknown")
    print("Number of stops:", len(trip))

    print("\nFirst 5 stops:")
    print(
        trip[
            ["stop_sequence", "arrival_time", "departure_time"]
        ].head(5).to_string(index=False)
    )

    print("\nLast 5 stops:")
    print(
        trip[
            ["stop_sequence", "arrival_time", "departure_time"]
        ].tail(5).to_string(index=False)
    )
