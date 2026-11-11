import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

route_df = pd.read_csv(DATA_DIR / "route_profile.csv", dtype={"route_id": str})
trips_df = pd.read_csv(DATA_DIR / "trips.txt", dtype={"route_id": str})

# Route IDs available in trips.txt
actual_route_ids = set(trips_df["route_id"].dropna().unique())

# Routes with zero scheduled trips
zero_routes = route_df[route_df["trip_count"] == 0].copy()

# Check whether each route exists in trips.txt
zero_routes["found_in_trips_file"] = (
    zero_routes["route_id"].isin(actual_route_ids)
)

print("Total zero-trip routes:", len(zero_routes))
print(
    "Zero-trip routes found in trips.txt:",
    zero_routes["found_in_trips_file"].sum()
)
print(
    "Zero-trip routes not found in trips.txt:",
    (~zero_routes["found_in_trips_file"]).sum()
)

zero_routes.to_csv(
    REPORT_DIR / "zero_trip_route_validation.csv",
    index=False
)

print("Validation report saved successfully!")