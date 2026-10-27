

from pathlib import Path
import pandas as pd

# 1. Dataset location
DATASET = Path(
    "dataset/telangana_opendata_gtfs_tgsrtc_08_february_2026"
)

print("Loading Telangana bus dataset...")

# 2. Load GTFS files
stops = pd.read_csv(DATASET / "stops.txt", dtype=str)
routes = pd.read_csv(DATASET / "routes.txt", dtype=str)
trips = pd.read_csv(DATASET / "trips.txt", dtype=str)

times = pd.read_csv(
    DATASET / "stop_times.txt",
    dtype={
        "trip_id": str,
        "stop_id": str,
        "stop_sequence": int,
        "arrival_time": str,
        "departure_time": str,
    },
)

calendar = pd.read_csv(DATASET / "calendar.txt", dtype=str)

print("Dataset loaded successfully!")


# 3. Ask for the travel date
date_text = input(
    "\nEnter travel date (YYYY-MM-DD): "
).strip()

try:
    travel_date = pd.to_datetime(
        date_text, format="%Y-%m-%d", errors="raise"
    )
except ValueError:
    print("Invalid date. Use YYYY-MM-DD, for example 2026-10-15.")
    raise SystemExit

# 4. Find services scheduled for the selected date
calendar["start"] = pd.to_datetime(
    calendar["start_date"], format="%Y%m%d"
)
calendar["end"] = pd.to_datetime(
    calendar["end_date"], format="%Y%m%d"
)

weekday = travel_date.day_name().lower()

active_calendar = calendar[
    (calendar["start"] <= travel_date)
    & (calendar["end"] >= travel_date)
    & (calendar[weekday] == "1")
]

active_services = set(active_calendar["service_id"])

# Apply date-specific additions/removals if the file exists
exceptions_file = DATASET / "calendar_dates.txt"

if exceptions_file.exists():
    exceptions = pd.read_csv(exceptions_file, dtype=str)
    exceptions["date"] = pd.to_datetime(
        exceptions["date"], format="%Y%m%d"
    )

    todays_exceptions = exceptions[
        exceptions["date"] == travel_date
    ]

    for _, row in todays_exceptions.iterrows():
        if row["exception_type"] == "1":
            active_services.add(row["service_id"])
        elif row["exception_type"] == "2":
            active_services.discard(row["service_id"])

# Keep only trips whose service is active on the selected date
active_trips = trips[
    trips["service_id"].isin(active_services)
].copy()

print(f"\nTravel date: {date_text}")
print(f"Active service IDs: {len(active_services)}")
print(f"Trips scheduled for this date: {len(active_trips)}")


# 5. Select an exact stop
def choose_stop(prompt):
    name = input(prompt).strip()

    matches = stops[
        stops["stop_name"].str.contains(
            name, case=False, na=False, regex=False
        )
    ]

    if matches.empty:
        print("No matching stop found.")
        raise SystemExit

    matches = matches[
        ["stop_id", "stop_name", "stop_lat", "stop_lon"]
    ].drop_duplicates()

    print("\nMatching stops:")
    print(matches.to_string(index=False))

    stop_id = input("\nEnter the exact stop_id: ").strip()

    if stop_id not in matches["stop_id"].values:
        print("Invalid stop ID. Run the script again.")
        raise SystemExit

    return stop_id


start_id = choose_stop("\nEnter starting stop name: ")
end_id = choose_stop("Enter destination stop name: ")

if start_id == end_id:
    print("Choose two different stops.")
    raise SystemExit


# 6. Find departures from the starting stop
start_times = times[times["stop_id"] == start_id][
    ["trip_id", "stop_sequence", "departure_time"]
].rename(
    columns={
        "stop_sequence": "start_sequence",
        "departure_time": "departure",
    }
)

# 7. Find arrivals at the destination
end_times = times[times["stop_id"] == end_id][
    ["trip_id", "stop_sequence", "arrival_time"]
].rename(
    columns={
        "stop_sequence": "end_sequence",
        "arrival_time": "arrival",
    }
)

# 8. Match trips visiting both stops in the correct order
matches = start_times.merge(end_times, on="trip_id")

matches = matches[
    matches["end_sequence"] > matches["start_sequence"]
].copy()

# Only include trips active on the selected date
results = (
    matches
    .merge(
        active_trips[["trip_id", "route_id"]],
        on=["trip_id"],
    )
    .merge(
        routes[["route_id", "route_long_name"]],
        on="route_id",
    )
)

results = results.drop_duplicates(
    subset=["trip_id", "start_sequence", "end_sequence"]
)


# 9. Calculate duration and rank direct trips
if results.empty:
    print(
        "\nNo direct trip found for these stops "
        "on the selected travel date."
    )
else:
    results["departure_sort"] = pd.to_timedelta(
        results["departure"], errors="coerce"
    )
    results["arrival_sort"] = pd.to_timedelta(
        results["arrival"], errors="coerce"
    )

    results["duration_minutes"] = (
        results["arrival_sort"] - results["departure_sort"]
    ).dt.total_seconds() / 60

    # Handle journeys that cross midnight
    results.loc[
        results["duration_minutes"] < 0,
        "duration_minutes",
    ] += 1440

    results = results[
        results["duration_minutes"].notna()
        & (results["duration_minutes"] >= 0)
    ].copy()

    results = results.sort_values(
        ["duration_minutes", "departure_sort"]
    )

    print(f"\nValid direct trips found: {len(results)}")
    print("\n10 fastest scheduled direct trips:")

    print(
        results[
            [
                "route_id",
                "route_long_name",
                "departure",
                "arrival",
                "duration_minutes",
            ]
        ].head(10).to_string(index=False)
    )

print(
    "\nNote: Results follow the dataset calendar. "
    "They do not confirm real-time bus operations."
)
