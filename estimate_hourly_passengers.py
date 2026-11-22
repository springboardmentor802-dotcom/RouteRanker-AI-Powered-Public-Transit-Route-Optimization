import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"

# Load corrected passenger dataset
routes = pd.read_csv(
    DATA_DIR / "estimated_route_passengers_bmtc.csv",
    dtype={"route_id": str}
)

hourly = pd.read_csv(
    DATA_DIR / "hourly_route_profile.csv",
    dtype={"route_id": str}
)

# Include only eligible routes
df = hourly.merge(
    routes[["route_id", "estimated_daily_passengers"]],
    on="route_id",
    how="inner",
    validate="many_to_one"
)

# Peak-hour demand assumptions
df["demand_weight"] = 1.0

clock_hour = df["hour"] % 24

peak_hours = (
    clock_hour.between(7, 9)
    | clock_hour.between(17, 19)
)

df.loc[peak_hours, "demand_weight"] = 1.3

# Calculate weighted hourly activity
df["weighted_activity"] = (
    df["stop_event_count"] * df["demand_weight"]
)

df["total_weighted_activity"] = (
    df.groupby("route_id")["weighted_activity"]
    .transform("sum")
)

if (df["total_weighted_activity"] <= 0).any():
    raise ValueError("Invalid hourly activity.")

# Estimate hourly passengers
df["estimated_hourly_passengers"] = (
    df["weighted_activity"]
    / df["total_weighted_activity"]
    * df["estimated_daily_passengers"]
)

df["reference_year"] = "2019-20"
df["data_type"] = "Estimated"

# Validate passenger totals
daily_total = routes["estimated_daily_passengers"].sum()
hourly_total = df["estimated_hourly_passengers"].sum()

if not np.isclose(
    daily_total, hourly_total, rtol=0, atol=0.01
):
    raise ValueError("Passenger totals do not match.")

# Save corrected output
df.to_csv(
    DATA_DIR / "estimated_hourly_passengers_bmtc.csv",
    index=False
)

print("Corrected hourly passenger estimation completed!")
print("Total hourly records:", len(df))
print("Unique active routes:", df["route_id"].nunique())
print("Daily passenger total:", round(daily_total, 2))
print("Hourly passenger total:", round(hourly_total, 2))
print("Corrected dataset saved successfully!")