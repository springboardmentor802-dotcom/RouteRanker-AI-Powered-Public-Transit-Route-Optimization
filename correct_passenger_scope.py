
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

# Load existing datasets
routes = pd.read_csv(
    DATA_DIR / "route_profile.csv",
    dtype={"route_id": str}
)

passengers = pd.read_csv(
    DATA_DIR / "cleaned_passenger_data.csv"
)

# Identify route categories
names = routes["route_long_name"].fillna("")

ksrtc = names.str.contains(
    "KSRTC", case=False, regex=False
)

depot = names.str.contains(
    "Depot", case=False, regex=False
)

routes["route_category"] = "Other routes"

routes.loc[depot, "route_category"] = "Depot named"
routes.loc[ksrtc, "route_category"] = "KSRTC named"

routes["passenger_scope"] = "Included"
routes.loc[ksrtc, "passenger_scope"] = "Excluded"

# Save complete route scope report
routes.to_csv(
    REPORT_DIR / "passenger_scope_review.csv",
    index=False
)

# Separate passenger estimation dataset
eligible = routes[~ksrtc].copy()

# Select historical passenger reference
reference_year = "2019-20"

daily_passengers = passengers.loc[
    passengers["year"] == reference_year,
    "daily_passengers"
].iloc[0]

# Calculate eligible scheduled trips
total_trips = eligible["trip_count"].sum()

if total_trips <= 0:
    raise ValueError("Invalid total trip count.")

# Recalculate estimated passengers
eligible["estimated_daily_passengers"] = (
    eligible["trip_count"]
    / total_trips
    * daily_passengers
)

eligible["reference_year"] = reference_year
eligible["data_type"] = "Estimated"

# Validate passenger totals
estimated_total = eligible[
    "estimated_daily_passengers"
].sum()

if not np.isclose(
    estimated_total, daily_passengers,
    rtol=0, atol=0.01
):
    raise ValueError("Passenger totals do not match.")

# Save corrected passenger estimates
eligible.to_csv(
    DATA_DIR / "estimated_route_passengers_bmtc.csv",
    index=False
)

# Display verification results
print("Passenger scope correction completed!")

print("\nOriginal routes:", len(routes))
print("Excluded KSRTC named routes:", ksrtc.sum())
print("Included routes:", len(eligible))
print("Included scheduled trips:", total_trips)

print("Historical daily passengers:",
      daily_passengers)

print("Total estimated passengers:",
      round(estimated_total, 2))

print("\nPassenger scope summary:")

print(
    routes.groupby("route_category").agg(
        total_routes=("route_id", "count"),
        total_trips=("trip_count", "sum")
    ).to_string()
)

print("\nCorrected passenger dataset saved successfully!")
