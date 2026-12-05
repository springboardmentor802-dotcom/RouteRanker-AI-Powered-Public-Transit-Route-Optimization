
import pandas as pd

# Required GTFS files and columns
REQUIRED_FILES = {
    "routes.txt": [
        "route_id"
    ],
    "trips.txt": [
        "trip_id", "route_id", "service_id"
    ],
    "stops.txt": [
        "stop_id", "stop_name",
        "stop_lat", "stop_lon"
    ],
    "stop_times.txt": [
        "trip_id", "stop_id",
        "arrival_time", "stop_sequence"
    ],
    "calendar.txt": [
        "service_id", "monday", "tuesday",
        "wednesday", "thursday", "friday",
        "saturday", "sunday"
    ]
}


def process_gtfs(files):

    # Check required files
    missing_files = [
        name for name in REQUIRED_FILES
        if name not in files
    ]

    if missing_files:
        raise ValueError(
            "Missing GTFS files: "
            + ", ".join(missing_files)
        )

    datasets = {}

    # Load and validate each file
    for name, columns in REQUIRED_FILES.items():

        source = files[name]

        if hasattr(source, "seek"):
            source.seek(0)

        df = pd.read_csv(
            source,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8-sig"
        )

        missing_columns = [
            col for col in columns
            if col not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"{name}: Missing columns "
                f"{missing_columns}"
            )

        if df.empty:
            raise ValueError(f"{name} is empty.")

        if df[columns].apply(
            lambda col: col.str.strip().eq("")
        ).any().any():
            raise ValueError(
                f"{name}: Missing required values."
            )

        datasets[name] = df

    # Extract GTFS datasets
    routes = datasets["routes.txt"]
    trips = datasets["trips.txt"]
    stops = datasets["stops.txt"]
    stop_times = datasets["stop_times.txt"]
    calendar = datasets["calendar.txt"]

    # Validate unique identifiers
    for df, column in [
        (routes, "route_id"),
        (trips, "trip_id"),
        (stops, "stop_id"),
        (calendar, "service_id")
    ]:
        if df[column].duplicated().any():
            raise ValueError(
                f"Duplicate {column} values found."
            )

    # Validate GTFS relationships
    if not trips["route_id"].isin(
        routes["route_id"]
    ).all():
        raise ValueError("Invalid route references.")

    if not stop_times["trip_id"].isin(
        trips["trip_id"]
    ).all():
        raise ValueError("Invalid trip references.")

    if not stop_times["stop_id"].isin(
        stops["stop_id"]
    ).all():
        raise ValueError("Invalid stop references.")

    if not trips["service_id"].isin(
        calendar["service_id"]
    ).all():
        raise ValueError("Invalid service references.")

    # Validate coordinates
    stops["stop_lat"] = pd.to_numeric(
        stops["stop_lat"], errors="coerce"
    )

    stops["stop_lon"] = pd.to_numeric(
        stops["stop_lon"], errors="coerce"
    )

    valid_coordinates = (
        stops["stop_lat"].between(-90, 90)
        & stops["stop_lon"].between(-180, 180)
    )

    if not valid_coordinates.all():
        raise ValueError("Invalid stop coordinates.")

    # Validate stop sequence
    stop_times["stop_sequence"] = pd.to_numeric(
        stop_times["stop_sequence"],
        errors="coerce"
    )

    sequence = stop_times["stop_sequence"]

    if (
        sequence.isna().any()
        or (sequence < 0).any()
        or (sequence % 1 != 0).any()
    ):
        raise ValueError("Invalid stop sequence.")

    if stop_times.duplicated(
        ["trip_id", "stop_sequence"]
    ).any():
        raise ValueError("Duplicate trip sequences.")

    # Extract service hour
    valid_times = stop_times[
        "arrival_time"
    ].str.fullmatch(
        r"\d{1,3}:[0-5]\d:[0-5]\d"
    )

    if not valid_times.all():
        raise ValueError("Invalid arrival times.")

    stop_times["hour"] = (
        stop_times["arrival_time"]
        .str.split(":")
        .str[0]
        .astype(int)
    )

    # Calculate scheduled trips per route
    trip_counts = trips.groupby(
        "route_id"
    )["trip_id"].nunique().reset_index(
        name="trip_count"
    )

    route_profile = routes.merge(
        trip_counts,
        on="route_id",
        how="left"
    )

    route_profile["trip_count"] = (
        route_profile["trip_count"]
        .fillna(0)
        .astype(int)
    )

    # Merge stop events with route information
    events = stop_times[
        ["trip_id", "hour"]
    ].merge(
        trips[["trip_id", "route_id"]],
        on="trip_id",
        how="left",
        validate="many_to_one"
    )

    # Calculate hourly route activity
    hourly_profile = events.groupby(
        ["route_id", "hour"]
    ).agg(
        stop_event_count=("trip_id", "size"),
        hourly_trip_count=("trip_id", "nunique")
    ).reset_index()

    # Prepare clustering features
    hourly_features = hourly_profile.groupby(
        "route_id"
    ).agg(
        total_stop_events=("stop_event_count", "sum"),
        peak_hourly_events=("stop_event_count", "max"),
        average_hourly_events=("stop_event_count", "mean"),
        active_hours=("hour", "nunique")
    ).reset_index()

    clustering_data = route_profile[
        ["route_id", "trip_count"]
    ].merge(
        hourly_features,
        on="route_id",
        how="left"
    ).fillna(0)

    # Final statistics
    summary = {
        "total_routes": len(routes),
        "total_trips": len(trips),
        "total_stops": len(stops),
        "total_stop_events": len(stop_times),
        "active_routes": int(
            (route_profile["trip_count"] > 0).sum()
        ),
        "hourly_records": len(hourly_profile)
    }

    return {
        "summary": summary,
        "routes": routes,
        "trips": trips,
        "stops": stops,
        "stop_times": stop_times,
        "calendar": calendar,
        "route_profile": route_profile,
        "hourly_profile": hourly_profile,
        "clustering_data": clustering_data
    }
