
from pathlib import Path
from datetime import datetime
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent

DATASETS = {
    "1": {
        "name": "Telangana (TGSRTC)",
        "folder": "telangana_opendata_gtfs_tgsrtc_08_february_2026",
    },
    "2": {
        "name": "Chennai (Unified GTFS)",
        "folder": "chennai-unified-gtfs",
    },
}


def load_dataset(folder):
    data_dir = BASE_DIR / "dataset" / folder

    required = ["stops.txt", "routes.txt", "trips.txt", "stop_times.txt"]
    for filename in required:
        if not (data_dir / filename).exists():
            raise FileNotFoundError(f"Missing required file: {filename}")

    data = {
        "stops": pd.read_csv(data_dir / "stops.txt", dtype=str),
        "routes": pd.read_csv(data_dir / "routes.txt", dtype=str),
        "trips": pd.read_csv(data_dir / "trips.txt", dtype=str),
        "stop_times": pd.read_csv(
            data_dir / "stop_times.txt",
            dtype=str,
            keep_default_na=False,
        ),
    }

    calendar_path = data_dir / "calendar.txt"
    exceptions_path = data_dir / "calendar_dates.txt"

    data["calendar"] = (
        pd.read_csv(calendar_path, dtype=str)
        if calendar_path.exists()
        else pd.DataFrame()
    )
    data["calendar_dates"] = (
        pd.read_csv(exceptions_path, dtype=str)
        if exceptions_path.exists()
        else pd.DataFrame()
    )

    return data


def active_services(data, travel_date):
    date_text = travel_date.strftime("%Y%m%d")
    weekday = travel_date.strftime("%A").lower()

    active = set()
    calendar = data["calendar"]

    if not calendar.empty:
        for _, row in calendar.iterrows():
            start = str(row["start_date"]).split(".")[0].zfill(8)
            end = str(row["end_date"]).split(".")[0].zfill(8)

            if (
                start <= date_text <= end
                and str(row.get(weekday, "0")) == "1"
            ):
                active.add(str(row["service_id"]))

    exceptions = data["calendar_dates"]

    if not exceptions.empty:
        matches = exceptions[exceptions["date"].astype(str) == date_text]

        for _, row in matches.iterrows():
            service_id = str(row["service_id"])
            exception_type = str(row["exception_type"])

            if exception_type == "1":
                active.add(service_id)
            elif exception_type == "2":
                active.discard(service_id)

    return active


def find_direct_routes(data, start_id, end_id, services):
    stop_times = data["stop_times"]

    start_rows = stop_times[stop_times["stop_id"] == start_id][
        ["trip_id", "stop_sequence", "departure_time"]
    ].rename(
        columns={
            "stop_sequence": "start_sequence",
            "departure_time": "departure",
        }
    )

    end_rows = stop_times[stop_times["stop_id"] == end_id][
        ["trip_id", "stop_sequence", "arrival_time"]
    ].rename(
        columns={
            "stop_sequence": "end_sequence",
            "arrival_time": "arrival",
        }
    )

    matches = start_rows.merge(end_rows, on="trip_id")

    matches["start_sequence"] = pd.to_numeric(
        matches["start_sequence"], errors="coerce"
    )
    matches["end_sequence"] = pd.to_numeric(
        matches["end_sequence"], errors="coerce"
    )

    matches = matches[
        matches["start_sequence"] < matches["end_sequence"]
    ].copy()

    if matches.empty:
        return matches

    trips = data["trips"]
    trips = trips[trips["service_id"].isin(services)]

    matches = matches.merge(
        trips[["trip_id", "route_id", "service_id"]],
        on="trip_id",
        how="inner",
    )

    if matches.empty:
        return matches

    def duration_minutes(row):
        try:
            start_seconds = (
                int(row["departure"].split(":")[0]) * 3600
                + int(row["departure"].split(":")[1]) * 60
                + int(row["departure"].split(":")[2])
            )
            end_seconds = (
                int(row["arrival"].split(":")[0]) * 3600
                + int(row["arrival"].split(":")[1]) * 60
                + int(row["arrival"].split(":")[2])
            )

            if end_seconds < start_seconds:
                end_seconds += 24 * 3600

            return (end_seconds - start_seconds) / 60
        except (ValueError, IndexError, AttributeError):
            return None

    matches["duration_minutes"] = matches.apply(
        duration_minutes, axis=1
    )
    matches = matches.dropna(subset=["duration_minutes"])
    matches = matches[matches["duration_minutes"] >= 0]

    routes = data["routes"]
    route_columns = ["route_id"]

    for column in ["route_short_name", "route_long_name"]:
        if column in routes.columns:
            route_columns.append(column)

    matches = matches.merge(
        routes[route_columns].drop_duplicates("route_id"),
        on="route_id",
        how="left",
    )

    if "route_short_name" in matches.columns:
        matches["route_name"] = matches["route_short_name"].replace("", pd.NA)
    else:
        matches["route_name"] = pd.NA

    if "route_long_name" in matches.columns:
        matches["route_name"] = matches["route_name"].fillna(
            matches["route_long_name"]
        )

    matches["route_name"] = matches["route_name"].fillna(
        matches["route_id"]
    )

    return matches.sort_values(
        ["duration_minutes", "departure"]
    )


def choose_stop(stops, label):
    if "stop_name" not in stops.columns:
        raise ValueError("The stops file has no stop_name column.")

    while True:
        query = input(f"\nEnter {label} stop name: ").strip()

        if not query:
            print("Please enter a stop name.")
            continue

        found = stops[
            stops["stop_name"].fillna("").str.contains(
                query, case=False, regex=False
            )
        ]

        if found.empty:
            print("No matching stops found. Try another name.")
            continue

        display_columns = [
            col for col in ["stop_id", "stop_name", "stop_lat", "stop_lon"]
            if col in found.columns
        ]

        print("\nMatching stops:")
        print(found[display_columns].head(20).to_string(index=False))

        stop_id = input(
            "\nCopy and enter the exact stop_id from the list: "
        ).strip()

        if stop_id in set(found["stop_id"].astype(str)):
            return stop_id

        print("That stop_id is not in the displayed matches. Try again.")


def main():
    print("\n=== AI RouteRanker ===")
    print("1. Telangana (TGSRTC)")
    print("2. Chennai (Unified GTFS)")

    choice = input("Choose dataset (1 or 2): ").strip()

    if choice not in DATASETS:
        print("Invalid selection. Run the program again and choose 1 or 2.")
        return

    dataset_info = DATASETS[choice]
    print(f"\nLoading {dataset_info['name']} dataset...")
    data = load_dataset(dataset_info["folder"])

    date_text = input("Enter travel date (YYYY-MM-DD): ").strip()

    try:
        travel_date = datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError:
        print("Invalid date. Use YYYY-MM-DD, for example 2026-10-15.")
        return

    services = active_services(data, travel_date)

    if not services:
        print("No active services found for that date.")
        return

    print(f"Active services found: {len(services)}")

    start_id = choose_stop(data["stops"], "starting")
    end_id = choose_stop(data["stops"], "destination")

    if start_id == end_id:
        print("Starting stop and destination must be different.")
        return

    print("\nSearching for direct trips...")
    results = find_direct_routes(data, start_id, end_id, services)

    if results.empty:
        print("No direct trips found for this date and stop pair.")
        print("This version does not yet search routes with transfers.")
        return

    print(f"\nValid direct trips found: {len(results)}")

    columns = [
        col for col in [
            "route_name", "departure", "arrival", "duration_minutes"
        ]
        if col in results.columns
    ]

    print("\nFastest scheduled direct trips:")
    print(results[columns].head(10).to_string(index=False))


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as error:
        print(f"\nDataset file error: {error}")
    except Exception as error:
        print(f"\nAn unexpected error occurred: {error}")
