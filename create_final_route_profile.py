
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

print("Loading route datasets...")

# Load route details and categories
routes = pd.read_csv(
    REPORT_DIR / "passenger_scope_review.csv",
    dtype={"route_id": str}
)

# Load route lengths
lengths = pd.read_csv(
    DATA_DIR / "route_length_summary.csv",
    dtype={"route_id": str}
)

# Load corrected passenger estimates
passengers = pd.read_csv(
    DATA_DIR / "estimated_route_passengers_bmtc.csv",
    dtype={"route_id": str}
)

# Merge route details and route lengths
df = routes.merge(
    lengths,
    on="route_id",
    how="left",
    validate="one_to_one"
)

# Integrate estimated passenger details
df = df.merge(
    passengers[[
        "route_id",
        "estimated_daily_passengers",
        "reference_year",
        "data_type"
    ]],
    on="route_id",
    how="left",
    validate="one_to_one"
)

# Flag route lengths for review
df["route_length_status"] = "Within screening range"

df.loc[
    df["route_length_km"] < 1,
    "route_length_status"
] = "Short route - Review"

df.loc[
    df["route_length_km"] > 100,
    "route_length_status"
] = "Long route - Review"

df.loc[
    df["route_length_km"].isna(),
    "route_length_status"
] = "Length unavailable"

# Validate route count
if len(df) != len(routes):
    raise ValueError("Route count mismatch.")

# Validate scheduled trip count
if df["trip_count"].sum() != routes["trip_count"].sum():
    raise ValueError("Scheduled trip count mismatch.")

# Validate passenger estimation scope
included = df["passenger_scope"] == "Included"
excluded = df["passenger_scope"] == "Excluded"

if df.loc[included, "estimated_daily_passengers"].isna().any():
    raise ValueError("Missing included passenger estimates.")

if df.loc[excluded, "estimated_daily_passengers"].notna().any():
    raise ValueError("Excluded routes have passenger estimates.")

# Validate passenger total
expected_total = passengers["estimated_daily_passengers"].sum()
actual_total = df["estimated_daily_passengers"].sum()

if not np.isclose(actual_total, expected_total,
                  rtol=0, atol=0.01):
    raise ValueError("Passenger total mismatch.")

# Save final integrated dataset
df.to_csv(
    DATA_DIR / "final_route_profile.csv",
    index=False
)

# Save routes requiring length review
review = df[
    df["route_length_status"] != "Within screening range"
]

review.to_csv(
    REPORT_DIR / "route_length_review.csv",
    index=False
)

# Display verification results
print("\nFinal route profile created successfully!")

print("Total routes:", len(df))
print("Total scheduled trips:", df["trip_count"].sum())

print("Routes with calculated length:",
      df["route_length_km"].notna().sum())

print("Routes without calculated length:",
      df["route_length_km"].isna().sum())

print("Passenger estimation included routes:",
      included.sum())

print("Passenger estimation excluded routes:",
      excluded.sum())

print("Total estimated daily passengers:",
      round(actual_total, 2))

print("\nRoute length status:")
print(df["route_length_status"].value_counts())

print("\nTop 10 routes by estimated passengers:")

print(df[[
    "route_id",
    "trip_count",
    "route_length_km",
    "estimated_daily_passengers"
]].sort_values(
    "estimated_daily_passengers",
    ascending=False
).head(10).round(2).to_string(index=False))

print("\nFinal route profile saved successfully!")

