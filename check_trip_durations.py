
import pandas as pd
from pathlib import Path

DATASET_ROOT = Path("dataset")

REVIEW_HOURS = 12
EXTREME_HOURS = 48
LARGE_GAP_MINUTES = 60
MIN_REPEATED_BLOCK_LENGTH = 5
MAX_REPEATED_BLOCK_LENGTH = 30

SECONDS_PER_DAY = 86400
MIDNIGHT_PREVIOUS_LIMIT = 18 * 3600
MIDNIGHT_CURRENT_LIMIT = 6 * 3600


def to_seconds(value):
    """Parse GTFS time, including hours greater than 24."""
    try:
        h, m, s = map(int, str(value).strip().split(":"))
        if h < 0 or not (0 <= m < 60 and 0 <= s < 60):
            return None
        return h * 3600 + m * 60 + s
    except (ValueError, AttributeError):
        return None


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


def validate_dataset(folder):
    print(f"\nProcessing dataset: {folder.name}", flush=True)

    trips_file = folder / "trips.txt"
    times_file = folder / "stop_times.txt"

    if not trips_file.exists() or not times_file.exists():
        print("Skipped: trips.txt or stop_times.txt missing.")
        return None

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
        print("Skipped: required stop_times columns missing.")
        return None

    if "trip_id" not in trips.columns:
        print("Skipped: trip_id missing in trips.txt.")
        return None

    print("  Converting stop sequences and times...", flush=True)

    times["stop_sequence"] = pd.to_numeric(
        times["stop_sequence"], errors="coerce"
    )

    times["arrival_seconds"] = times["arrival_time"].map(to_seconds)
    times["departure_seconds"] = times["departure_time"].map(to_seconds)

    times = times.sort_values(
        ["trip_id", "stop_sequence"]
    ).reset_index(drop=True)

    invalid_sequence = int(times["stop_sequence"].isna().sum())
    invalid_arrival = int(times["arrival_seconds"].isna().sum())
    invalid_departure = int(times["departure_seconds"].isna().sum())

    print("  Checking chronological event order...", flush=True)

    events = times[
        [
            "trip_id",
            "stop_sequence",
            "arrival_seconds",
            "departure_seconds"
        ]
    ].melt(
        id_vars=["trip_id", "stop_sequence"],
        value_vars=["arrival_seconds", "departure_seconds"],
        var_name="event",
        value_name="seconds"
    )

    events["event_order"] = events["event"].map({
        "arrival_seconds": 0,
        "departure_seconds": 1
    })

    events = events.sort_values(
        ["trip_id", "stop_sequence", "event_order"]
    ).reset_index(drop=True)

    grouped_seconds = events.groupby(
        "trip_id", sort=False
    )["seconds"]

    previous = (
        grouped_seconds.ffill()
        .groupby(events["trip_id"], sort=False)
        .shift()
    )

    rollover = (
        events["seconds"].notna()
        & previous.notna()
        & (previous >= MIDNIGHT_PREVIOUS_LIMIT)
        & (previous < SECONDS_PER_DAY)
        & (events["seconds"] <= MIDNIGHT_CURRENT_LIMIT)
    )

    events["day_offset"] = (
        rollover.groupby(events["trip_id"], sort=False).cumsum()
        * SECONDS_PER_DAY
    )

    events["adjusted_seconds"] = (
        events["seconds"] + events["day_offset"]
    )

    adjusted_filled = (
        events.groupby("trip_id", sort=False)["adjusted_seconds"].ffill()
    )

    adjusted_previous = (
        adjusted_filled.groupby(events["trip_id"], sort=False).shift()
    )

    bad_events = (
        events["adjusted_seconds"].notna()
        & adjusted_previous.notna()
        & (
            events["adjusted_seconds"]
            < adjusted_previous
        )
    )

    bad_order = int(
        events.loc[bad_events, "trip_id"].nunique()
    )

    print("  Calculating trip durations...", flush=True)

    arrivals = events[
        events["event"] == "arrival_seconds"
    ].copy()

    arrivals = arrivals.sort_values(
        ["trip_id", "stop_sequence"]
    )

    first_arrival = arrivals.groupby("trip_id").first()
    last_arrival = arrivals.groupby("trip_id").last()

    durations = pd.DataFrame({
        "start": first_arrival["adjusted_seconds"],
        "end": last_arrival["adjusted_seconds"],
        "stop_count": times.groupby("trip_id", sort=False).size()
    })

    durations["duration_seconds"] = (
        durations["end"] - durations["start"]
    )

    durations["duration_hours"] = (
        durations["duration_seconds"] / 3600
    )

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

    print("  Checking large time gaps...", flush=True)

    arrivals["gap_minutes"] = (
        arrivals.groupby("trip_id", sort=False)["adjusted_seconds"].diff()
        / 60
    )

    large_gap_trip_ids = set(
        arrivals.loc[
            arrivals["gap_minutes"] > LARGE_GAP_MINUTES,
            "trip_id"
        ].unique()
    )

    trips_with_large_gaps = len(large_gap_trip_ids)

    # Only investigate repeated blocks in suspicious trips.
    print("  Checking repeated stops in suspicious trips...", flush=True)

    long_trip_ids = set(
        durations.index[
            durations["duration_hours"] > REVIEW_HOURS
        ]
    )

    suspicious_trip_ids = long_trip_ids | large_gap_trip_ids

    repeated_trip_count = 0
    max_repeated_length = 0

    if "stop_id" in times.columns and suspicious_trip_ids:
        suspicious_times = times[
            times["trip_id"].isin(suspicious_trip_ids)
        ]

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

    return {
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
        "trips_with_gaps_over_60m": trips_with_large_gaps,
        "trips_with_repeated_blocks": repeated_trip_count,
        "max_repeated_block_length": max_repeated_length
    }


def main():
    reports = []

    if not DATASET_ROOT.exists():
        print("Dataset folder not found.")
        return

    folders = sorted(
        folder for folder in DATASET_ROOT.iterdir()
        if folder.is_dir()
    )

    print(f"Found {len(folders)} dataset folders.", flush=True)

    for number, folder in enumerate(folders, start=1):
        print(
            f"\n========== DATASET {number}/{len(folders)} ==========",
            flush=True
        )

        report = validate_dataset(folder)

        if report is not None:
            reports.append(report)

            print(
                f"  Completed: {folder.name}",
                flush=True
            )

    if not reports:
        print("No valid datasets found.")
        return

    report_df = pd.DataFrame(reports)

    print("\n========== STOP-TIME VALIDATION SUMMARY ==========")
    print(report_df.to_string(index=False))

    print("\n========== VALIDATION NOTES ==========")
    print("Durations over 12/48 hours are review flags.")
    print("Gaps over 60 minutes are review flags.")
    print("Repeated stop blocks require manual investigation.")
    print("Repeated-block checks cover suspicious trips only.")
    print("These checks do not automatically prove a trip is invalid.")
    print("Original GTFS files were not modified.")

    print("\n========== VALIDATION COMPLETED ==========")


if __name__ == "__main__":
    main()
