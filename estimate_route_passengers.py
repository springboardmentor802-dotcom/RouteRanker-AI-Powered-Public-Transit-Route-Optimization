
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"

# Load datasets
routes = pd.read_csv(DATA_DIR / "route_profile.csv")
passengers = pd.read_csv(
    DATA_DIR / "cleaned_passenger_data.csv"
)

# Select historical reference year
reference_year = "2019-20"

daily_passengers = passengers.loc[
    passengers["year"] == reference_year,
    "daily_passengers"
].iloc[0]

# Calculate total scheduled trips
total_trips = routes["trip_count"].sum()

# Estimate passenger distribution
routes["estimated_daily_passengers"] = (
    routes["trip_count"] / total_trips
    * daily_passengers
).round(2)

# Record estimation details
routes["reference_year"] = reference_year
routes["data_type"] = "Estimated"

# Save results
routes.to_csv(
    DATA_DIR / "estimated_route_passengers.csv",
    index=False
)

print("Route passenger estimation completed!")
print("Total routes:", len(routes))
print("Total scheduled trips:", total_trips)
print("Reference daily passengers:", daily_passengers)

print("\nTop 10 routes by estimated passengers:")

print(
    routes[[
        "route_id",
        "trip_count",
        "estimated_daily_passengers"
    ]].sort_values(
        "estimated_daily_passengers",
        ascending=False
    ).head(10).to_string(index=False)
)

