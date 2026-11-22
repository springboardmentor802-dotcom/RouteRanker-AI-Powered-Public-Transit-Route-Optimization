
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

# Load overcrowding dataset
print("Loading passenger overcrowding data...")

df = pd.read_csv(
    DATA_DIR / "overcrowding_analysis.csv",
    dtype={"route_id": str}
)

# Simulation settings
TARGET_OCCUPANCY = 100

# Validate input values
if (df["hourly_trip_count"] <= 0).any():
    raise ValueError("Invalid hourly trip counts.")

if (df["assumed_bus_capacity"] <= 0).any():
    raise ValueError("Invalid bus capacity.")

# Calculate required active trip slots
df["required_trip_slots"] = np.ceil(
    df["estimated_hourly_passengers"]
    / (
        df["assumed_bus_capacity"]
        * TARGET_OCCUPANCY / 100
    )
).astype(int)

# Maintain existing service or increase availability
df["optimized_trip_slots"] = np.maximum(
    df["hourly_trip_count"],
    df["required_trip_slots"]
)

# Additional service requirement
df["additional_trip_slots"] = (
    df["optimized_trip_slots"]
    - df["hourly_trip_count"]
)

# Calculate optimized passenger pressure
df["optimized_passengers_per_trip"] = (
    df["estimated_hourly_passengers"]
    / df["optimized_trip_slots"]
)

df["optimized_occupancy_percent"] = (
    df["optimized_passengers_per_trip"]
    / df["assumed_bus_capacity"]
    * 100
)

# Updated overcrowding status
df["optimized_status"] = np.where(
    df["optimized_occupancy_percent"] > 100.000001,
    "Overcrowded",
    "Balanced"
)

# Calculate reduction in occupancy proxy
df["occupancy_reduction"] = (
    df["occupancy_proxy_percent"]
    - df["optimized_occupancy_percent"]
)

# Generate recommendations
df["optimization_recommendation"] = np.where(
    df["additional_trip_slots"] > 0,
    "Review increasing service frequency",
    "Maintain current service and monitor"
)

df["scenario_type"] = "Simulated"

# Save complete optimization results
df.to_csv(
    REPORT_DIR / "passenger_optimization_results.csv",
    index=False
)

# Routes requiring additional service
priority = df[
    df["additional_trip_slots"] > 0
].sort_values(
    "occupancy_proxy_percent",
    ascending=False
)

priority.to_csv(
    REPORT_DIR / "passenger_optimization_suggestions.csv",
    index=False
)

# Calculate baseline and optimized metrics
baseline_overcrowded = (
    df["overcrowding_status"] == "Overcrowded"
).sum()

optimized_overcrowded = (
    df["optimized_status"] == "Overcrowded"
).sum()

baseline_slots = df["hourly_trip_count"].sum()
optimized_slots = df["optimized_trip_slots"].sum()

# Generate comparison report
comparison = pd.DataFrame({
    "metric": [
        "total_route_hour_records",
        "estimated_passenger_journeys",
        "active_trip_slots",
        "overcrowded_records",
        "balanced_records",
        "mean_occupancy_proxy_percent",
        "maximum_occupancy_proxy_percent"
    ],

    "baseline": [
        len(df),
        df["estimated_hourly_passengers"].sum(),
        baseline_slots,
        baseline_overcrowded,
        len(df) - baseline_overcrowded,
        df["occupancy_proxy_percent"].mean(),
        df["occupancy_proxy_percent"].max()
    ],

    "optimized": [
        len(df),
        df["estimated_hourly_passengers"].sum(),
        optimized_slots,
        optimized_overcrowded,
        len(df) - optimized_overcrowded,
        df["optimized_occupancy_percent"].mean(),
        df["optimized_occupancy_percent"].max()
    ]
})

comparison["change"] = (
    comparison["optimized"]
    - comparison["baseline"]
)

comparison.to_csv(
    REPORT_DIR / "passenger_optimization_comparison.csv",
    index=False
)

# Calculate simulated overcrowding reduction
if baseline_overcrowded > 0:
    reduction = (
        (baseline_overcrowded - optimized_overcrowded)
        / baseline_overcrowded
        * 100
    )
else:
    reduction = 0

# Display results
print("\nPassenger route optimization completed!")

print("\nBaseline vs Optimized Comparison:")
print(comparison.round(2).to_string(index=False))

print("\nAdditional active trip slots:",
      df["additional_trip_slots"].sum())

print("Affected unique routes:",
      priority["route_id"].nunique())

print("Simulated overcrowding reduction:",
      round(reduction, 2), "%")

print("\nTop 10 optimization recommendations:")

print(priority[[
    "route_id",
    "hour",
    "hourly_trip_count",
    "optimized_trip_slots",
    "additional_trip_slots",
    "occupancy_proxy_percent",
    "optimized_occupancy_percent"
]].head(10).round(2).to_string(index=False))

print("\nOptimization reports saved successfully!")
