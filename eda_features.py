from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

DATA_FILE = Path(
    "processed_data/"
    "telangana_opendata_gtfs_tgsrtc_08_february_2026_route_features.csv"
)

OUTPUT_DIR = Path("processed_data/eda_charts")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. LOAD DATASET
# --------------------------------------------------

def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Feature dataset not found: {DATA_FILE}\n"
            "Check the filename and processed_data folder."
        )

    df = pd.read_csv(DATA_FILE)

    print("=" * 60)
    print("ROUTE RANKER - EXPLORATORY DATA ANALYSIS")
    print("=" * 60)

    print(f"\nDataset shape: {df.shape}")
    print(f"Number of routes: {df['route_id'].nunique()}")

    # Check the columns needed by this script.
    required_columns = [
        "route_id",
        "total_trips",
        "distinct_stops_served",
        "mean_trip_duration_minutes",
        "mean_trip_straight_line_distance_km",
    ]

    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Required columns missing from CSV: {missing_columns}"
        )

    # --------------------------------------------------
    # 3. NUMERICAL SUMMARY
    # --------------------------------------------------

    print("\n1. NUMERICAL SUMMARY")

    numeric = df.select_dtypes(include="number")
    print(numeric.describe().round(2).to_string())

    # --------------------------------------------------
    # 4. MISSING VALUES
    # --------------------------------------------------

    print("\n2. MISSING VALUES")

    missing = df.isnull().sum()
    missing = missing[missing > 0]

    if missing.empty:
        print("No missing values.")
    else:
        print(missing.to_string())

    # --------------------------------------------------
    # 5. ROUTES WITH MOST SCHEDULED TRIPS
    # --------------------------------------------------

    route_columns = [
        "route_id",
        "total_trips",
        "distinct_stops_served",
        "mean_trip_duration_minutes",
        "mean_trip_straight_line_distance_km",
    ]

    print("\n3. ROUTES WITH MOST SCHEDULED TRIPS")

    print(
        df.nlargest(10, "total_trips")[route_columns]
        .to_string(index=False)
    )

    # --------------------------------------------------
    # 6. ROUTES WITH FEWEST SCHEDULED TRIPS
    # --------------------------------------------------

    print("\n4. ROUTES WITH FEWEST SCHEDULED TRIPS")

    print(
        df.nsmallest(10, "total_trips")[route_columns]
        .to_string(index=False)
    )

    # --------------------------------------------------
    # 7. CHART 1 - TRIP COUNT DISTRIBUTION
    # --------------------------------------------------

    plt.figure(figsize=(9, 5))

    plt.hist(
        df["total_trips"].dropna(),
        bins=40
    )

    plt.title("Distribution of Scheduled Trips per Route")
    plt.xlabel("Scheduled trips per route")
    plt.ylabel("Number of routes")
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "trip_distribution.png",
        dpi=150
    )
    plt.close()

    # --------------------------------------------------
    # 8. CHART 2 - DISTANCE DISTRIBUTION
    # --------------------------------------------------

    distance = df[
        "mean_trip_straight_line_distance_km"
    ].dropna()

    plt.figure(figsize=(9, 5))

    plt.hist(distance, bins=40)

    plt.title("Distribution of Mean Estimated Trip Distance")
    plt.xlabel("Straight-line distance (km)")
    plt.ylabel("Number of routes")
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "distance_distribution.png",
        dpi=150
    )
    plt.close()

    # --------------------------------------------------
    # 9. CHART 3 - TRIP DURATION DISTRIBUTION
    # --------------------------------------------------

    duration = df[
        "mean_trip_duration_minutes"
    ].dropna()

    plt.figure(figsize=(9, 5))

    plt.hist(duration, bins=40)

    plt.title("Distribution of Mean Scheduled Trip Duration")
    plt.xlabel("Duration (minutes)")
    plt.ylabel("Number of routes")
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "duration_distribution.png",
        dpi=150
    )
    plt.close()

    # --------------------------------------------------
    # 10. CHART 4 - TRIPS VS DISTANCE
    # --------------------------------------------------

    plot_data = df.dropna(
        subset=[
            "total_trips",
            "mean_trip_straight_line_distance_km",
        ]
    )

    plt.figure(figsize=(9, 5))

    plt.scatter(
        plot_data["mean_trip_straight_line_distance_km"],
        plot_data["total_trips"],
        alpha=0.6,
    )

    plt.title("Scheduled Trips vs Estimated Distance")
    plt.xlabel("Mean straight-line distance (km)")
    plt.ylabel("Scheduled trips per route")
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "trips_vs_distance.png",
        dpi=150
    )
    plt.close()

    # --------------------------------------------------
    # 11. CHART 5 - TOP 15 ROUTES
    # --------------------------------------------------

    top_routes = (
        df.nlargest(15, "total_trips")
        .sort_values("total_trips")
    )

    plt.figure(figsize=(10, 7))

    plt.barh(
        top_routes["route_id"].astype(str),
        top_routes["total_trips"],
    )

    plt.title("15 Routes with the Most Scheduled Trips")
    plt.xlabel("Scheduled trips")
    plt.ylabel("Route ID")
    plt.tight_layout()

    plt.savefig(
        OUTPUT_DIR / "top_routes.png",
        dpi=150
    )
    plt.close()

    # --------------------------------------------------
    # 12. POTENTIAL ANOMALIES FOR REVIEW
    # --------------------------------------------------

    flags = df[
        (
            df["mean_trip_straight_line_distance_km"] > 100
        )
        | (
            df["mean_trip_duration_minutes"] > 600
        )
        | (
            df["mean_trip_duration_minutes"] <= 0
        )
        | (
            df["mean_trip_duration_minutes"].isna()
        )
    ].copy()

    flags.to_csv(
        OUTPUT_DIR / "routes_to_review.csv",
        index=False
    )

    print("\n5. POTENTIAL ANOMALIES")
    print(f"Routes flagged for review: {len(flags)}")
    print(
        "Saved details to: "
        f"{OUTPUT_DIR / 'routes_to_review.csv'}"
    )

    # --------------------------------------------------
    # 13. HOURLY SCHEDULED DEPARTURES
    # --------------------------------------------------

    hourly_columns = [
        f"departures_hour_{hour:02d}"
        for hour in range(24)
    ]

    available_hourly_columns = [
        column for column in hourly_columns
        if column in df.columns
    ]

    if available_hourly_columns:
        hourly_totals = (
            df[available_hourly_columns]
            .sum()
        )

        plt.figure(figsize=(10, 5))

        plt.bar(
            range(len(hourly_totals)),
            hourly_totals.values,
        )

        plt.title("Telangana â€” Scheduled Departures by Hour")
        plt.xlabel("Hour of day")
        plt.ylabel("Scheduled departures")
        plt.xticks(range(24))
        plt.tight_layout()

        plt.savefig(
            OUTPUT_DIR / "hourly_scheduled_departures.png",
            dpi=150
        )
        plt.close()

        print(
            "\nHourly scheduled departures chart created."
        )
    else:
        print(
            "\nHourly chart skipped: hourly columns not found."
        )

    # --------------------------------------------------
    # 14. CROSS-DATASET HOURLY DEPARTURE COMPARISON
    # --------------------------------------------------

    feature_files = [
        path for path in sorted(
            Path("processed_data").glob("*_route_features.csv")
        )
        if path.name != "telangana_route_features.csv"
    ]

    plt.figure(figsize=(14, 7))
    datasets_plotted = 0

    for file_path in feature_files:
        dataset_df = pd.read_csv(file_path)

        hour_cols = [
            f"departures_hour_{hour:02d}"
            for hour in range(24)
        ]

        if not all(col in dataset_df.columns for col in hour_cols):
            continue

        hourly_counts = dataset_df[hour_cols].sum()
        total_departures = hourly_counts.sum()

        if total_departures <= 0:
            continue

        hourly_percentages = (
            hourly_counts / total_departures * 100
        )

        dataset_name = file_path.stem.replace(
            "_route_features", ""
        )

        plt.plot(
            range(24),
            hourly_percentages.values,
            marker="o",
            markersize=3,
            linewidth=1.5,
            label=dataset_name,
        )

        datasets_plotted += 1

    if datasets_plotted > 0:
        plt.title("Hourly Scheduled Departure Profile Across Datasets")
        plt.xlabel("Hour of day")
        plt.ylabel("Share of scheduled departures (%)")
        plt.xticks(range(24))
        plt.grid(axis="y", alpha=0.3)
        plt.legend(
            loc="upper left",
            bbox_to_anchor=(1.02, 1),
            fontsize=8,
        )
        plt.tight_layout()

        plt.savefig(
            OUTPUT_DIR / "hourly_departure_profile_by_dataset.png",
            dpi=150,
            bbox_inches="tight",
        )
        plt.close()

        print(
            f"\nCross-dataset chart created for "
            f"{datasets_plotted} datasets."
        )
    else:
        plt.close()
        print("\nCross-dataset chart skipped: no valid datasets found.")


    # --------------------------------------------------
    # 15. WEEK 3 - STOP DENSITY AND ROUTE OVERLAP
    # --------------------------------------------------

    dataset_root = Path("dataset")
    heatmap_dir = OUTPUT_DIR / "stop_density"
    heatmap_dir.mkdir(parents=True, exist_ok=True)

    overlap_results = []
    low_service_results = []

    for dataset_dir in sorted(dataset_root.iterdir()):
        if not dataset_dir.is_dir():
            continue

        stops_file = dataset_dir / "stops.txt"
        routes_file = dataset_dir / "routes.txt"
        trips_file = dataset_dir / "trips.txt"
        stop_times_file = dataset_dir / "stop_times.txt"

        if not all(p.exists() for p in [
            stops_file, routes_file, trips_file, stop_times_file
        ]):
            print(f"Skipping incomplete GTFS folder: {dataset_dir.name}")
            continue

        print(f"\nWeek 3 analysis: {dataset_dir.name}")

        # A. Geographic stop-density heatmap
        stops = pd.read_csv(stops_file)
        required_stop_cols = {"stop_lat", "stop_lon"}

        if required_stop_cols.issubset(stops.columns):
            coords = stops[["stop_lat", "stop_lon"]].dropna()

            if not coords.empty:
                plt.figure(figsize=(9, 6))
                plt.hist2d(
                    coords["stop_lon"],
                    coords["stop_lat"],
                    bins=40,
                    cmap="hot"
                )
                plt.colorbar(label="Stops per geographic grid cell")
                plt.title(f"Stop Density - {dataset_dir.name}")
                plt.xlabel("Longitude")
                plt.ylabel("Latitude")
                plt.tight_layout()

                safe_name = "".join(
                    c if c.isalnum() or c in "-_" else "_"
                    for c in dataset_dir.name
                )
                plt.savefig(
                    heatmap_dir / f"stop_density_{safe_name}.png",
                    dpi=150
                )
                plt.close()

        # B. Routes with relatively few scheduled trips
        routes = pd.read_csv(routes_file)
        trips = pd.read_csv(trips_file)

        trip_counts = trips.groupby("route_id").size()
        low_threshold = trip_counts.quantile(0.25)

        for route_id, count in trip_counts.items():
            if count <= low_threshold:
                low_service_results.append({
                    "dataset": dataset_dir.name,
                    "route_id": route_id,
                    "scheduled_trips": int(count),
                    "review_reason": "In lowest quartile of scheduled trip counts"
                })

        # C. Candidate route overlaps based on shared stops
        stop_times = pd.read_csv(
            stop_times_file,
            usecols=["trip_id", "stop_id"]
        )

        trip_routes = trips[["trip_id", "route_id"]].drop_duplicates()
        trip_stops = stop_times.merge(
            trip_routes, on="trip_id", how="inner"
        )

        # Build the set of stops served by each route.
        route_stops = (
            trip_stops.groupby("route_id")["stop_id"]
            .agg(lambda values: set(values.dropna()))
            .to_dict()
        )

        route_ids = list(route_stops.keys())

        for i in range(len(route_ids)):
            for j in range(i + 1, len(route_ids)):
                route_a = route_ids[i]
                route_b = route_ids[j]

                stops_a = route_stops[route_a]
                stops_b = route_stops[route_b]

                shared = stops_a & stops_b
                if len(shared) < 3:
                    continue

                union = stops_a | stops_b
                jaccard = len(shared) / len(union) if union else 0

                if jaccard >= 0.30:
                    overlap_results.append({
                        "dataset": dataset_dir.name,
                        "route_id_a": route_a,
                        "route_id_b": route_b,
                        "shared_stop_count": len(shared),
                        "route_a_stop_count": len(stops_a),
                        "route_b_stop_count": len(stops_b),
                        "shared_stop_ratio": round(jaccard, 3)
                    })

    pd.DataFrame(overlap_results).to_csv(
        OUTPUT_DIR / "route_overlap_candidates.csv", index=False
    )

    pd.DataFrame(low_service_results).to_csv(
        OUTPUT_DIR / "low_service_route_candidates.csv", index=False
    )

    print(f"\nStop-density heatmaps saved in: {heatmap_dir}")
    print(f"Overlap candidates found: {len(overlap_results)}")
    print(f"Low-service candidates flagged: {len(low_service_results)}")


    # Refined overlap analysis: compare ordered stop sequences

    from itertools import combinations

    dataset_root = Path("dataset")
    refined_output = Path("processed_data/eda_charts")
    refined_output.mkdir(parents=True, exist_ok=True)

    ordered_matches = []

    for folder in sorted(dataset_root.iterdir()):
        if not folder.is_dir():
            continue

        required = ["routes.txt", "trips.txt", "stop_times.txt"]
        if not all((folder / name).exists() for name in required):
            continue

        try:
            routes = pd.read_csv(folder / "routes.txt", low_memory=False)
            trips = pd.read_csv(folder / "trips.txt", low_memory=False)
            stop_times = pd.read_csv(folder / "stop_times.txt", low_memory=False)

            needed_routes = {"route_id"}
            needed_trips = {"route_id", "trip_id"}
            needed_times = {"trip_id", "stop_id", "stop_sequence"}

            if not needed_routes.issubset(routes.columns):
                continue
            if not needed_trips.issubset(trips.columns):
                continue
            if not needed_times.issubset(stop_times.columns):
                continue

            # Build each trip's ordered sequence of stops.
            stop_times["stop_sequence"] = pd.to_numeric(
                stop_times["stop_sequence"], errors="coerce"
            )
            stop_times = stop_times.dropna(
                subset=["trip_id", "stop_id", "stop_sequence"]
            ).sort_values(["trip_id", "stop_sequence"])

            trip_sequences = (
                stop_times.groupby("trip_id")["stop_id"]
                .agg(tuple)
                .reset_index(name="stop_sequence_pattern")
            )

            trip_patterns = trips[["route_id", "trip_id"]].merge(
                trip_sequences, on="trip_id", how="inner"
            )

            # Ignore very short patterns to reduce trivial matches.
            trip_patterns = trip_patterns[
                trip_patterns["stop_sequence_pattern"].map(len) >= 3
            ]

            # One route may have many trips with the same pattern.
            route_patterns = trip_patterns.drop_duplicates(
                ["route_id", "stop_sequence_pattern"]
            )

            route_info_columns = [
                c for c in
                ["route_id", "route_short_name", "route_long_name", "route_type"]
                if c in routes.columns
            ]
            route_info = routes[route_info_columns].drop_duplicates("route_id")

            # Find identical ordered patterns assigned to different route IDs.
            for pattern, group in route_patterns.groupby(
                "stop_sequence_pattern", sort=False
            ):
                route_ids = sorted(group["route_id"].dropna().unique(), key=str)

                if len(route_ids) < 2:
                    continue

                for route_a, route_b in combinations(route_ids, 2):
                    ordered_matches.append({
                        "dataset": folder.name,
                        "route_id_a": route_a,
                        "route_id_b": route_b,
                        "ordered_stop_count": len(pattern),
                        "ordered_stop_sequence": " -> ".join(map(str, pattern)),
                    })

            print(f"Ordered sequence analysis completed: {folder.name}")

        except Exception as exc:
            print(f"Skipped {folder.name}: {exc}")

    ordered_path = refined_output / "ordered_route_sequence_matches.csv"
    pd.DataFrame(ordered_matches).to_csv(ordered_path, index=False)

    print(f"Exact ordered-sequence matches: {len(ordered_matches)}")
    print(f"Refined overlap report saved to: {ordered_path}")


    # --------------------------------------------------
    # 16. COMPLETION
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("EDA COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print(f"Charts and review file saved in:\n{OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
