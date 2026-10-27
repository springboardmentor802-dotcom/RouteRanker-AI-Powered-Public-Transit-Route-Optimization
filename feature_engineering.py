from pathlib import Path
import math
import re
import sys

import numpy as np
import pandas as pd

# RouteRanker Week 2 feature engineering. Processes each dataset separately.
PROJECT_DIR = Path(__file__).resolve().parent
DATASET_ROOT = PROJECT_DIR / "dataset"
OUTPUT_DIR = PROJECT_DIR / "processed_data"

MAX_STOP_GAP_SECONDS = 60 * 60
HIGH_REVIEW_STOP_GAP_SECONDS = 3 * 60 * 60

# Project screening threshold, not a GTFS rule: trips over 12h are excluded
# from summary averages pending source-feed validation. Keep original GTFS unchanged.
MAX_REVIEW_DURATION_SECONDS = 12 * 60 * 60

# Project review threshold for suspicious raw GTFS stop times.
# This is a screening rule, not a GTFS validity rule.
MAX_RAW_TIME_REVIEW_SECONDS = 48 * 60 * 60

WEEKDAYS = [
    "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "sunday",
]


def read_gtfs(folder, filename, required=True):
    path = folder / filename
    if not path.exists():
        if required:
            raise FileNotFoundError(f"Required file missing: {path}")
        return None
    return pd.read_csv(path, dtype=str, low_memory=False)


def clean_ids(df, columns):
    for col in columns:
        if col in df.columns:
            df[col] = df[col].fillna("").astype(str).str.strip()
    return df


def parse_time(value):
    """Parse GTFS HH:MM:SS; GTFS hours may validly exceed 24."""
    if pd.isna(value):
        return np.nan
    match = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d)", str(value).strip())
    if not match:
        return np.nan
    hour, minute, second = map(int, match.groups())
    return hour * 3600 + minute * 60 + second


def parse_date(value):
    if pd.isna(value):
        return pd.NaT
    value = str(value).strip()
    if value.endswith(".0"):
        value = value[:-2]
    return pd.to_datetime(value, format="%Y%m%d", errors="coerce")


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )
    return 6371.0088 * 2 * math.asin(min(1.0, math.sqrt(a)))


def build_service_dates(calendar, exceptions=None):
    """Build active service dates and correctly apply GTFS exceptions.

    calendar_dates exception_type 1 adds service; type 2 removes service.
    This also supports services defined only in calendar_dates.txt.
    """
    rows = []

    if calendar is not None and not calendar.empty:
        for row in calendar.itertuples(index=False):
            start, end = parse_date(row.start_date), parse_date(row.end_date)
            if pd.isna(start) or pd.isna(end) or start > end:
                continue
            service_id = str(row.service_id).strip()
            if not service_id:
                continue
            for date in pd.date_range(start, end, freq="D"):
                weekday_col = WEEKDAYS[date.weekday()]
                if str(getattr(row, weekday_col, "0")).strip() == "1":
                    rows.append((service_id, date.normalize()))

    active = pd.DataFrame(rows, columns=["service_id", "service_date"])
    if not active.empty:
        active = active.drop_duplicates(["service_id", "service_date"])
    else:
        active = pd.DataFrame({
            "service_id": pd.Series(dtype="object"),
            "service_date": pd.Series(dtype="datetime64[ns]"),
        })

    if exceptions is not None and not exceptions.empty:
        required = {"service_id", "date", "exception_type"}
        missing = required - set(exceptions.columns)
        if missing:
            raise ValueError(
                f"calendar_dates.txt missing columns: {sorted(missing)}"
            )

        ex = exceptions[["service_id", "date", "exception_type"]].copy()
        ex["service_id"] = ex["service_id"].fillna("").astype(str).str.strip()
        ex["service_date"] = ex["date"].map(parse_date)
        ex["exception_type"] = pd.to_numeric(
            ex["exception_type"], errors="coerce"
        )
        ex = ex[(ex["service_id"] != "")].dropna(
            subset=["service_date", "exception_type"]
        )
        ex["service_date"] = pd.to_datetime(
            ex["service_date"]
        ).dt.normalize()
        ex = ex[ex["exception_type"].isin([1, 2])]

        removals = ex.loc[
            ex["exception_type"] == 2, ["service_id", "service_date"]
        ].drop_duplicates()
        if not removals.empty and not active.empty:
            active = active.merge(
                removals.assign(_remove=True),
                on=["service_id", "service_date"],
                how="left",
            )
            active = active[active["_remove"].isna()].drop(columns="_remove")

        additions = ex.loc[
            ex["exception_type"] == 1, ["service_id", "service_date"]
        ].drop_duplicates()
        if not additions.empty:
            active = pd.concat([active, additions], ignore_index=True)

        active = active.drop_duplicates(["service_id", "service_date"])

    active["service_date"] = pd.to_datetime(
        active["service_date"], errors="coerce"
    )
    active = active.dropna(subset=["service_date"])
    active["is_weekday"] = active["service_date"].dt.weekday < 5
    return active


def adjust_times(ordered):
    """Adjust time resets within a trip to preserve chronology.

    Existing GTFS values such as 24:15:00 remain valid. Adjustments affect
    calculations only; the source GTFS files are not modified.
    """
    ordered = ordered.copy()
    ordered["arrival_raw"] = ordered["arrival_time"].map(parse_time)
    ordered["departure_raw"] = ordered["departure_time"].map(parse_time)
    ordered["arrival_seconds"] = np.nan
    ordered["departure_seconds"] = np.nan
    ordered["rollover_adjustments"] = 0

    for _, indexes in ordered.groupby("trip_id", sort=False).groups.items():
        offset, previous_departure = 0, None
        for index in indexes:
            arrival = ordered.at[index, "arrival_raw"]
            departure = ordered.at[index, "departure_raw"]
            changes = 0

            if pd.notna(arrival):
                arrival = float(arrival) + offset
                while (
                    previous_departure is not None
                    and arrival < previous_departure
                ):
                    arrival += 86400
                    offset += 86400
                    changes += 1

            if pd.notna(departure):
                departure = float(departure) + offset
                while pd.notna(arrival) and departure < arrival:
                    departure += 86400
                    offset += 86400
                    changes += 1
                while (
                    pd.isna(arrival)
                    and previous_departure is not None
                    and departure < previous_departure
                ):
                    departure += 86400
                    offset += 86400
                    changes += 1

            ordered.at[index, "arrival_seconds"] = arrival
            ordered.at[index, "departure_seconds"] = departure
            ordered.at[index, "rollover_adjustments"] = changes

            if pd.notna(departure):
                previous_departure = departure
            elif pd.notna(arrival):
                previous_departure = arrival

    return ordered


def process_dataset(folder, output_path):
    print(f"\n--- Processing {folder.name} ---")

    routes = read_gtfs(folder, "routes.txt")
    trips = read_gtfs(folder, "trips.txt")
    st = read_gtfs(folder, "stop_times.txt")
    stops = read_gtfs(folder, "stops.txt")
    calendar = read_gtfs(folder, "calendar.txt")
    exceptions = read_gtfs(folder, "calendar_dates.txt", required=False)

    required = {
        "routes": (routes, ["route_id"]),
        "trips": (trips, ["route_id", "trip_id", "service_id"]),
        "stop_times": (
            st,
            [
                "trip_id", "stop_id", "stop_sequence",
                "arrival_time", "departure_time",
            ],
        ),
        "stops": (stops, ["stop_id", "stop_lat", "stop_lon"]),
        "calendar": (
            calendar,
            ["service_id", "start_date", "end_date"] + WEEKDAYS,
        ),
    }
    for name, (df, columns) in required.items():
        missing = [column for column in columns if column not in df.columns]
        if missing:
            raise ValueError(f"{name}.txt missing columns: {missing}")

    routes = clean_ids(routes, ["route_id"])
    trips = clean_ids(trips, ["trip_id", "route_id", "service_id"])
    st = clean_ids(st, ["trip_id", "stop_id"])
    stops = clean_ids(stops, ["stop_id"])
    calendar = clean_ids(calendar, ["service_id"])
    if exceptions is not None:
        exceptions = clean_ids(exceptions, ["service_id"])

    routes = routes[routes.route_id != ""].drop_duplicates("route_id").copy()
    trips = trips[trips.trip_id != ""].drop_duplicates("trip_id").copy()
    stops = stops[stops.stop_id != ""].drop_duplicates("stop_id").copy()
    calendar = calendar[
        calendar.service_id != ""
    ].drop_duplicates("service_id").copy()
    trips = trips[
        trips.route_id.isin(routes.route_id) & (trips.service_id != "")
    ].copy()

    st["stop_sequence"] = pd.to_numeric(st.stop_sequence, errors="coerce")
    st = st.dropna(subset=["stop_sequence"])
    st = st[
        st.trip_id.isin(trips.trip_id) & st.stop_id.isin(stops.stop_id)
    ].copy()
    st = st.drop_duplicates(["trip_id", "stop_sequence"], keep="first")
    st = st.sort_values(
        ["trip_id", "stop_sequence"], kind="stable"
    ).copy()

    if "route_type" not in routes.columns:
        routes["route_type"] = np.nan
    if "direction_id" not in trips.columns:
        trips["direction_id"] = np.nan

    result = routes[["route_id", "route_type"]].copy()
    base = trips.groupby("route_id").agg(
        total_trips=("trip_id", "nunique"),
        distinct_services=("service_id", "nunique"),
        distinct_directions=("direction_id", "nunique"),
    ).reset_index()
    result = result.merge(base, on="route_id", how="left")

    linked = trips[trips.service_id.isin(calendar.service_id)].groupby(
        "route_id"
    ).agg(
        trips_linked_to_calendar=("trip_id", "nunique")
    ).reset_index()
    result = result.merge(linked, on="route_id", how="left")

    ordered = adjust_times(st)

    # Flag trips whose raw GTFS arrival/departure time exceeds 48 hours.
    # This is a project review threshold, not a GTFS validity rule.
    ordered["raw_max_time_seconds"] = ordered[
        ["arrival_raw", "departure_raw"]
    ].max(axis=1)

    raw_time_review = (
        ordered.groupby("trip_id")["raw_max_time_seconds"]
        .max()
        .reset_index(name="max_raw_time_seconds")
    )
    raw_time_review["raw_time_over_review_limit"] = (
        raw_time_review["max_raw_time_seconds"]
        > MAX_RAW_TIME_REVIEW_SECONDS
    )

    print(
        "Trips with raw GTFS times over 48 hours:",
        int(raw_time_review["raw_time_over_review_limit"].sum()),
    )
    print(
        "Rows with rollover adjustments:",
        int((ordered["rollover_adjustments"] > 0).sum()),
    )
    print(
        "Total rollover adjustments:",
        int(ordered["rollover_adjustments"].sum()),
    )
    print(
        "Maximum adjustments on one row:",
        int(ordered["rollover_adjustments"].max())
        if not ordered.empty else 0,
    )

    ordered["previous_departure_seconds"] = (
        ordered.groupby("trip_id")["departure_seconds"].shift()
    )
    ordered["stop_gap_seconds"] = (
        ordered["arrival_seconds"] - ordered["previous_departure_seconds"]
    )
    ordered["invalid_stop_gap"] = ordered["stop_gap_seconds"] < 0
    ordered["long_stop_gap"] = (
        ordered["stop_gap_seconds"] > MAX_STOP_GAP_SECONDS
    ).fillna(False)
    ordered["high_review_stop_gap"] = (
        ordered["stop_gap_seconds"] > HIGH_REVIEW_STOP_GAP_SECONDS
    ).fillna(False)

    gap = ordered.groupby("trip_id").agg(
        long_stop_gaps=("long_stop_gap", "sum"),
        maximum_stop_gap_seconds=("stop_gap_seconds", "max"),
        invalid_stop_gaps=("invalid_stop_gap", "sum"),
        midnight_rollover_adjustments=("rollover_adjustments", "sum"),
        high_review_stop_gaps=("high_review_stop_gap", "sum"),
    ).reset_index()
    gap["has_long_stop_gap"] = gap.long_stop_gaps > 0
    gap["has_high_review_stop_gap"] = gap.high_review_stop_gaps > 0

    first = ordered.drop_duplicates(
        "trip_id", keep="first"
    )[["trip_id", "stop_id", "departure_seconds"]].rename(
        columns={
            "stop_id": "first_stop_id",
            "departure_seconds": "first_departure_seconds",
        }
    )
    last = ordered.drop_duplicates(
        "trip_id", keep="last"
    )[["trip_id", "stop_id", "arrival_seconds"]].rename(
        columns={
            "stop_id": "last_stop_id",
            "arrival_seconds": "last_arrival_seconds",
        }
    )

    te = trips[["trip_id", "route_id", "service_id"]].merge(
        first, on="trip_id", how="left"
    )
    te = te.merge(last, on="trip_id", how="left").merge(
        gap, on="trip_id", how="left"
    )
    te = te.merge(
        raw_time_review[
            [
                "trip_id",
                "max_raw_time_seconds",
                "raw_time_over_review_limit",
            ]
        ],
        on="trip_id",
        how="left",
    )

    te["raw_time_over_review_limit"] = (
        te["raw_time_over_review_limit"].fillna(False).astype(bool)
    )
    te["long_stop_gaps"] = te.long_stop_gaps.fillna(0)
    te["has_long_stop_gap"] = (
        te.has_long_stop_gap.fillna(False).astype(bool)
    )
    te["high_review_stop_gaps"] = te.high_review_stop_gaps.fillna(0)
    te["has_high_review_stop_gap"] = (
        te.has_high_review_stop_gap.fillna(False).astype(bool)
    )
    for column in ["invalid_stop_gaps", "midnight_rollover_adjustments"]:
        te[column] = te[column].fillna(0)

    te["duration_minutes"] = (
        te.last_arrival_seconds - te.first_departure_seconds
    ) / 60
    te["missing_endpoint_time"] = (
        te.first_departure_seconds.isna()
        | te.last_arrival_seconds.isna()
    )
    te["nonpositive_duration"] = (
        te.duration_minutes <= 0
    ).fillna(False)
    te["duration_over_review_limit"] = (
        te.duration_minutes > MAX_REVIEW_DURATION_SECONDS / 60
    ).fillna(False)

    # Long stop gaps are flagged for review, but not automatically excluded.
    # Durations over the project review threshold are excluded from averages.
    valid = (
        ~te.missing_endpoint_time
        & ~te.nonpositive_duration
        & ~te.duration_over_review_limit
        & te.duration_minutes.notna()
    )
    te["excluded_from_duration_average"] = ~valid
    te["accepted_duration_minutes"] = te.duration_minutes.where(valid)

    duration = te.groupby("route_id").agg(
        trips_missing_endpoint_time=("missing_endpoint_time", "sum"),
        trips_nonpositive_duration=("nonpositive_duration", "sum"),
        trips_over_review_limit_flagged=("duration_over_review_limit", "sum"),
        trips_with_raw_times_over_review_limit=(
            "raw_time_over_review_limit", "sum"
        ),
        trips_with_long_stop_gap=("has_long_stop_gap", "sum"),
        trips_with_high_review_stop_gap=("has_high_review_stop_gap", "sum"),
        total_high_review_stop_gaps=("high_review_stop_gaps", "sum"),
        total_long_stop_gaps=("long_stop_gaps", "sum"),
        trips_with_invalid_stop_gap=("invalid_stop_gaps", "sum"),
        midnight_rollover_adjustments=(
            "midnight_rollover_adjustments", "sum"
        ),
        trips_excluded_from_duration_average=(
            "excluded_from_duration_average", "sum"
        ),
        mean_trip_duration_minutes=("accepted_duration_minutes", "mean"),
        median_trip_duration_minutes=("accepted_duration_minutes", "median"),
    ).reset_index()
    result = result.merge(duration, on="route_id", how="left")

    visits = (
        ordered.merge(
            trips[["trip_id", "route_id"]], on="trip_id", how="inner"
        )
        .groupby("route_id")
        .agg(
            total_stop_visits=("stop_id", "size"),
            distinct_stops_served=("stop_id", "nunique"),
            trips_with_stop_times=("trip_id", "nunique"),
        )
        .reset_index()
    )
    result = result.merge(visits, on="route_id", how="left")

    te["departure_hour"] = (
    (te.first_departure_seconds // 3600) % 24
    ).where(te.first_departure_seconds.notna())

    hours = pd.crosstab(
        te.route_id, te.departure_hour
    ).reindex(columns=range(24), fill_value=0)
    hours = pd.crosstab(
        te.route_id, te.departure_hour
    ).reindex(columns=range(24), fill_value=0)
    hours.columns = [f"departures_hour_{hour:02d}" for hour in range(24)]
    result = result.merge(hours.reset_index(), on="route_id", how="left")

    hour_summary = te.groupby("route_id").agg(
        mean_departure_hour=("departure_hour", "mean"),
        trips_with_valid_departure_hour=("departure_hour", "count"),
    ).reset_index()
    result = result.merge(hour_summary, on="route_id", how="left")

    # Sum straight-line segment distances between consecutive stops.
    coords = stops[["stop_id", "stop_lat", "stop_lon"]].copy()
    coords["stop_lat"] = pd.to_numeric(coords.stop_lat, errors="coerce")
    coords["stop_lon"] = pd.to_numeric(coords.stop_lon, errors="coerce")
    coords = coords.dropna(subset=["stop_lat", "stop_lon"])
    coords = coords[
        coords.stop_lat.between(-90, 90)
        & coords.stop_lon.between(-180, 180)
    ]

    dist = ordered.merge(
        trips[["trip_id", "route_id"]], on="trip_id", how="inner"
    ).merge(
        coords.rename(columns={"stop_lat": "lat", "stop_lon": "lon"}),
        on="stop_id",
        how="left",
    )
    dist = dist.sort_values(["trip_id", "stop_sequence"], kind="stable")
    dist["prev_lat"] = dist.groupby("trip_id").lat.shift()
    dist["prev_lon"] = dist.groupby("trip_id").lon.shift()
    dist = dist.dropna(
        subset=["lat", "lon", "prev_lat", "prev_lon"]
    ).copy()

    if not dist.empty:
        dist["segment_km"] = dist.apply(
            lambda row: haversine_km(
                row.prev_lat, row.prev_lon, row.lat, row.lon
            ),
            axis=1,
        )
        trip_dist = dist.groupby(
            ["route_id", "trip_id"]
        ).segment_km.sum().reset_index(name="trip_distance_km")
        dist_features = trip_dist.groupby("route_id").agg(
            mean_trip_straight_line_distance_km=("trip_distance_km", "mean"),
            median_trip_straight_line_distance_km=("trip_distance_km", "median"),
            trips_with_distance=("trip_id", "nunique"),
        ).reset_index()
        result = result.merge(dist_features, on="route_id", how="left")
    else:
        result["mean_trip_straight_line_distance_km"] = np.nan
        result["median_trip_straight_line_distance_km"] = np.nan
        result["trips_with_distance"] = 0

    service_dates = build_service_dates(calendar, exceptions)
    if service_dates.empty:
        raise ValueError(
            "No active service dates found in calendar/calendar_dates."
        )

    per_service = (
        trips.groupby(["route_id", "service_id"])["trip_id"]
        .nunique()
        .reset_index(name="trips_per_service")
    )
    # Join directly to active dates to support calendar_dates-only services.
    route_service_dates = per_service.merge(
        service_dates, on="service_id", how="inner"
    )
    route_days = route_service_dates.groupby(
        ["route_id", "service_date", "is_weekday"]
    ).trips_per_service.sum().reset_index(
        name="daily_trip_count"
    )

    daily = route_days.groupby("route_id").agg(
        active_service_days=("service_date", "nunique"),
        scheduled_trip_occurrences=("daily_trip_count", "sum"),
    ).reset_index()
    wd = route_days[route_days.is_weekday].groupby("route_id").agg(
        weekday_active_days=("service_date", "nunique"),
        weekday_trip_occurrences=("daily_trip_count", "sum"),
    ).reset_index()
    we = route_days[~route_days.is_weekday].groupby("route_id").agg(
        weekend_active_days=("service_date", "nunique"),
        weekend_trip_occurrences=("daily_trip_count", "sum"),
    ).reset_index()

    daily = daily.merge(wd, on="route_id", how="left").merge(
        we, on="route_id", how="left"
    )
    daily["mean_scheduled_trips_per_active_service_day"] = (
        daily.scheduled_trip_occurrences
        / daily.active_service_days.replace(0, np.nan)
    )
    daily["mean_weekday_trips_per_active_day"] = (
        daily.weekday_trip_occurrences
        / daily.weekday_active_days.replace(0, np.nan)
    )
    daily["mean_weekend_trips_per_active_day"] = (
        daily.weekend_trip_occurrences
        / daily.weekend_active_days.replace(0, np.nan)
    )
    result = result.merge(daily, on="route_id", how="left")

    result = result.replace([np.inf, -np.inf], np.nan)
    if (
        result.route_id.duplicated().any()
        or len(result) != routes.route_id.nunique()
    ):
        raise ValueError("Output route IDs/count failed validation.")

    count_cols = [
        column for column in result.columns
        if column.startswith("departures_hour_")
    ] + [
        "total_trips",
        "distinct_services",
        "distinct_directions",
        "trips_linked_to_calendar",
        "trips_missing_endpoint_time",
        "trips_nonpositive_duration",
        "trips_over_review_limit_flagged",
        "trips_with_raw_times_over_review_limit",
        "trips_with_long_stop_gap",
        "total_long_stop_gaps",
        "trips_with_high_review_stop_gap",
        "total_high_review_stop_gaps",
        "trips_with_invalid_stop_gap",
        "midnight_rollover_adjustments",
        "trips_excluded_from_duration_average",
        "total_stop_visits",
        "distinct_stops_served",
        "trips_with_stop_times",
        "trips_with_valid_departure_hour",
        "trips_with_distance",
        "active_service_days",
        "scheduled_trip_occurrences",
        "weekday_active_days",
        "weekday_trip_occurrences",
        "weekend_active_days",
        "weekend_trip_occurrences",
    ]
    for column in count_cols:
        if column in result.columns:
            result[column] = result[column].fillna(0).astype("int64")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    result.to_csv(output_path, index=False)

    saved = pd.read_csv(output_path)
    if (
        len(saved) != routes.route_id.nunique()
        or saved.route_id.duplicated().any()
    ):
        raise ValueError("Saved CSV validation failed.")

    hour_cols = [f"departures_hour_{hour:02d}" for hour in range(24)]
    if not (
        saved[hour_cols].sum(axis=1)
        == saved["trips_with_valid_departure_hour"]
    ).all():
        raise ValueError("Hourly departure counts failed validation.")

    print(
        f"Routes: {len(saved):,} | Trips: {len(trips):,} "
        f"| Stop-time rows: {len(ordered):,}"
    )
    print(f"Feature columns: {len(saved.columns)}")
    print(
        "Trips with long stop gaps (review flag): "
        f"{int(te.has_long_stop_gap.sum())}"
    )
    print(
        "Trips over 12h (excluded from duration averages; review threshold): "
        f"{int(te.duration_over_review_limit.sum())}"
    )
    print(
        "Trips with raw GTFS times over 48h (review flag): "
        f"{int(te.raw_time_over_review_limit.sum())}"
    )
    print(f"Trips missing endpoint times: {int(te.missing_endpoint_time.sum())}")
    print(
        "Routes with missing mean duration: "
        f"{int(saved.mean_trip_duration_minutes.isna().sum())}"
    )
    print(f"Saved: {output_path}")
    return True


def main():
    if not DATASET_ROOT.exists():
        raise FileNotFoundError(f"Dataset folder not found: {DATASET_ROOT}")

    folders = sorted(path for path in DATASET_ROOT.iterdir() if path.is_dir())
    if not folders:
        raise FileNotFoundError(
            f"No dataset folders found in {DATASET_ROOT}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    successful, failed = [], []
    print(f"Found {len(folders)} dataset folders.")

    for folder in folders:
        safe = re.sub(r"[^A-Za-z0-9_-]+", "_", folder.name).strip("_")
        output = OUTPUT_DIR / f"{safe}_route_features.csv"
        try:
            process_dataset(folder, output)
            successful.append(folder.name)
        except Exception as exc:
            failed.append((folder.name, str(exc)))
            print(f"FAILED: {folder.name} — {exc}")

    print("\nWEEK 2 SUMMARY")
    print(f"Successful: {len(successful)} / {len(folders)}")
    print(f"Failed: {len(failed)} / {len(folders)}")
    for name, error in failed:
        print(f"FAILED: {name} — {error}")
    print(f"Output folder: {OUTPUT_DIR}")
    print("\nNotes: Hourly values are scheduled departures, not passenger counts.")
    print("Distance values are straight-line estimates, not road distances.")
    print("Long gaps are flagged for review, not automatically excluded.")
    print("Raw times over 48h are flagged for review, not automatically excluded.")
    print("calendar_dates.txt exceptions are applied when the file is available.")

    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
