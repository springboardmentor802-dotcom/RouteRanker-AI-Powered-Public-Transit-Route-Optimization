
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

DATA_FILE = Path("processed_data/telangana_route_features.csv")
OUTPUT_DIR = Path("processed_data/eda_charts")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Feature dataset not found: {DATA_FILE}"
        )

    df = pd.read_csv(DATA_FILE)

    print("=" * 55)
    print("ROUTE RANKER - EXPLORATORY DATA ANALYSIS")
    print("=" * 55)

    print(f"\nDataset shape: {df.shape}")
    print(f"Number of routes: {df['route_id'].nunique()}")

    numeric = df.select_dtypes(include="number")

    print("\n1. NUMERICAL SUMMARY")
    print(numeric.describe().round(2).to_string())

    print("\n2. MISSING VALUES")
    missing = df.isnull().sum()
    print(missing[missing > 0].to_string()
          if missing.any() else "No missing values.")

    print("\n3. ROUTES WITH MOST SCHEDULED TRIPS")
    print(
        df.nlargest(10, "total_trips")[
            ["route_id", "route_long_name", "total_trips",
             "unique_stops", "mean_trip_duration_minutes",
             "mean_trip_straight_line_km"]
        ].to_string(index=False)
    )

    print("\n4. ROUTES WITH FEWEST SCHEDULED TRIPS")
    print(
        df.nsmallest(10, "total_trips")[
            ["route_id", "route_long_name", "total_trips",
             "unique_stops", "mean_trip_duration_minutes",
             "mean_trip_straight_line_km"]
        ].to_string(index=False)
    )

    # Chart 1: Distribution of scheduled trip counts
    plt.figure(figsize=(9, 5))
    plt.hist(df["total_trips"].dropna(), bins=40)
    plt.title("Distribution of Scheduled Trips per Route")
    plt.xlabel("Number of scheduled trips")
    plt.ylabel("Number of routes")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "trip_distribution.png", dpi=150)
    plt.close()

    # Chart 2: Distribution of estimated trip distances
    plt.figure(figsize=(9, 5))
    plt.hist(
        df["mean_trip_straight_line_km"].dropna(),
        bins=40
    )
    plt.title("Distribution of Mean Trip Distance")
    plt.xlabel("Estimated straight-line distance (km)")
    plt.ylabel("Number of routes")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "distance_distribution.png", dpi=150)
    plt.close()

    # Chart 3: Distribution of scheduled trip duration
    plt.figure(figsize=(9, 5))
    plt.hist(
        df["mean_trip_duration_minutes"].dropna(),
        bins=40
    )
    plt.title("Distribution of Mean Trip Duration")
    plt.xlabel("Scheduled duration (minutes)")
    plt.ylabel("Number of routes")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "duration_distribution.png", dpi=150)
    plt.close()

    # Chart 4: Trip count compared with estimated distance
    plot_data = df.dropna(
        subset=["total_trips", "mean_trip_straight_line_km"]
    )

    plt.figure(figsize=(9, 5))
    plt.scatter(
        plot_data["mean_trip_straight_line_km"],
        plot_data["total_trips"],
        alpha=0.6
    )
    plt.title("Scheduled Trips vs Estimated Route Distance")
    plt.xlabel("Mean straight-line trip distance (km)")
    plt.ylabel("Number of scheduled trips")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "trips_vs_distance.png", dpi=150)
    plt.close()

    # Chart 5: Routes with the most scheduled trips
    top_routes = df.nlargest(15, "total_trips").copy()
    top_routes = top_routes.sort_values("total_trips")

    plt.figure(figsize=(10, 7))
    plt.barh(
        top_routes["route_id"].astype(str),
        top_routes["total_trips"]
    )
    plt.title("15 Routes with the Most Scheduled Trips")
    plt.xlabel("Number of scheduled trips")
    plt.ylabel("Route ID")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "top_routes.png", dpi=150)
    plt.close()

    # Save a table of potential anomalies for review.
    # These are flags for inspection, not proof of errors.
    flags = df[
        (df["mean_trip_straight_line_km"] > 100)
        | (df["mean_trip_duration_minutes"] > 600)
        | (df["mean_trip_duration_minutes"] <= 0)
        | (df["mean_trip_duration_minutes"].isna())
    ].copy()

    flags.to_csv(
        OUTPUT_DIR / "routes_to_review.csv",
        index=False
    )

    print("\n5. POTENTIAL ANOMALIES")
    print(f"Routes flagged for review: {len(flags)}")
    print("See routes_to_review.csv for details.")

    print("\nEDA charts saved in:")
    print(OUTPUT_DIR.resolve())


if __name__ == "__main__":
    main()
