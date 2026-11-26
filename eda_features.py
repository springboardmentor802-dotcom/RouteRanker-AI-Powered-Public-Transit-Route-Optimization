
from pathlib import Path
from itertools import combinations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(".")
DATASET_DIR = BASE_DIR / "dataset"
FEATURE_DIR = BASE_DIR / "processed_data"
OUTPUT_DIR = FEATURE_DIR / "eda"

EXPECTED_DATASETS = 10
LOW_SERVICE_QUANTILE = 0.25
OVERLAP_THRESHOLD = 0.30
MIN_SHARED_STOPS = 3
CHART_DPI = 150

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# The extra Telangana feature file is not one of the
# 10 canonical dataset feature files.
EXCLUDED_FEATURE_FILES = {
    "telangana_route_features.csv"
}

HOURLY_COLUMNS = [
    f"departures_hour_{hour:02d}"
    for hour in range(24)
]


# ============================================================
# 2. GENERAL HELPERS
# ============================================================

def save_chart(filename):
    """Save the current Matplotlib chart."""
    plt.tight_layout()
    plt.savefig(filename, dpi=CHART_DPI, bbox_inches="tight")
    plt.close()


def read_csv_required(path, required_columns):
    """Read a CSV and check its required columns."""
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    df = pd.read_csv(path)

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"{path.name} is missing columns: {missing}"
        )

    return df


def safe_number(value):
    """Convert a value to a number or return NaN."""
    return pd.to_numeric(value, errors="coerce")


def parse_gtfs_time(value):
    """
    Convert GTFS HH:MM:SS into seconds.

    GTFS permits hours greater than 24, so do not use
    datetime.time or reject values such as 25:10:00.
    """
    if pd.isna(value):
        return np.nan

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

    except (TypeError, ValueError):
        return np.nan


def get_feature_files():
    """Find the 10 intended route-feature CSV files."""
    files = sorted(
        path
        for path in FEATURE_DIR.glob("*_route_features.csv")
        if path.name not in EXCLUDED_FEATURE_FILES
        and "_train_features" not in path.name
        and "_validation_features" not in path.name
    )

    if len(files) != EXPECTED_DATASETS:
        raise ValueError(
            f"Expected {EXPECTED_DATASETS} route-feature files, "
            f"but found {len(files)}.\n"
            "Check processed_data and the excluded filenames."
        )

    return files


def get_gtfs_folders():
    """Find GTFS folders containing the four required files."""
    folders = []

    for folder in sorted(DATASET_DIR.iterdir()):
        if not folder.is_dir():
            continue

        required = [
            "stops.txt",
            "routes.txt",
            "trips.txt",
            "stop_times.txt"
        ]

        if all((folder / name).exists() for name in required):
            folders.append(folder)

    return folders


# ============================================================
# 3. STATISTICAL EDA FOR EACH FEATURE DATASET
# ============================================================

def analyze_feature_dataset(feature_file):
    dataset_name = feature_file.name.replace(
        "_route_features.csv", ""
    )

    output_folder = OUTPUT_DIR / dataset_name
    output_folder.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(feature_file)

    required_columns = [
        "route_id",
        "total_trips",
        "mean_trip_duration_minutes",
        "mean_trip_straight_line_distance_km"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"{feature_file.name}: missing columns "
            f"{missing_columns}"
        )

    if df.empty:
        raise ValueError(f"{feature_file.name} is empty.")

    df["total_trips"] = safe_number(df["total_trips"])
    df["mean_trip_duration_minutes"] = safe_number(
        df["mean_trip_duration_minutes"]
    )
    df["mean_trip_straight_line_distance_km"] = safe_number(
        df["mean_trip_straight_line_distance_km"]
    )

    print("\n" + "=" * 70)
    print(f"EDA: {dataset_name}")
    print("=" * 70)

    print(f"Dataset shape: {df.shape}")
    print(f"Number of routes: {df['route_id'].nunique()}")

    # Numerical summary
    numeric = df.select_dtypes(include="number")
    numerical_summary = numeric.describe().round(2)

    numerical_summary.to_csv(
        output_folder / "numerical_summary.csv"
    )

    print("\nNUMERICAL SUMMARY")
    #print(numerical_summary.to_string())
    print("Numerical summary saved to CSV.")

    # Missing values
    missing = df.isna().sum()
    missing_report = missing[missing > 0]

    missing.to_csv(
        output_folder / "missing_values.csv",
        header=["missing_count"]
    )

    print("\nMISSING VALUES")

    if missing_report.empty:
        print("No missing values.")
    else:
        #print(missing_report.to_string())
        print("Missing-value report saved to CSV.")

    # Route table columns
    route_columns = [
        col for col in [
            "route_id",
            "route_long_name",
            "total_trips",
            "distinct_stops_served",
            "unique_stops",
            "mean_trip_duration_minutes",
            "mean_trip_straight_line_distance_km"
        ]
        if col in df.columns
    ]

    # Top routes
    top_routes = df.nlargest(10, "total_trips")

    top_routes[route_columns].to_csv(
        output_folder / "top_routes.csv",
        index=False
    )

    #print("\nTOP 10 ROUTES BY SCHEDULED TRIPS")
    #print(top_routes[route_columns].to_string(index=False))
    print("\nTOP 10 ROUTES BY SCHEDULED TRIPS")
    print("Top 10 routes saved to CSV.")

    # Bottom routes
    bottom_routes = df.nsmallest(10, "total_trips")

    bottom_routes[route_columns].to_csv(
    output_folder / "bottom_routes.csv",
    index=False

    )

    print("\nBOTTOM 10 ROUTES BY SCHEDULED TRIPS")
    #print(bottom_routes[route_columns].to_string(index=False))
    print("Bottom 10 routes saved to CSV.")

    # Chart 1: Scheduled trip distribution
    values = df["total_trips"].dropna()

    if not values.empty:
        plt.figure(figsize=(9, 5))
        plt.hist(values, bins=40)
        plt.title(f"Scheduled Trip Distribution - {dataset_name}")
        plt.xlabel("Scheduled trips per route")
        plt.ylabel("Number of routes")

        save_chart(
            output_folder / "trip_distribution.png"
        )

    # Chart 2: Distance distribution
    values = df[
        "mean_trip_straight_line_distance_km"
    ].dropna()

    if not values.empty:
        plt.figure(figsize=(9, 5))
        plt.hist(values, bins=40)
        plt.title(f"Mean Trip Distance - {dataset_name}")
        plt.xlabel("Estimated straight-line distance (km)")
        plt.ylabel("Number of routes")

        save_chart(
            output_folder / "distance_distribution.png"
        )

    # Chart 3: Duration distribution
    values = df[
        "mean_trip_duration_minutes"
    ].dropna()

    if not values.empty:
        plt.figure(figsize=(9, 5))
        plt.hist(values, bins=40)
        plt.title(f"Mean Trip Duration - {dataset_name}")
        plt.xlabel("Scheduled duration (minutes)")
        plt.ylabel("Number of routes")

        save_chart(
            output_folder / "duration_distribution.png"
        )

    # Chart 4: Scheduled trips vs estimated distance
    plot_data = df.dropna(
        subset=[
            "total_trips",
            "mean_trip_straight_line_distance_km"
        ]
    )

    if not plot_data.empty:
        plt.figure(figsize=(9, 5))
        plt.scatter(
            plot_data["mean_trip_straight_line_distance_km"],
            plot_data["total_trips"],
            alpha=0.6
        )
        plt.title(f"Trips vs Distance - {dataset_name}")
        plt.xlabel("Mean straight-line distance (km)")
        plt.ylabel("Scheduled trips")

        save_chart(
            output_folder / "trips_vs_distance.png"
        )

    # Chart 5: Top 15 routes
    top_15 = df.nlargest(15, "total_trips").copy()
    top_15 = top_15.sort_values("total_trips")

    if not top_15.empty:
        plt.figure(figsize=(10, 7))
        plt.barh(
            top_15["route_id"].astype(str),
            top_15["total_trips"]
        )
        plt.title(f"Top 15 Scheduled Routes - {dataset_name}")
        plt.xlabel("Scheduled trips")
        plt.ylabel("Route ID")

        save_chart(
            output_folder / "top_15_routes.png"
        )

    # Potential anomaly flags
    flags = df[
        (df["mean_trip_straight_line_distance_km"] > 100)
        | (df["mean_trip_duration_minutes"] > 600)
        | (df["mean_trip_duration_minutes"] <= 0)
        | (df["mean_trip_duration_minutes"].isna())
        | (df["mean_trip_straight_line_distance_km"].isna())
    ].copy()

    flags.to_csv(
        output_folder / "routes_to_review.csv",
        index=False
    )

    print(f"\nPotential routes to review: {len(flags)}")

    return {
        "dataset": dataset_name,
        "feature_file": feature_file.name,
        "routes": int(df["route_id"].nunique()),
        "rows": int(len(df)),
        "missing_cells": int(df.isna().sum().sum()),
        "routes_flagged": int(len(flags))
    }


# ============================================================
# 4. GTFS DATASET ANALYSIS
# ============================================================

def analyze_gtfs_dataset(folder):
    dataset_name = folder.name

    output_folder = OUTPUT_DIR / dataset_name
    output_folder.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 70)
    print(f"GTFS ANALYSIS: {dataset_name}")
    print("=" * 70)

    stops = read_csv_required(
        folder / "stops.txt",
        ["stop_id", "stop_lat", "stop_lon"]
    )

    routes = read_csv_required(
        folder / "routes.txt",
        ["route_id"]
    )

    trips = read_csv_required(
        folder / "trips.txt",
        ["route_id", "trip_id"]
    )

    stop_times = read_csv_required(
        folder / "stop_times.txt",
        [
            "trip_id",
            "stop_id",
            "stop_sequence",
            "departure_time"
        ]
    )

    # Normalize identifiers
    stops["stop_id"] = stops["stop_id"].astype(str)
    trips["trip_id"] = trips["trip_id"].astype(str)
    trips["route_id"] = trips["route_id"].astype(str)
    stop_times["trip_id"] = stop_times["trip_id"].astype(str)
    stop_times["stop_id"] = stop_times["stop_id"].astype(str)

    trips["route_id"] = trips["route_id"].astype(str)

    stop_times["stop_sequence"] = safe_number(
        stop_times["stop_sequence"]
    )

    # Dataset summary
    summary = {
        "dataset": dataset_name,
        "routes_in_routes_txt": int(routes["route_id"].nunique()),
        "routes_with_trips": int(trips["route_id"].nunique()),
        "trips": int(trips["trip_id"].nunique()),
        "stops": int(stops["stop_id"].nunique()),
        "stop_time_rows": int(len(stop_times))
    }

    # --------------------------------------------------------
    # 4A. HOURLY SCHEDULED DEPARTURES
    # --------------------------------------------------------

    first_stops = (
        stop_times
        .sort_values(["trip_id", "stop_sequence"])
        .drop_duplicates("trip_id", keep="first")
        .copy()
    )

    first_stops["departure_seconds"] = (
        first_stops["departure_time"].map(parse_gtfs_time)
    )

    first_stops = first_stops.dropna(
        subset=["departure_seconds"]
    )

      # Convert GTFS time into clock hour (0–23).
    # Example: 24:30 -> 00:30, 25:30 -> 01:30.
    first_stops["gtfs_hour"] = (
        first_stops["departure_seconds"] // 3600
    ).astype(int)

    first_stops["hour"] = (
        first_stops["gtfs_hour"] % 24
    )

    hourly = (
        first_stops.groupby("hour")
        .size()
        .reindex(range(24), fill_value=0)
    )

    # Retain a diagnostic count of departures beyond hour 23.
    after_23 = int(
        (first_stops["gtfs_hour"] >= 24).sum()
    )

    hourly_report = pd.DataFrame({
    "dataset": dataset_name,
    "hour": range(24),
    "scheduled_departures": hourly.values
})

    hourly_report.to_csv(
        output_folder / "hourly_scheduled_departures.csv",
        index=False
    )

    plt.figure(figsize=(11, 5))
    plt.plot(
        hourly_report["hour"],
        hourly_report["scheduled_departures"],
        marker="o"
    )
    plt.title(f"Hourly Scheduled Departures - {dataset_name}")
    plt.xlabel("Hour of day")
    plt.ylabel("Scheduled departures")
    plt.xticks(range(24))
    save_chart(
        output_folder / "hourly_scheduled_departures.png"
    )

    summary["departures_after_hour_23"] = after_23

    # --------------------------------------------------------
    # 4B. STOP DENSITY HEATMAP
    # --------------------------------------------------------

    stops["stop_lat"] = safe_number(stops["stop_lat"])
    stops["stop_lon"] = safe_number(stops["stop_lon"])

    valid_stops = stops.dropna(
        subset=["stop_lat", "stop_lon"]
    )

    if not valid_stops.empty:
        plt.figure(figsize=(9, 7))

        plt.hist2d(
            valid_stops["stop_lon"],
            valid_stops["stop_lat"],
            bins=40
        )

        plt.colorbar(label="Number of stops")
        plt.title(f"Stop Density Heatmap - {dataset_name}")
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")

        save_chart(
            output_folder / "stop_density_heatmap.png"
        )

    summary["valid_stop_coordinates"] = int(len(valid_stops))
        # --------------------------------------------------------
    # 4B. ROUTE DENSITY HEATMAP
    # --------------------------------------------------------

    route_points = (
        stop_times[["trip_id", "stop_id"]]
        .merge(
            trips[["trip_id", "route_id"]],
            on="trip_id",
            how="inner"
        )
        .merge(
            stops[["stop_id", "stop_lat", "stop_lon"]],
            on="stop_id",
            how="inner"
        )
    )

    route_points["stop_lat"] = safe_number(
        route_points["stop_lat"]
    )
    route_points["stop_lon"] = safe_number(
        route_points["stop_lon"]
    )

    route_points = route_points.dropna(
        subset=["stop_lat", "stop_lon"]
    )

    if not route_points.empty:
        plt.figure(figsize=(9, 7))

        plt.hist2d(
            route_points["stop_lon"],
            route_points["stop_lat"],
            bins=40
        )

        plt.colorbar(label="Scheduled trip stop visits")
        plt.title(f"Route Activity Density Heatmap - {dataset_name}")
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")

        save_chart(
            output_folder / "route_density_heatmap.png"
        )

    summary["valid_route_stop_visits"] = int(len(route_points))

    # --------------------------------------------------------
    # 4C. ROUTE SERVICE SUMMARY
    # --------------------------------------------------------

    route_trip_counts = (
        trips.groupby("route_id")["trip_id"]
        .nunique()
        .rename("scheduled_trip_count")
        .reset_index()
    )

    route_stop_counts = (
        trips[["route_id", "trip_id"]]
        .drop_duplicates()
        .merge(
            stop_times[["trip_id", "stop_id"]].drop_duplicates(),
            on="trip_id",
            how="left"
        )
        .groupby("route_id")["stop_id"]
        .nunique()
        .rename("distinct_stops_served")
        .reset_index()
    )

    route_summary = route_trip_counts.merge(
        route_stop_counts,
        on="route_id",
        how="left"
    )

    route_summary.insert(0, "dataset", dataset_name)

    route_summary.to_csv(
        output_folder / "route_service_summary.csv",
        index=False
    )

    # Low-service candidates: bottom quartile of scheduled trips.
    cutoff = route_summary[
        "scheduled_trip_count"
    ].quantile(LOW_SERVICE_QUANTILE)

    low_service = route_summary[
        route_summary["scheduled_trip_count"] <= cutoff
    ].copy()

    low_service["review_reason"] = (
        "Bottom quartile of scheduled trip counts"
    )

    low_service.to_csv(
        output_folder / "low_service_route_candidates.csv",
        index=False
    )

    # --------------------------------------------------------
    # 4D. SHARED-STOP OVERLAP CANDIDATES
    # --------------------------------------------------------

    trip_route = trips[
        ["trip_id", "route_id"]
    ].drop_duplicates("trip_id")

    stop_route = (
        stop_times[["trip_id", "stop_id"]]
        .drop_duplicates()
        .merge(trip_route, on="trip_id", how="inner")
    )

    route_stops = (
        stop_route.groupby("route_id")["stop_id"]
        .apply(set)
        .to_dict()
    )

    # Inverted index avoids comparing every route with every
    # other route when they share no stops.
    stop_to_routes = {}

    for route_id, stop_set in route_stops.items():
        for stop_id in stop_set:
            stop_to_routes.setdefault(stop_id, set()).add(route_id)

    candidate_pairs = set()

    for route_ids in stop_to_routes.values():
        if len(route_ids) > 1:
            candidate_pairs.update(combinations(sorted(route_ids), 2))

    overlap_rows = []

    for route_a, route_b in candidate_pairs:
        stops_a = route_stops[route_a]
        stops_b = route_stops[route_b]

        shared = stops_a & stops_b

        if len(shared) < MIN_SHARED_STOPS:
            continue

        union = stops_a | stops_b

        jaccard = len(shared) / len(union) if union else 0

        if jaccard >= OVERLAP_THRESHOLD:
            overlap_rows.append({
                "dataset": dataset_name,
                "route_a": route_a,
                "route_b": route_b,
                "shared_stop_count": len(shared),
                "route_a_stop_count": len(stops_a),
                "route_b_stop_count": len(stops_b),
                "jaccard_similarity": round(jaccard, 4),
                "review_reason": "Shared-stop overlap candidate"
            })

    overlap_df = pd.DataFrame(overlap_rows)

    overlap_df.to_csv(
        output_folder / "shared_stop_overlap_candidates.csv",
        index=False
    )

    # --------------------------------------------------------
    # 4E. EXACT ORDERED STOP-SEQUENCE MATCHES
    # --------------------------------------------------------

    # Sort by trip and stop sequence, then build one ordered
    # stop pattern per trip.
    ordered = stop_times.dropna(
        subset=["stop_sequence"]
    ).sort_values(
        ["trip_id", "stop_sequence"]
    )

    trip_patterns = (
        ordered.groupby("trip_id")["stop_id"]
        .agg(tuple)
        .reset_index(name="stop_pattern")
    )

    trip_patterns = trip_patterns.merge(
        trip_route,
        on="trip_id",
        how="inner"
    )

    # Remove duplicate patterns for the same route.
    route_patterns = (
        trip_patterns[["route_id", "stop_pattern"]]
        .drop_duplicates()
    )

    pattern_to_routes = (
        route_patterns.groupby("stop_pattern")["route_id"]
        .apply(lambda values: sorted(set(values)))
    )

    sequence_rows = []

    for pattern, route_ids in pattern_to_routes.items():
        if len(route_ids) < 2:
            continue

        for route_a, route_b in combinations(route_ids, 2):
            sequence_rows.append({
                "dataset": dataset_name,
                "route_a": route_a,
                "route_b": route_b,
                "number_of_stops": len(pattern),
                "ordered_stop_sequence": " -> ".join(pattern),
                "review_reason": "Exact ordered sequence match"
            })

    sequence_df = pd.DataFrame(sequence_rows)

    sequence_df.to_csv(
        output_folder / "ordered_route_sequence_matches.csv",
        index=False
    )

    summary["low_service_candidates"] = int(len(low_service))
    summary["shared_stop_overlap_candidates"] = int(len(overlap_df))
    summary["ordered_sequence_matches"] = int(len(sequence_df))

    print(f"Routes: {summary['routes_with_trips']}")
    print(f"Trips: {summary['trips']}")
    print(f"Stops: {summary['stops']}")
    print(f"Stop-time rows: {summary['stop_time_rows']}")
    print(f"Low-service candidates: {len(low_service)}")
    print(f"Shared-stop candidates: {len(overlap_df)}")
    print(f"Ordered sequence matches: {len(sequence_df)}")

    return summary, route_summary, hourly_report, low_service, overlap_df, sequence_df


# ============================================================
# 5. COMBINED CROSS-DATASET REPORTS
# ============================================================

def save_combined_reports(
    feature_summaries,
    gtfs_summaries,
    route_reports,
    hourly_reports,
    low_service_reports,
    overlap_reports,
    sequence_reports
):
    pd.DataFrame(feature_summaries).to_csv(
        OUTPUT_DIR / "feature_dataset_summary.csv",
        index=False
    )

    pd.DataFrame(gtfs_summaries).to_csv(
        OUTPUT_DIR / "gtfs_dataset_summary.csv",
        index=False
    )

    if route_reports:
        pd.concat(
            route_reports,
            ignore_index=True
        ).to_csv(
            OUTPUT_DIR / "route_service_summary_all_datasets.csv",
            index=False
        )

    if hourly_reports:
        hourly_all = pd.concat(
            hourly_reports,
            ignore_index=True
        )

        hourly_all.to_csv(
            OUTPUT_DIR / "hourly_departures_all_datasets.csv",
            index=False
        )

        # Compare each dataset as a percentage of its own
        # daily scheduled departures.
        pivot = hourly_all.pivot_table(
            index="hour",
            columns="dataset",
            values="scheduled_departures",
            aggfunc="sum",
            fill_value=0
        )

        totals = pivot.sum(axis=0).replace(0, np.nan)
        percentage = pivot.divide(totals, axis=1) * 100

        percentage.to_csv(
            OUTPUT_DIR / "hourly_departures_percentage.csv"
        )

        plt.figure(figsize=(12, 6))

        for column in percentage.columns:
            plt.plot(
                percentage.index,
                percentage[column],
                marker="o",
                label=column
            )

        plt.title("Hourly Scheduled Departure Profile")
        plt.xlabel("Hour of day")
        plt.ylabel("Share of daily scheduled departures (%)")
        plt.xticks(range(24))
        plt.legend(fontsize=7, ncol=2)

        save_chart(
            OUTPUT_DIR / "hourly_departures_comparison.png"
        )

    combined_reports = [
        (
            low_service_reports,
            "low_service_route_candidates_all_datasets.csv"
        ),
        (
            overlap_reports,
            "shared_stop_overlap_candidates_all_datasets.csv"
        ),
        (
            sequence_reports,
            "ordered_route_sequence_matches_all_datasets.csv"
        )
    ]

    for report_list, filename in combined_reports:
        if report_list:
            pd.concat(
                report_list,
                ignore_index=True
            ).to_csv(
                OUTPUT_DIR / filename,
                index=False
            )



# ============================================================
# 5A. DELHI OBSERVED PASSENGER-DEMAND EDA
# ============================================================

def analyze_delhi_observed_passenger_demand():
    """
    Analyze observed Delhi ticketing passenger counts.

    This is external ticketing evidence for uniquely mapped
    Delhi DTC/DIMTS routes. It is not GTFS scheduled demand
    and does not represent all passengers or occupancy.
    """

    source_file = (
        BASE_DIR
        / "external_data"
        / "delhi_ticketing_oct2026"
        / "delhi_observed_hourly_passenger_summary.csv"
    )

    output_folder = OUTPUT_DIR / "delhi_observed_passenger_demand"
    output_folder.mkdir(parents=True, exist_ok=True)

    required = [
        "hour",
        "route_hours",
        "ticket_records",
        "recorded_passengers"
    ]

    df = read_csv_required(source_file, required)

    if len(df) != 24:
        raise ValueError(
            f"Expected 24 hourly rows, found {len(df)}."
        )

    for column in required:
        df[column] = pd.to_numeric(df[column], errors="coerce")

        if df[column].isna().any():
            raise ValueError(
                f"Invalid or missing numeric values in {column}."
            )

        if (df[column] < 0).any():
            raise ValueError(
                f"Negative values found in {column}."
            )

    if not (df["hour"] % 1 == 0).all():
        raise ValueError("Hour values must be whole numbers.")

    df["hour"] = df["hour"].astype(int)

    if sorted(df["hour"].tolist()) != list(range(24)):
        raise ValueError(
            "Hourly summary must contain each hour from 0 to 23 exactly once."
        )

    df = df.sort_values("hour").reset_index(drop=True)

    passenger_total = int(df["recorded_passengers"].sum())
    ticket_total = int(df["ticket_records"].sum())
    route_hour_total = int(df["route_hours"].sum())

    peak_row = df.loc[df["recorded_passengers"].idxmax()]

    summary = pd.DataFrame([{
        "source_file": source_file.name,
        "hours_covered": int(df["hour"].nunique()),
        "total_route_hours": route_hour_total,
        "total_ticket_records": ticket_total,
        "total_recorded_passengers": passenger_total,
        "peak_hour": int(peak_row["hour"]),
        "peak_hour_recorded_passengers": int(
            peak_row["recorded_passengers"]
        ),
        "mean_recorded_passengers_per_hour": round(
            float(df["recorded_passengers"].mean()), 2
        ),
        "interpretation": (
            "Observed recorded ticketing passengers for uniquely "
            "mapped Delhi DTC/DIMTS routes; not total network ridership "
            "or vehicle occupancy."
        )
    }])

    df.to_csv(
        output_folder / "delhi_observed_hourly_passenger_profile.csv",
        index=False
    )

    summary.to_csv(
        output_folder / "delhi_observed_passenger_eda_summary.csv",
        index=False
    )

    plt.figure(figsize=(11, 5))
    plt.plot(
        df["hour"],
        df["recorded_passengers"],
        marker="o"
    )
    plt.title(
        "Delhi: Hourly Observed Recorded Passengers "
        "(October 2026, Mapped Routes)"
    )
    plt.xlabel("Hour of day")
    plt.ylabel("Recorded passengers")
    plt.xticks(range(24))
    plt.grid(True, alpha=0.3)

    save_chart(
        output_folder / "delhi_observed_hourly_passengers.png"
    )

    print("\n" + "=" * 70)
    print("DELHI OBSERVED PASSENGER-DEMAND EDA")
    print("=" * 70)
    print(f"Hours validated: {df['hour'].nunique()} / 24")
    print(f"Ticket records: {ticket_total:,}")
    print(f"Recorded passengers: {passenger_total:,}")
    print(f"Peak hour: {int(peak_row['hour']):02d}:00")
    print(
        "Peak-hour recorded passengers: "
        f"{int(peak_row['recorded_passengers']):,}"
    )
    print(f"Outputs: {output_folder.resolve()}")

    return summary.iloc[0].to_dict()


# ============================================================
# 6. MAIN EXECUTION
# ============================================================

def main():
    print("\n" + "=" * 70)
    print("ROUTERANKER - MULTI-DATASET EXPLORATORY DATA ANALYSIS")
    print("=" * 70)

    if not FEATURE_DIR.exists():
        raise FileNotFoundError(
            f"Feature directory not found: {FEATURE_DIR}"
        )

    if not DATASET_DIR.exists():
        raise FileNotFoundError(
            f"Dataset directory not found: {DATASET_DIR}"
        )

    feature_files = get_feature_files()
    gtfs_folders = get_gtfs_folders()

    print(f"\nFeature datasets found: {len(feature_files)}")
    print(f"GTFS folders found: {len(gtfs_folders)}")

    if len(gtfs_folders) != EXPECTED_DATASETS:
        raise ValueError(
            f"Expected {EXPECTED_DATASETS} complete GTFS folders, "
            f"but found {len(gtfs_folders)}."
        )

    feature_summaries = []
    gtfs_summaries = []

    route_reports = []
    hourly_reports = []
    low_service_reports = []
    overlap_reports = []
    sequence_reports = []

    errors = []

    # Feature-level statistical EDA
    for feature_file in feature_files:
        try:
            result = analyze_feature_dataset(feature_file)
            feature_summaries.append(result)

        except Exception as error:
            errors.append({
                "stage": "feature_eda",
                "dataset": feature_file.name,
                "error": str(error)
            })

            print(
                f"\nFAILED feature EDA: {feature_file.name}"
                f"\nReason: {error}"
            )

    # GTFS-level analysis
    for folder in gtfs_folders:
        try:
            (
                summary,
                route_summary,
                hourly,
                low_service,
                overlap,
                sequences
            ) = analyze_gtfs_dataset(folder)

            gtfs_summaries.append(summary)
            route_reports.append(route_summary)
            hourly_reports.append(hourly)
            low_service_reports.append(low_service)
            overlap_reports.append(overlap)
            sequence_reports.append(sequences)

        except Exception as error:
            errors.append({
                "stage": "gtfs_eda",
                "dataset": folder.name,
                "error": str(error)
            })

            print(
                f"\nFAILED GTFS analysis: {folder.name}"
                f"\nReason: {error}"
            )

    # Delhi observed passenger-demand EDA
    try:
        delhi_passenger_summary = analyze_delhi_observed_passenger_demand()
        pd.DataFrame([delhi_passenger_summary]).to_csv(
            OUTPUT_DIR / "delhi_observed_passenger_eda_summary.csv",
            index=False
        )
    except Exception as error:
        errors.append({
            "stage": "delhi_observed_passenger_eda",
            "dataset": "Delhi DTC/DIMTS observed ticketing",
            "error": str(error)
        })
        print(
            f"FAILED Delhi passenger EDA: {error}"
        )

    # Save reports even if one dataset fails, so failures
    # and partial results remain available for inspection.
    save_combined_reports(
        feature_summaries,
        gtfs_summaries,
        route_reports,
        hourly_reports,
        low_service_reports,
        overlap_reports,
        sequence_reports
    )

    error_df = pd.DataFrame(errors)

    error_df.to_csv(
        OUTPUT_DIR / "errors_and_skips.csv",
        index=False
    )

    # Final summary
    print("\n" + "=" * 70)
    print("FINAL EDA SUMMARY")
    print("=" * 70)

    print(
        f"Feature datasets successful: "
        f"{len(feature_summaries)} / {EXPECTED_DATASETS}"
    )

    print(
        f"GTFS datasets successful: "
        f"{len(gtfs_summaries)} / {EXPECTED_DATASETS}"
    )

    print(f"Errors: {len(errors)}")
    print(f"Output directory: {OUTPUT_DIR.resolve()}")

    if (
        len(feature_summaries) != EXPECTED_DATASETS
        or len(gtfs_summaries) != EXPECTED_DATASETS
        or errors
    ):
        raise SystemExit(
            "\nEDA did not complete successfully for all datasets. "
            "Check errors_and_skips.csv before submission."
        )

    print("\nSUCCESS: EDA completed for all 10 datasets.")
    print("Review the generated CSV reports and charts.")


if __name__ == "__main__":
    main()
