
import pandas as pd
from pathlib import Path
from itertools import combinations
from collections import defaultdict

# Project paths
PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Load GTFS files
stop_times = pd.read_csv(
    DATA_DIR / "stop_times.txt",
    dtype={"trip_id": str, "stop_id": str}
)

trips = pd.read_csv(
    DATA_DIR / "trips.txt",
    dtype={"trip_id": str, "route_id": str}
)

# Connect trips with routes
data = stop_times.merge(
    trips[["trip_id", "route_id"]],
    on="trip_id",
    how="inner"
)

# Keep unique route-stop combinations
route_stops = data[["route_id", "stop_id"]].drop_duplicates()

# Count stops used by each route
route_stop_counts = route_stops.groupby("route_id")["stop_id"].nunique()

# Find routes sharing common stops
stop_routes = route_stops.groupby("stop_id")["route_id"].apply(
    lambda x: sorted(set(x))
)

shared_counts = defaultdict(int)

for routes in stop_routes:
    for route_a, route_b in combinations(routes, 2):
        shared_counts[(route_a, route_b)] += 1

# Create results
results = []

for (route_a, route_b), shared in shared_counts.items():
    if shared >= 3:
        smaller_route = min(
            route_stop_counts[route_a],
            route_stop_counts[route_b]
        )

        overlap_percentage = (shared / smaller_route) * 100

        results.append({
            "route_a": route_a,
            "route_b": route_b,
            "shared_stops": shared,
            "overlap_percentage": round(overlap_percentage, 2)
        })

overlap_df = pd.DataFrame(results)

if not overlap_df.empty:
    overlap_df = overlap_df.sort_values(
        "shared_stops", ascending=False
    )

output_path = REPORT_DIR / "overlapping_routes.csv"
overlap_df.to_csv(output_path, index=False)

print("Overlapping route analysis completed!")
print("Route-stop combinations:", len(route_stops))
print("Potential overlapping route pairs:", len(overlap_df))
print("Results saved to:", output_path)

print("\nTop 10 overlapping route pairs:")
print(overlap_df.head(10).to_string(index=False))
