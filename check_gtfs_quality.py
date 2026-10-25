
from pathlib import Path
import pandas as pd

DATASET = Path("dataset")

for city in sorted(p for p in DATASET.iterdir() if p.is_dir()):
    print(f"\n{'=' * 50}")
    print(f"DATASET: {city.name}")

    files = {
        name: city / f"{name}.txt"
        for name in ["stops", "routes", "trips", "stop_times"]
    }

    if not all(path.exists() for path in files.values()):
        print("STATUS: FAIL — required GTFS file missing")
        continue

    stops = pd.read_csv(files["stops"], dtype=str)
    routes = pd.read_csv(files["routes"], dtype=str)
    trips = pd.read_csv(files["trips"], dtype=str)
    times = pd.read_csv(files["stop_times"], dtype=str)

    duplicate_stops = stops["stop_id"].duplicated().sum()
    duplicate_routes = routes["route_id"].duplicated().sum()
    duplicate_trips = trips["trip_id"].duplicated().sum()

    missing_stops = (~times["stop_id"].isin(stops["stop_id"])).sum()
    unknown_trips = (~times["trip_id"].isin(trips["trip_id"])).sum()
    unknown_routes = (~trips["route_id"].isin(routes["route_id"])).sum()

    missing_coordinates = (
        stops["stop_lat"].isna() | stops["stop_lon"].isna()
    ).sum()

    trips_without_stop_times = (
        ~trips["trip_id"].isin(times["trip_id"])
    ).sum()

    print("Duplicate stop IDs:", duplicate_stops)
    print("Duplicate route IDs:", duplicate_routes)
    print("Duplicate trip IDs:", duplicate_trips)
    print("Stop-time records referencing unknown stops:", missing_stops)
    print("Stop-time records referencing unknown trips:", unknown_trips)
    print("Trips referencing unknown routes:", unknown_routes)
    print("Stops with missing coordinates:", missing_coordinates)
    print("Trips with no stop-time records:", trips_without_stop_times)

    errors = (
        duplicate_stops + duplicate_routes + duplicate_trips
        + missing_stops + unknown_trips + unknown_routes
        + missing_coordinates
    )

    if errors:
        print("STATUS: FAIL — structural data-quality issues found")
    elif trips_without_stop_times:
        print("STATUS: WARNING — some trips lack stop-time records")
    else:
        print("STATUS: OK — checks passed")

print("\nGTFS quality check completed.")
