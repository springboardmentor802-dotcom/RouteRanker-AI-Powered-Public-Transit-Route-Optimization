

from pathlib import Path
from datetime import datetime
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
MAX_DIRECT_DURATION_MINUTES = 24 * 60



DATASETS = {
    "1": {
        "name": "Telangana (TGSRTC)",
        "folder": "telangana_opendata_gtfs_tgsrtc_08_february_2026",
    },
    "2": {
        "name": "Chennai (Unified GTFS)",
        "folder": "chennai-unified-gtfs",
    },
    "3": {
        "name": "Ahmedabad",
        "folder": "Ahmedabad gtfs_compat",
    },
    "4": {
        "name": "Bangalore (MTC)",
        "folder": "bangalore mtc",
    },
    "5": {
        "name": "Bus Dataset",
        "folder": "bus",
    },
    "6": {
        "name": "Delhi (DTC)",
        "folder": "delhi-dtc-20feb19",
    },
    "7": {
        "name": "Kochi Transport",
        "folder": "KochiTransport",
    },
    "8": {
        "name": "Mumbai",
        "folder": "mumbai gtfs_compat",
    },
    "9": {
        "name": "Pune",
        "folder": "pune mdb-3137-202610080025",
    },
    "10": {
        "name": "Rajkot",
        "folder": "Rajkot gtfs_compat",
    },
   }




def load_dataset(folder):
    data_dir = BASE_DIR / "dataset" / folder

    required = [
        "stops.txt",
        "routes.txt",
        "trips.txt",
        "stop_times.txt",
    ]

    for filename in required:
        if not (data_dir / filename).is_file():
            raise FileNotFoundError(
                f"Missing required file: {data_dir / filename}"
            )

    data = {
        "stops": pd.read_csv(
            data_dir / "stops.txt", dtype=str, keep_default_na=False
        ),
        "routes": pd.read_csv(
            data_dir / "routes.txt", dtype=str, keep_default_na=False
        ),
        "trips": pd.read_csv(
            data_dir / "trips.txt", dtype=str, keep_default_na=False
        ),
        "stop_times": pd.read_csv(
            data_dir / "stop_times.txt",
            dtype=str,
            keep_default_na=False,
        ),
    }

    for name in ["stops", "routes", "trips", "stop_times"]:
        if data[name].empty:
            raise ValueError(f"The {name}.txt file contains no records.")

    for column in ["stop_id", "stop_name"]:
        if column not in data["stops"].columns:
            raise ValueError(f"stops.txt is missing the {column} column.")

    for column in ["trip_id", "route_id", "service_id"]:
        if column not in data["trips"].columns:
            raise ValueError(f"trips.txt is missing the {column} column.")

    for column in [
        "trip_id",
        "stop_id",
        "stop_sequence",
        "arrival_time",
        "departure_time",
    ]:
        if column not in data["stop_times"].columns:
            raise ValueError(
                f"stop_times.txt is missing the {column} column."
            )

    calendar_path = data_dir / "calendar.txt"
    exceptions_path = data_dir / "calendar_dates.txt"

    data["calendar"] = (
        pd.read_csv(calendar_path, dtype=str, keep_default_na=False)
        if calendar_path.is_file()
        else pd.DataFrame()
    )

    data["calendar_dates"] = (
        pd.read_csv(exceptions_path, dtype=str, keep_default_na=False)
        if exceptions_path.is_file()
        else pd.DataFrame()
    )

    if data["calendar"].empty and data["calendar_dates"].empty:
        raise ValueError(
            "Neither calendar.txt nor calendar_dates.txt contains "
            "service information. Cannot verify services for the date."
        )

    return data


def active_services(data, travel_date):
    date_text = travel_date.strftime("%Y%m%d")
    weekday = travel_date.strftime("%A").lower()
    active = set()

    calendar = data["calendar"]

    if not calendar.empty:
        required = [
            "service_id",
            "start_date",
            "end_date",
            weekday,
        ]

        if not all(column in calendar.columns for column in required):
            raise ValueError(
                f"calendar.txt is missing a required column for {weekday}."
            )

        for _, row in calendar.iterrows():
            start = str(row["start_date"]).strip().split(".")[0].zfill(8)
            end = str(row["end_date"]).strip().split(".")[0].zfill(8)

            if (
                start <= date_text <= end
                and str(row[weekday]).strip() == "1"
            ):
                active.add(str(row["service_id"]).strip())

    exceptions = data["calendar_dates"]

    if not exceptions.empty:
        required = ["service_id", "date", "exception_type"]

        if not all(column in exceptions.columns for column in required):
            raise ValueError(
                "calendar_dates.txt is missing a required column."
            )

        matches = exceptions[
            exceptions["date"].astype(str).str.strip() == date_text
        ]

        for _, row in matches.iterrows():
            service_id = str(row["service_id"]).strip()
            exception_type = str(row["exception_type"]).strip()

            if exception_type == "1":
                active.add(service_id)
            elif exception_type == "2":
                active.discard(service_id)

    return active


def gtfs_time_to_seconds(value):
    """Convert a GTFS time such as 25:30:00 into seconds."""
    try:
        parts = str(value).strip().split(":")

        if len(parts) != 3:
            return None

        hours, minutes, seconds = map(int, parts)

        if hours < 0 or not (0 <= minutes < 60):
            return None

        if not (0 <= seconds < 60):
            return None

        return hours * 3600 + minutes * 60 + seconds

    except (ValueError, TypeError):
        return None


def find_direct_routes(data, start_id, end_id, services):
    stop_times = data["stop_times"]

    # Select only the necessary columns to reduce memory usage.
    start_rows = stop_times.loc[
        stop_times["stop_id"] == start_id,
        ["trip_id", "stop_sequence", "departure_time"],
    ].rename(
        columns={
            "stop_sequence": "start_sequence",
            "departure_time": "departure",
        }
    )

    end_rows = stop_times.loc[
        stop_times["stop_id"] == end_id,
        ["trip_id", "stop_sequence", "arrival_time"],
    ].rename(
        columns={
            "stop_sequence": "end_sequence",
            "arrival_time": "arrival",
        }
    )

    matches = start_rows.merge(end_rows, on="trip_id", how="inner")

    if matches.empty:
        return matches

    matches["start_sequence"] = pd.to_numeric(
        matches["start_sequence"], errors="coerce"
    )
    matches["end_sequence"] = pd.to_numeric(
        matches["end_sequence"], errors="coerce"
    )

    # The destination must occur after the starting stop on the trip.
    matches = matches[
        matches["start_sequence"] < matches["end_sequence"]
    ].copy()

    if matches.empty:
        return matches

    trips = data["trips"]

    trips = trips[
        trips["service_id"].astype(str).isin(services)
    ]

    matches = matches.merge(
        trips[["trip_id", "route_id", "service_id"]],
        on="trip_id",
        how="inner",
    )

    if matches.empty:
        return matches

    matches["departure_seconds"] = matches["departure"].apply(
        gtfs_time_to_seconds
    )
    matches["arrival_seconds"] = matches["arrival"].apply(
        gtfs_time_to_seconds
    )

    matches = matches.dropna(
        subset=["departure_seconds", "arrival_seconds"]
    ).copy()

    matches["duration_minutes"] = (
        matches["arrival_seconds"] - matches["departure_seconds"]
    ) / 60

    # Do not add 24 hours automatically. GTFS times can exceed 24:00:00,
    # so a valid later arrival should already be represented in seconds.
    matches = matches[
        (matches["duration_minutes"] >= 0)
        & (
            matches["duration_minutes"]
            <= MAX_DIRECT_DURATION_MINUTES
        )
    ].copy()

    if matches.empty:
        return matches

    routes = data["routes"]
    route_columns = ["route_id"]

    for column in ["route_short_name", "route_long_name"]:
        if column in routes.columns:
            route_columns.append(column)

    route_info = routes[route_columns].drop_duplicates("route_id")

    matches = matches.merge(
        route_info,
        on="route_id",
        how="left",
    )

    if "route_short_name" in matches.columns:
        matches["route_name"] = matches["route_short_name"].replace(
            "", pd.NA
        )
    else:
        matches["route_name"] = pd.NA

    if "route_long_name" in matches.columns:
        matches["route_name"] = matches["route_name"].fillna(
            matches["route_long_name"].replace("", pd.NA)
        )

    matches["route_name"] = matches["route_name"].fillna(
        matches["route_id"]
    )

    return matches.sort_values(
        ["duration_minutes", "departure_seconds"],
        kind="stable",
    )


def choose_stop(stops, label):
    while True:
        query = input(f"\nEnter {label} stop name: ").strip()


        if not query:
            print("Please enter a stop name.")
            continue

        found = stops[
            stops["stop_name"].str.contains(
                query, case=False, regex=False, na=False
            )
        ]

        if found.empty:
            print("No matching stops found. Try another name.")
            continue

        display_columns = [
            column
            for column in ["stop_id", "stop_name", "stop_lat", "stop_lon"]
            if column in found.columns
        ]

        print("\nMatching stops:")
        print(found[display_columns].head(20).to_string(index=False))

        stop_id = input(
            "\nEnter the exact stop_id from the list: "
        ).strip()

        if stop_id in set(found["stop_id"].astype(str)):
            return stop_id

        print("That stop_id is not in the displayed matches. Try again.")


def main():
    print("\n=== AI RouteRanker ===")
    print("\nAvailable datasets:")
    for key, info in DATASETS.items():
       print(f"{key}. {info['name']}")

    choice = input("Choose dataset (1-10): ").strip()

    if choice not in DATASETS:
        print("Invalid selection. Choose a dataset number from 1 to 10.")
        return

    dataset_info = DATASETS[choice]
    print(f"\nLoading {dataset_info['name']} dataset...")
    data = load_dataset(dataset_info["folder"])
    print("Dataset loaded successfully.")

    date_text = input("Enter travel date (YYYY-MM-DD): ").strip()

    try:
        travel_date = datetime.strptime(date_text, "%Y-%m-%d").date()
    except ValueError:
        print("Invalid date. Use YYYY-MM-DD, for example 2026-10-25.")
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
        print("No valid direct trips found for this date and stop pair.")
        print(
            "Trips with invalid times or durations over 24 hours "
            "are excluded from these recommendations."
        )
        print("This version does not yet search routes with transfers.")
        return

    print(f"\nValid direct trips found: {len(results)}")
    print("\nFastest scheduled direct trips:")

    results = results.copy()
    results["duration_minutes"] = results["duration_minutes"].round(2)

    columns = [
        column
        for column in [
            "route_name",
            "departure",
            "arrival",
            "duration_minutes",
        ]
        if column in results.columns
    ]

    print(results[columns].head(10).to_string(index=False))
    print("\nNote: These are scheduled times, not live traffic estimates.")


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError as error:
        print(f"\nDataset file error: {error}")
    except (ValueError, KeyError) as error:
        print(f"\nDataset or input error: {error}")
    except Exception as error:
        print(f"\nAn unexpected error occurred: {error}")
