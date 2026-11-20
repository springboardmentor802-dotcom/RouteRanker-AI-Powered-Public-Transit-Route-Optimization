
from pathlib import Path
import re
import pandas as pd
import numpy as np

# ============================================================
# CONFIGURATION
# ============================================================

DATASET_ROOT = Path("dataset")
OUTPUT_DIR = Path("processed_data/schedule_activity_all_datasets")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DATASETS = [
    "Ahmedabad gtfs_compat",
    "bangalore mtc",
    "bus",
    "chennai-unified-gtfs",
    "delhi-dtc-20feb19",
    "KochiTransport",
    "mumbai gtfs_compat",
    "pune mdb-3137-202610080025",
    "Rajkot gtfs_compat",
    "telangana_opendata_gtfs_tgsrtc_08_february_2026",
]

DATA_TYPE = "GTFS_schedule_derived_proxy"

# ============================================================
# HELPERS
# ============================================================

def read_gtfs(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def parse_gtfs_time(value):
    """Parse GTFS HH:MM:SS, including valid hours above 24."""
    try:
        parts = str(value).strip().split(":")
        if len(parts) != 3:
            return np.nan

        hours, minutes, seconds = map(int, parts)

        if hours < 0 or not (0 <= minutes < 60):
            return np.nan
        if not (0 <= seconds < 60):
            return np.nan

        return hours * 3600 + minutes * 60 + seconds

    except (ValueError, TypeError):
        return np.nan


def date_string(value):
    try:
        return pd.to_datetime(
            str(value), format="%Y%m%d", errors="coerce"
        ).strftime("%Y-%m-%d")
    except Exception:
        return ""


def safe_name(value):
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", value).strip("_")


def add_exclusion(records, dataset_id, folder, row, reason):
    records.append({
        "dataset_id": dataset_id,
        "dataset_folder": folder,
        "trip_id": row.get("trip_id", ""),
        "route_id": row.get("route_id", ""),
        "service_id": row.get("service_id", ""),
        "duration_hours": row.get("duration_hours", np.nan),
        "max_stop_gap_hours": row.get("max_stop_gap_hours", np.nan),
        "exclusion_reason": reason,
    })


# ============================================================
# MAIN PROCESSING
# ============================================================

all_activity = []
all_summaries = []
all_exclusions = []

for folder_name in DATASETS:

    # Trips excluded from the analysis scope, not data-quality failures.
    out_of_scope_trip_count = 0

    print("\n" + "=" * 75)
    print("PROCESSING:", folder_name)
    print("=" * 75)

    base = DATASET_ROOT / folder_name
    dataset_id = safe_name(folder_name)

    required = [
        "trips.txt",
        "stop_times.txt",
        "stops.txt",
        "routes.txt",
        "calendar.txt",
    ]

    missing_files = [
        name for name in required if not (base / name).exists()
    ]

    if missing_files:
        raise FileNotFoundError(
            f"{folder_name}: missing required GTFS files: {missing_files}"
        )

    trips = read_gtfs(base / "trips.txt")
    stop_times = read_gtfs(base / "stop_times.txt")
    stops = read_gtfs(base / "stops.txt")
    routes = read_gtfs(base / "routes.txt")
    calendar = read_gtfs(base / "calendar.txt")

    # --------------------------------------------------------
    # 1. Chennai: retain MTC bus routes only
    # --------------------------------------------------------

    if folder_name == "chennai-unified-gtfs":

        if "agency_id" not in routes.columns:
            raise ValueError(
                "Chennai routes.txt has no agency_id; "
                "cannot safely isolate MTC bus routes."
            )

        mtc_agency_ids = set()

        agency_file = base / "agency.txt"

        if agency_file.exists():
            agency = read_gtfs(agency_file)

            if {"agency_id", "agency_name"}.issubset(agency.columns):
                mtc_agency_ids = set(
                    agency.loc[
                        agency["agency_name"].str.contains(
                            "MTC", case=False, na=False
                        ),
                        "agency_id"
                    ]
                )

        # Previously audited MTC agency ID.
        if not mtc_agency_ids:
            mtc_agency_ids = {"69"}

        mtc_routes = routes[
            routes["agency_id"].isin(mtc_agency_ids)
        ].copy()

        mtc_route_ids = set(mtc_routes["route_id"])

        non_mtc_trips = trips[
            ~trips["route_id"].isin(mtc_route_ids)
        ]
        out_of_scope_trip_count = len(non_mtc_trips)

        for _, row in non_mtc_trips.iterrows():
            add_exclusion(
                all_exclusions,
                dataset_id,
                folder_name,
                row,
                "Outside MTC bus scope: non-MTC route"
            )

        trips = trips[
            trips["route_id"].isin(mtc_route_ids)
        ].copy()

        routes = mtc_routes.copy()

        print("Chennai scope: MTC bus routes only")
        print("MTC routes:", len(routes))
        print("MTC trips:", len(trips))
        print("Non-MTC trips excluded:", len(non_mtc_trips))

    # --------------------------------------------------------
    # 2. Normalize identifiers and parse times
    # --------------------------------------------------------

    for frame in [trips, stop_times, routes, stops, calendar]:
        if "trip_id" in frame.columns:
            frame["trip_id"] = frame["trip_id"].astype(str)
        if "route_id" in frame.columns:
            frame["route_id"] = frame["route_id"].astype(str)
        if "service_id" in frame.columns:
            frame["service_id"] = frame["service_id"].astype(str)
        if "stop_id" in frame.columns:
            frame["stop_id"] = frame["stop_id"].astype(str)

    stop_times["stop_sequence_num"] = pd.to_numeric(
        stop_times["stop_sequence"], errors="coerce"
    )

    stop_times["departure_seconds"] = (
        stop_times["departure_time"].map(parse_gtfs_time)
    )

    stop_times["arrival_seconds"] = (
        stop_times["arrival_time"].map(parse_gtfs_time)
    )

    # Departure is preferred; arrival is fallback.
    stop_times["event_seconds"] = (
        stop_times["departure_seconds"].where(
            stop_times["departure_seconds"].notna(),
            stop_times["arrival_seconds"]
        )
    )

    # --------------------------------------------------------
    # 3. Attach route and service information to stop events
    # --------------------------------------------------------

    trip_columns = [
        "trip_id", "route_id", "service_id"
    ]

    if "direction_id" in trips.columns:
        trip_columns.append("direction_id")

    event_data = stop_times.merge(
        trips[trip_columns],
        on="trip_id",
        how="inner",
        validate="many_to_one"
    )

    event_data = event_data.sort_values(
        ["trip_id", "stop_sequence_num"],
        kind="stable"
    )

    # --------------------------------------------------------
    # 4. Calculate trip duration and maximum stop-to-stop gap
    # --------------------------------------------------------

    usable_events = event_data[
        event_data["event_seconds"].notna()
    ].copy()

    trip_stats = (
        usable_events.groupby("trip_id", sort=False)
        .agg(
            first_seconds=("event_seconds", "first"),
            last_seconds=("event_seconds", "last"),
            stop_event_count=("event_seconds", "size")
        )
        .reset_index()
    )

    usable_events["gap_hours"] = (
        usable_events.groupby("trip_id")["event_seconds"]
        .diff() / 3600
    )

    gap_stats = (
        usable_events.groupby("trip_id")["gap_hours"]
        .max()
        .rename("max_stop_gap_hours")
        .reset_index()
    )

    trip_stats = trip_stats.merge(
        gap_stats, on="trip_id", how="left"
    )

    trip_stats["duration_hours"] = (
        trip_stats["last_seconds"] -
        trip_stats["first_seconds"]
    ) / 3600

    trip_stats = trip_stats.merge(
        trips[trip_columns],
        on="trip_id",
        how="left",
        validate="one_to_one"
    )

    # --------------------------------------------------------
    # 5. Identify trips without usable stop-time events
    # --------------------------------------------------------

    trips_with_events = set(trip_stats["trip_id"])

    no_event_trips = trips[
        ~trips["trip_id"].isin(trips_with_events)
    ]

    excluded_ids = set()

    for _, row in no_event_trips.iterrows():
        if folder_name == "delhi-dtc-20feb19":
            exclusion_reason = "No matching stop_times records"
        else:
            exclusion_reason = "No usable stop-time events"

        add_exclusion(
            all_exclusions,
            dataset_id,
            folder_name,
            row,
            exclusion_reason
        )
        excluded_ids.add(row["trip_id"])

    # --------------------------------------------------------
    # 6. Apply dataset-specific quality rules
    # --------------------------------------------------------

    for _, row in trip_stats.iterrows():

        trip_id = row["trip_id"]
        duration = row["duration_hours"]
        max_gap = row["max_stop_gap_hours"]

        reason = ""

        if pd.isna(duration):
            reason = "Missing first or last usable trip time"

        elif duration < 0:
            reason = "Negative trip duration"

        elif (
            folder_name == "Ahmedabad gtfs_compat"
            and duration > 24
            and pd.notna(max_gap)
            and max_gap > 6
        ):
            reason = (
                "Ahmedabad-specific quality rule: "
                "duration over 24h and stop gap over 6h"
            )

        elif (
            folder_name ==
            "telangana_opendata_gtfs_tgsrtc_08_february_2026"
            and duration > 48
        ):
            reason = (
                "Telangana-specific quality rule: "
                "trip duration over 48h"
            )

        if reason:
            add_exclusion(
                all_exclusions,
                dataset_id,
                folder_name,
                row,
                reason
            )
            excluded_ids.add(trip_id)

    valid_trip_ids = (
        set(trip_stats["trip_id"]) - excluded_ids
    )

    # --------------------------------------------------------
    # 7. Prepare valid scheduled stop events
    # --------------------------------------------------------

    valid = usable_events[
        usable_events["trip_id"].isin(valid_trip_ids)
    ].copy()

    valid = valid.sort_values(
        ["trip_id", "stop_sequence_num"],
        kind="stable"
    )

    # --------------------------------------------------------
    # 8. Calculate schedule-derived stop activity weights
    # --------------------------------------------------------

    stop_counts = (
        valid.groupby("stop_id")
        .size()
        .rename("scheduled_stop_event_count")
    )

    stop_usage = (
        stops[["stop_id"]]
        .drop_duplicates()
        .merge(
            stop_counts,
            on="stop_id",
            how="left"
        )
    )

    stop_usage["scheduled_stop_event_count"] = (
        stop_usage["scheduled_stop_event_count"].fillna(0)
    )

    max_stop_events = (
        stop_usage["scheduled_stop_event_count"].max()
    )

    if max_stop_events > 0:
        stop_usage["scheduled_stop_activity_weight"] = (
            stop_usage["scheduled_stop_event_count"] /
            max_stop_events
        )
    else:
        stop_usage["scheduled_stop_activity_weight"] = 0.0

    weights = stop_usage.set_index("stop_id")[
        "scheduled_stop_activity_weight"
    ]

    valid["scheduled_stop_activity_weight"] = (
        valid["stop_id"].map(weights).fillna(0)
    )

    # --------------------------------------------------------
    # 9. Service-day hour and trip-start calculation
    # --------------------------------------------------------

    valid["absolute_service_hour"] = (
        valid["event_seconds"] // 3600
    ).astype(int)

    valid["clock_hour"] = (
        valid["absolute_service_hour"] % 24
    )

    valid["service_day_offset"] = (
        valid["absolute_service_hour"] // 24
    )

    valid["is_trip_start"] = (
        valid.groupby("trip_id").cumcount() == 0
    ).astype(int)

    # --------------------------------------------------------
    # 10. Prepare calendar weekday/weekend flags
    # --------------------------------------------------------

    weekday_cols = [
        "monday", "tuesday", "wednesday",
        "thursday", "friday"
    ]

    weekend_cols = ["saturday", "sunday"]

    calendar["runs_weekday"] = (
        calendar[weekday_cols]
        .apply(pd.to_numeric, errors="coerce")
        .fillna(0)
        .sum(axis=1) > 0
    ).astype(int)

    calendar["runs_weekend"] = (
        calendar[weekend_cols]
        .apply(pd.to_numeric, errors="coerce")
        .fillna(0)
        .sum(axis=1) > 0
    ).astype(int)

    calendar["service_calendar_start"] = (
        calendar["start_date"].map(date_string)
    )

    calendar["service_calendar_end"] = (
        calendar["end_date"].map(date_string)
    )

    # Collapse repeated service IDs defensively.
    calendar_map = (
        calendar.groupby("service_id", as_index=False)
        .agg(
            runs_weekday=("runs_weekday", "max"),
            runs_weekend=("runs_weekend", "max"),
            service_calendar_start=("service_calendar_start", "min"),
            service_calendar_end=("service_calendar_end", "max")
        )
    )

    valid = valid.merge(
        calendar_map,
        on="service_id",
        how="left",
        validate="many_to_one"
    )

    # Record trips whose service calendar could not be matched.
    missing_calendar_ids = set(
        valid.loc[
            valid["runs_weekday"].isna() &
            valid["runs_weekend"].isna(),
            "trip_id"
        ]
    )

    if missing_calendar_ids:
        for trip_id in missing_calendar_ids:
            row = trips[trips["trip_id"] == trip_id].iloc[0]
            add_exclusion(
                all_exclusions,
                dataset_id,
                folder_name,
                row,
                "No matching calendar service"
            )

        valid = valid[
            ~valid["trip_id"].isin(missing_calendar_ids)
        ].copy()

        valid_trip_ids -= missing_calendar_ids

    # --------------------------------------------------------
    # 11. Aggregate weekday and weekend activity separately
    # --------------------------------------------------------

    route_name_col = (
        "route_long_name"
        if "route_long_name" in routes.columns
        else None
    )

    if route_name_col:
        route_names = routes[
            ["route_id", route_name_col]
        ].rename(columns={
            route_name_col: "route_name"
        })
    else:
        route_names = routes[["route_id"]].copy()
        route_names["route_name"] = ""

    for day_type, flag in [
        ("weekday", "runs_weekday"),
        ("weekend", "runs_weekend")
    ]:

        subset = valid[valid[flag] == 1].copy()

        if subset.empty:
            continue

        grouped = (
            subset.groupby(
                [
                    "route_id",
                    "clock_hour",
                    "service_day_offset"
                ],
                as_index=False
            )
            .agg(
                scheduled_stop_events=("trip_id", "size"),
                scheduled_stop_activity_index=(
                    "scheduled_stop_activity_weight", "sum"
                ),
                scheduled_trip_starts=("is_trip_start", "sum"),
                service_calendar_start=(
                    "service_calendar_start", "min"
                ),
                service_calendar_end=(
                    "service_calendar_end", "max"
                )
            )
        )

        grouped = grouped.merge(
            route_names,
            on="route_id",
            how="left"
        )

        grouped.insert(0, "dataset_id", dataset_id)
        grouped.insert(1, "dataset_folder", folder_name)

        grouped["day_type"] = day_type
        grouped["data_type"] = DATA_TYPE
        grouped["passenger_count_available"] = False

        all_activity.append(grouped)

    # --------------------------------------------------------
    # 12. Dataset-level summary
    # --------------------------------------------------------

    raw_trip_count = len(trips)
    excluded_for_dataset = [
        x for x in all_exclusions
        if x["dataset_id"] == dataset_id
    ]

    quality_exclusions = [
        x for x in excluded_for_dataset
        if x["exclusion_reason"] !=
        "Outside MTC bus scope: non-MTC route"
    ]

    # Deduplicate quality-excluded trip IDs.
    excluded_trip_ids = {
        x["trip_id"] for x in quality_exclusions
    }

    included_trip_ids = valid_trip_ids

    summary = {
        "dataset_id": dataset_id,
        "dataset_folder": folder_name,
        "raw_trip_count_in_scope": raw_trip_count,
        "trips_with_usable_stop_events": len(trip_stats),
        "included_trip_count": len(included_trip_ids),
        "excluded_trip_count": len(excluded_trip_ids),
        "quality_excluded_trip_count": len(excluded_trip_ids),
        "out_of_scope_trip_count": out_of_scope_trip_count,
        "included_stop_event_count": len(valid),
        "included_route_count": valid["route_id"].nunique(),
        "weekday_activity_rows": 0,
        "weekend_activity_rows": 0,
        "data_type": DATA_TYPE,
        "passenger_count_available": False,
    }

    if all_activity:
        current = pd.concat(
            [x for x in all_activity
             if not x.empty and
             x["dataset_id"].iloc[0] == dataset_id],
            ignore_index=True
        )

        summary["weekday_activity_rows"] = int(
            (current["day_type"] == "weekday").sum()
        )
        summary["weekend_activity_rows"] = int(
            (current["day_type"] == "weekend").sum()
        )

    all_summaries.append(summary)

    print("Trips in scope:", raw_trip_count)
    print("Trips with usable events:", len(trip_stats))
    print("Included trips:", len(included_trip_ids))
    print("Excluded trips:", len(excluded_trip_ids))
    print("Included stop events:", len(valid))


# ============================================================
# 13. SAVE COMBINED OUTPUTS
# ============================================================

if not all_activity:
    raise RuntimeError("No schedule activity rows were generated.")

combined = pd.concat(all_activity, ignore_index=True)

combined = combined[
    [
        "dataset_id",
        "dataset_folder",
        "route_id",
        "route_name",
        "clock_hour",
        "service_day_offset",
        "day_type",
        "scheduled_stop_events",
        "scheduled_stop_activity_index",
        "scheduled_trip_starts",
        "data_type",
        "passenger_count_available",
        "service_calendar_start",
        "service_calendar_end",
    ]
].sort_values(
    [
        "dataset_id",
        "route_id",
        "day_type",
        "clock_hour",
        "service_day_offset"
    ]
)

summary_df = pd.DataFrame(all_summaries)
exclusions_df = pd.DataFrame(all_exclusions)

combined.to_csv(
    OUTPUT_DIR / "route_hour_schedule_activity.csv",
    index=False
)

summary_df.to_csv(
    OUTPUT_DIR / "dataset_summary.csv",
    index=False
)

exclusions_df.to_csv(
    OUTPUT_DIR / "data_quality_exclusions.csv",
    index=False
)

# ============================================================
# 14. METHODOLOGY REPORT
# ============================================================

methodology = """
# All-Dataset GTFS Schedule Activity Methodology

## Purpose
This pipeline calculates route-hour scheduled stop activity from GTFS
schedule records across ten dataset folders.

## Important interpretation
The results are GTFS schedule-derived proxies. They are NOT observed
passenger counts, boardings, alightings, ridership, occupancy, or
passenger demand.

All output rows use:
- data_type = GTFS_schedule_derived_proxy
- passenger_count_available = False

## Measures
- scheduled_stop_events: number of scheduled stop-time records in a
  route, clock-hour, service-day-offset and day-type group.
- scheduled_stop_activity_index: sum of normalized scheduled stop
  activity weights. Each stop's weight is based on its share of the
  dataset's maximum scheduled stop-event count.
- scheduled_trip_starts: number of trips whose first usable stop event
  occurs in that group.
- clock_hour: hour of day, from 0 through 23.
- service_day_offset: number of 24-hour periods after the GTFS
  service-day start.

## GTFS times
GTFS times above 24:00:00 are retained and interpreted as service-day
continuations. They are not automatically treated as invalid.

## Calendar
Weekday and weekend flags are derived from calendar.txt weekday flags.
The pipeline reports base calendar date ranges. It does not expand
every calendar service into individual operating dates.

## Dataset-specific scope and quality rules
- Chennai: MTC bus routes only. CMRL Metro and Southern Railway are
  outside this bus analysis. The 1,388 non-MTC trip records are
  recorded as out-of-scope exclusions, not data-quality failures.
- Delhi DTC: 7,904 trip records have no matching stop_times.txt
  records and are excluded from activity aggregation. The remaining
  8,658 trips have usable stop-time events.
- Ahmedabad: exclude trips whose calculated duration exceeds 24 hours
  AND whose maximum consecutive stop-time gap exceeds 6 hours.
- Telangana: exclude trips whose calculated duration exceeds 48 hours.
- Other datasets: no duration-based exclusion is applied by this
  pipeline. Trips without usable stop-time events and trips with
  negative calculated durations are excluded as data-quality failures.

The Ahmedabad and Telangana thresholds are dataset-specific
heuristics based on the observed anomalies. They are not GTFS rules.

## Weight limitation
The scheduled stop activity weight is calculated from scheduled
stop-event frequency. It has not been validated against observed
passenger counts. It must not be interpreted as a passenger estimate.

## Important limitations
- GTFS schedules describe planned service, not necessarily operated
  service.
- The pipeline does not contain observed passenger counts.
- Calendar flags describe service patterns, not actual daily operations.
- Weekday/weekend output rows are schedule-pattern summaries, not
  measured average daily passenger or vehicle activity.
- The unidentified operator represented by the `bus` folder retains
  its folder name as its dataset identity.
"""

(OUTPUT_DIR / "methodology.md").write_text(
    methodology.strip() + "\n",
    encoding="utf-8"
)

# ============================================================
# 15. FINAL VALIDATION PRINTS
# ============================================================

print("\n" + "=" * 75)
print("ALL-DATASET SCHEDULE ACTIVITY BUILD COMPLETE")
print("=" * 75)

print("Output directory:", OUTPUT_DIR)
print("Combined activity rows:", len(combined))
print("Datasets processed:", summary_df["dataset_id"].nunique())
print("Quality exclusion records:", len(exclusions_df))

print("\nDataset summary:")
print(summary_df.to_string(index=False))

print("\nExclusion reasons:")
if not exclusions_df.empty:
    print(
        exclusions_df.groupby(
            ["dataset_folder", "exclusion_reason"]
        ).size().to_string()
    )

print("\nPassenger counts available: False")
print("Data type:", DATA_TYPE)

print("\nGenerated files:")
for file in sorted(OUTPUT_DIR.iterdir()):
    if file.is_file():
        print(file.name, "-", round(file.stat().st_size / 1024, 2), "KB")
