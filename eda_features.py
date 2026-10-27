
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

        plt.title("Scheduled Departures by Hour")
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
    # 14. COMPLETION
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("EDA COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print(f"Charts and review file saved in:\n{OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
