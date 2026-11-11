
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATASET_ROOT = Path("dataset")
OUTPUT_DIR = Path("processed_data") / "validation"

REVIEW_HOURS = 12
EXTREME_HOURS = 48

LARGE_GAP_MINUTES = 60
HIGH_GAP_MINUTES = 120
EXTREME_GAP_MINUTES = 360

MIN_REPEATED_BLOCK_LENGTH = 5
MAX_REPEATED_BLOCK_LENGTH = 30

SECONDS_PER_DAY = 86400
MIDNIGHT_PREVIOUS_LIMIT = 18 * 3600
MIDNIGHT_CURRENT_LIMIT = 6 * 3600


# --------------------------------------------------
# TIME CONVERSION
# --------------------------------------------------

def to_seconds(value):
    """Convert GTFS HH:MM:SS to seconds. Supports hours above 24."""
    try:
        h, m, s = map(int, str(value).strip().split(":"))

        if h < 0 or not (0 <= m < 60 and 0 <= s < 60):
            return None

        return h * 3600 + m * 60 + s

    except (ValueError, AttributeError):
        return None


def format_seconds(value):
    """Format seconds as GTFS-style HH:MM:SS."""
    if pd.isna(value):
        return None

    value = int(value)
    hours = value // 3600
    minutes = (value % 3600) // 60
    seconds = value % 60

    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


# --------------------------------------------------
# REPEATED STOP BLOCK DETECTION
# --------------------------------------------------

def find_repeated_block(stop_ids):
    """Find a repeated, non-overlapping consecutive stop-ID block."""

    ids = list(stop_ids)
    n = len(ids)

    max_length = min(n // 2, MAX_REPEATED_BLOCK_LENGTH)

    for length in range(max_length, MIN_REPEATED_BLOCK_LENGTH - 1, -1):

        seen = {}

        for i in range(n - length + 1):
            block = tuple(ids[i:i + length])

            if block in seen:
                if i - seen[block] >= length:
                    return length
            else:
                seen[block] = i

    return 0


# --------------------------------------------------
# LOAD OPTIONAL LOOKUP DATA
# --------------------------------------------------

def load_route_lookup(folder):

    routes_file = folder / "routes.txt"

    if not routes_file.exists():
        return {}

    try:
        routes = pd.read_csv(routes_file, dtype=str)
        routes.columns = routes.columns.str.strip()

        if "route_id" not in routes.columns:
            return {}

        lookup = {}

        for _, row in routes.iterrows():
            lookup[row["route_id"]] = {
                "route_short_name": row.get("route_short_name"),
                "route_long_name": row.get("route_long_name")
            }

        return lookup

    except Exception as error:
        print(f"  Warning: Could not load routes.txt: {error}")
        return {}


def load_stop_lookup(folder):

    stops_file = folder / "stops.txt"

    if not stops_file.exists():
        return {}

    try:
        stops = pd.read_csv(stops_file, dtype=str)
        stops.columns = stops.columns.str.strip()

        if not {"stop_id", "stop_name"}.issubset(stops.columns):
            return {}

        return dict(
            zip(stops["stop_id"], stops["stop_name"])
        )

    except Exception as error:
        print(f"  Warning: Could not load stops.txt: {error}")
        return {}


# --------------------------------------------------
# ADJUST MIDNIGHT ROLLOVER
# --------------------------------------------------

def adjust_event_times(times):

    events = times[
        [
            "row_id",
            "trip_id",
            "stop_sequence",
            "arrival_seconds",
            "departure_seconds"
        ]
    ].melt(
        id_vars=["row_id", "trip_id", "stop_sequence"],
        value_vars=["arrival_seconds", "departure_seconds"],
        var_name="event",
        value_name="seconds"
    )

    events["event_order"] = events["event"].map({
        "arrival_seconds": 0,
        "departure_seconds": 1
    })

    events = events.sort_values(
        ["trip_id", "stop_sequence", "event_order"],
        kind="mergesort"
    ).reset_index(drop=True)

    grouped_seconds = events.groupby(
        "trip_id", sort=False
    )["seconds"]

    previous = (
        grouped_seconds.ffill()
        .groupby(events["trip_id"], sort=False)
        .shift()
    )

    # Apply rollover only for a transition such as
    # 23:50:00 -> 00:10:00.
    # Already-extended GTFS times such as 25:10:00
    # are not adjusted again.

    rollover = (
        events["seconds"].notna()
        & previous.notna()
        & (previous >= MIDNIGHT_PREVIOUS_LIMIT)
        & (previous < SECONDS_PER_DAY)
        & (events["seconds"] <= MIDNIGHT_CURRENT_LIMIT)
    )

    events["day_offset"] = (
        rollover.groupby(
            events["trip_id"], sort=False
        ).cumsum() * SECONDS_PER_DAY
    )

    events["adjusted_seconds"] = (
        events["seconds"] + events["day_offset"]
    )

    # Check chronological order against the previous
    # available event within each trip.

    adjusted_filled = (
        events.groupby(
            "trip_id", sort=False
        )["adjusted_seconds"].ffill()
    )

    adjusted_previous = (
        adjusted_filled.groupby(
            events["trip_id"], sort=False
        ).shift()
    )

    bad_events = (
        events["adjusted_seconds"].notna()
        & adjusted_previous.notna()
        & (
            events["adjusted_seconds"]
            < adjusted_previous
        )
    )

    bad_order_trip_count = int(
        events.loc[bad_events, "trip_id"].nunique()
    )

    # Restore adjusted arrival and departure times
    # to their original stop_times rows.

    adjusted = events.pivot(
        index="row_id",
        columns="event",
        values="adjusted_seconds"
    )

    times["adjusted_arrival_seconds"] = (
        times["row_id"].map(adjusted["arrival_seconds"])
    )

    times["adjusted_departure_seconds"] = (
        times["row_id"].map(adjusted["departure_seconds"])
    )

    return times, bad_order_trip_count


# --------------------------------------------------
# TRIP DURATION VALIDATION
# --------------------------------------------------

def calculate_trip_durations(times):

    arrivals = times.sort_values(
        ["trip_id", "stop_sequence"],
        kind="mergesort"
    )

    # Keep the actual first and last stop rows.
    # Do not skip a missing endpoint and silently use
    # a later or earlier valid arrival.

    first_arrivals = (
        arrivals.drop_duplicates("trip_id", keep="first")
        .set_index("trip_id")["adjusted_arrival_seconds"]
    )

    last_arrivals = (
        arrivals.drop_duplicates("trip_id", keep="last")
        .set_index("trip_id")["adjusted_arrival_seconds"]
    )

    trip_ids = pd.Index(
        times["trip_id"].dropna().unique(),
        name="trip_id"
    )

    durations = pd.DataFrame(index=trip_ids)

    durations["start"] = first_arrivals.reindex(trip_ids)
    durations["end"] = last_arrivals.reindex(trip_ids)

    durations["duration_seconds"] = (
        durations["end"] - durations["start"]
    )

    durations["duration_hours"] = (
        durations["duration_seconds"] / 3600
    )

    durations["stop_count"] = (
        times.groupby("trip_id", sort=False).size()
        .reindex(trip_ids)
    )

    return durations


# --------------------------------------------------
# SCHEDULED SEGMENT GAP VALIDATION
# --------------------------------------------------

def inspect_segments(times, trips, folder):

    print("  Checking scheduled stop-to-stop intervals...", flush=True)

    ordered = times.sort_values(
        ["trip_id", "stop_sequence"],
        kind="mergesort"
    ).copy()

    grouped = ordered.groupby("trip_id", sort=False)

    ordered["next_stop_id"] = grouped["stop_id"].shift(-1) \
        if "stop_id" in ordered.columns else None

    ordered["next_stop_sequence"] = (
        grouped["stop_sequence"].shift(-1)
    )

    ordered["next_arrival_seconds"] = (
        grouped["adjusted_arrival_seconds"].shift(-1)
    )

    ordered["next_arrival_time"] = (
        grouped["arrival_time"].shift(-1)
    )

    # Scheduled interval:
    # previous stop departure -> next stop arrival.

    ordered["segment_gap_minutes"] = (
        ordered["next_arrival_seconds"]
        - ordered["adjusted_departure_seconds"]
    ) / 60

    valid_gaps = ordered["segment_gap_minutes"].dropna()

    gap_count_over_60 = int(
        (valid_gaps > LARGE_GAP_MINUTES).sum()
    )

    gap_count_over_120 = int(
        (valid_gaps > HIGH_GAP_MINUTES).sum()
    )

    gap_count_over_360 = int(
        (valid_gaps > EXTREME_GAP_MINUTES).sum()
    )

    suspicious = ordered[
        ordered["segment_gap_minutes"] > LARGE_GAP_MINUTES
    ].copy()

    suspicious["dataset"] = folder.name

    # Add route information.

    trip_info = trips.drop_duplicates(
        "trip_id"
    ).set_index("trip_id")

    if "route_id" in trip_info.columns:

        suspicious["route_id"] = (
            suspicious["trip_id"].map(trip_info["route_id"])
        )

    else:
        suspicious["route_id"] = None

    route_lookup = load_route_lookup(folder)

    suspicious["route_short_name"] = (
        suspicious["route_id"].map(
            lambda x: route_lookup.get(x, {}).get("route_short_name")
        )
    )

    suspicious["route_long_name"] = (
        suspicious["route_id"].map(
            lambda x: route_lookup.get(x, {}).get("route_long_name")
        )
    )

    # Add stop names when stops.txt is available.

    stop_lookup = load_stop_lookup(folder)

    if "stop_id" in suspicious.columns:

        suspicious["from_stop_name"] = (
            suspicious["stop_id"].map(stop_lookup)
        )

        suspicious["to_stop_name"] = (
            suspicious["next_stop_id"].map(stop_lookup)
        )

    else:
        suspicious["from_stop_name"] = None
        suspicious["to_stop_name"] = None

    suspicious["review_level"] = "REVIEW_1_TO_2_HOURS"

    suspicious.loc[
        suspicious["segment_gap_minutes"] > HIGH_GAP_MINUTES,
        "review_level"
    ] = "HIGH_REVIEW_OVER_2_HOURS"

    suspicious.loc[
        suspicious["segment_gap_minutes"] > EXTREME_GAP_MINUTES,
        "review_level"
    ] = "EXTREME_REVIEW_OVER_6_HOURS"

    suspicious["segment_gap_hours"] = (
        suspicious["segment_gap_minutes"] / 60
    )

    # Keep the output focused on useful investigation fields.

    output_columns = [
        "dataset",
        "trip_id",
        "route_id",
        "route_short_name",
        "route_long_name",
        "stop_id",
        "from_stop_name",
        "stop_sequence",
        "departure_time",
        "next_stop_id",
        "to_stop_name",
        "next_stop_sequence",
        "next_arrival_time",
        "segment_gap_minutes",
        "segment_gap_hours",
        "review_level"
    ]

    for column in output_columns:
        if column not in suspicious.columns:
            suspicious[column] = None

    suspicious = suspicious[output_columns].copy()

    gap_trip_ids = set(
        suspicious["trip_id"].dropna().unique()
    )

    gap_stats = {
        "segments_over_60m": gap_count_over_60,
        "segments_over_120m": gap_count_over_120,
        "segments_over_360m": gap_count_over_360,
        "trips_with_gaps_over_60m": len(gap_trip_ids)
    }

    return suspicious, gap_trip_ids, gap_stats


# --------------------------------------------------
# DATASET VALIDATION
# --------------------------------------------------

def validate_dataset(folder):

    print(f"\nProcessing dataset: {folder.name}", flush=True)

    trips_file = folder / "trips.txt"
    times_file = folder / "stop_times.txt"

    if not trips_file.exists() or not times_file.exists():
        print("  Skipped: trips.txt or stop_times.txt missing.")
        return None, None

    print("  Loading GTFS files...", flush=True)

    trips = pd.read_csv(trips_file, dtype=str)
    times = pd.read_csv(times_file, dtype=str)

    trips.columns = trips.columns.str.strip()
    times.columns = times.columns.str.strip()

    required = {
        "trip_id",
        "stop_sequence",
        "arrival_time",
        "departure_time"
    }

    if not required.issubset(times.columns):
        print("  Skipped: required stop_times columns missing.")
        return None, None

    if "trip_id" not in trips.columns:
        print("  Skipped: trip_id missing in trips.txt.")
        return None, None

    print("  Converting stop sequences and times...", flush=True)

    times["stop_sequence"] = pd.to_numeric(
        times["stop_sequence"], errors="coerce"
    )

    times["arrival_seconds"] = (
        times["arrival_time"].map(to_seconds)
    )

    times["departure_seconds"] = (
        times["departure_time"].map(to_seconds)
    )

    times = times.sort_values(
        ["trip_id", "stop_sequence"],
        kind="mergesort"
    ).reset_index(drop=True)

    times["row_id"] = range(len(times))

    invalid_sequence = int(
        times["stop_sequence"].isna().sum()
    )

    invalid_arrival = int(
        times["arrival_seconds"].isna().sum()
    )

    invalid_departure = int(
        times["departure_seconds"].isna().sum()
    )

    print("  Checking chronological event order...", flush=True)

    times, bad_order = adjust_event_times(times)

    print("  Calculating trip durations...", flush=True)

    durations = calculate_trip_durations(times)

    missing_duration = int(
        durations["duration_hours"].isna().sum()
    )

    negative_duration = int(
        (durations["duration_hours"] < 0).sum()
    )

    over_12 = int(
        (durations["duration_hours"] > REVIEW_HOURS).sum()
    )

    over_48 = int(
        (durations["duration_hours"] > EXTREME_HOURS).sum()
    )

    print("  Inspecting scheduled segments...", flush=True)

    suspicious_segments, large_gap_trip_ids, gap_stats = (
        inspect_segments(times, trips, folder)
    )

    # --------------------------------------------------
    # REPEATED STOP BLOCK CHECK
    # --------------------------------------------------

    print("  Checking repeated stops in suspicious trips...", flush=True)

    long_trip_ids = set(
        durations.index[
            durations["duration_hours"] > REVIEW_HOURS
        ]
    )

    suspicious_trip_ids = (
        long_trip_ids | large_gap_trip_ids
    )

    repeated_trip_count = 0
    max_repeated_length = 0

    if "stop_id" in times.columns and suspicious_trip_ids:

        suspicious_times = times[
            times["trip_id"].isin(suspicious_trip_ids)
        ].sort_values(
            ["trip_id", "stop_sequence"],
            kind="mergesort"
        )

        total_candidates = suspicious_times["trip_id"].nunique()
        checked = 0

        for trip_id, group in suspicious_times.groupby(
            "trip_id", sort=False
        ):

            repeated_length = find_repeated_block(
                group["stop_id"].tolist()
            )

            if repeated_length > 0:
                repeated_trip_count += 1

                max_repeated_length = max(
                    max_repeated_length,
                    repeated_length
                )

            checked += 1

            if checked % 1000 == 0:
                print(
                    f"    Repeated-block check: "
                    f"{checked}/{total_candidates} trips",
                    flush=True
                )

    elif "stop_id" not in times.columns:
        print("  Warning: stop_id missing; repeated-block check skipped.")

    report = {
        "dataset": folder.name,
        "trips": len(trips),
        "stop_time_rows": len(times),
        "invalid_sequences": invalid_sequence,
        "invalid_arrivals": invalid_arrival,
        "invalid_departures": invalid_departure,
        "trips_with_time_order_issues": bad_order,
        "missing_durations": missing_duration,
        "negative_durations": negative_duration,
        "trips_over_12h": over_12,
        "trips_over_48h": over_48,
        "trips_with_gaps_over_60m": gap_stats[
            "trips_with_gaps_over_60m"
        ],
        "segments_over_60m": gap_stats["segments_over_60m"],
        "segments_over_120m": gap_stats["segments_over_120m"],
        "segments_over_360m": gap_stats["segments_over_360m"],
        "trips_with_repeated_blocks": repeated_trip_count,
        "max_repeated_block_length": max_repeated_length
    }

    return report, suspicious_segments


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    reports = []
    all_suspicious_segments = []

    if not DATASET_ROOT.exists():
        print("Dataset folder not found.")
        return

    folders = sorted(
        folder for folder in DATASET_ROOT.iterdir()
        if folder.is_dir()
    )

    print(f"Found {len(folders)} dataset folders.", flush=True)

    failed_datasets = []

    for number, folder in enumerate(folders, start=1):

        print(
            f"\n========== DATASET {number}/{len(folders)} ==========",
            flush=True
        )

        try:
            report, segments = validate_dataset(folder)

            if report is not None:
                reports.append(report)

                if segments is not None and not segments.empty:
                    all_suspicious_segments.append(segments)

                print(
                    f"  Completed: {folder.name}",
                    flush=True
                )

        except Exception as error:
            failed_datasets.append(folder.name)

            print(
                f"  FAILED: {folder.name} - {error}",
                flush=True
            )

    if not reports:
        print("No valid datasets found.")
        return

    # --------------------------------------------------
    # SAVE VALIDATION OUTPUTS
    # --------------------------------------------------

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    report_df = pd.DataFrame(reports)

    summary_path = (
        OUTPUT_DIR / "travel_time_validation_summary.csv"
    )

    report_df.to_csv(summary_path, index=False)

    if all_suspicious_segments:

        segment_df = pd.concat(
            all_suspicious_segments,
            ignore_index=True
        )

    else:

        segment_df = pd.DataFrame(columns=[
            "dataset",
            "trip_id",
            "route_id",
            "route_short_name",
            "route_long_name",
            "stop_id",
            "from_stop_name",
            "stop_sequence",
            "departure_time",
            "next_stop_id",
            "to_stop_name",
            "next_stop_sequence",
            "next_arrival_time",
            "segment_gap_minutes",
            "segment_gap_hours",
            "review_level"
        ])

    segment_path = (
        OUTPUT_DIR / "suspicious_trip_segments.csv"
    )

    segment_df.to_csv(segment_path, index=False)

    # --------------------------------------------------
    # PRINT FINAL SUMMARY
    # --------------------------------------------------

    print("\n========== STOP-TIME VALIDATION SUMMARY ==========")

    print(report_df.to_string(index=False))

    print("\n========== VALIDATION OUTPUTS ==========")

    print(f"Datasets discovered: {len(folders)}")
    print(f"Datasets completed: {len(reports)}")
    print(f"Datasets failed/skipped: {len(failed_datasets)}")

    print(
        f"Suspicious scheduled segments: {len(segment_df)}"
    )

    print(f"\nSummary saved: {summary_path}")
    print(f"Segment details saved: {segment_path}")

    if failed_datasets:
        print("\nDatasets requiring attention:")

        for name in failed_datasets:
            print(f"  - {name}")

    print("\n========== VALIDATION NOTES ==========")

    print("GTFS scheduled times are not actual observed travel times.")
    print("GTFS times above 24:00 are valid.")
    print("Durations over 12/48 hours are review flags.")
    print("Scheduled intervals over 60 minutes are review flags.")
    print("Intervals over 2/6 hours receive higher review levels.")
    print("Repeated stop blocks require manual investigation.")
    print("Long gaps do not automatically prove a trip is invalid.")
    print("Original GTFS files were not modified.")

    print("\n========== VALIDATION COMPLETED ==========")


if __name__ == "__main__":
    main()
