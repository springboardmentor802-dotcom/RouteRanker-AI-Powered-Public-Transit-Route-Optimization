
import pandas as pd
import numpy as np
from pathlib import Path
import math

PROJECT_DIR = Path(__file__).resolve().parent

INPUT_FILE = PROJECT_DIR / "reports" / "route_optimization_suggestions.csv"
ROUTE_OUTPUT = PROJECT_DIR / "reports" / "optimization_scenario_routes.csv"
SUMMARY_OUTPUT = PROJECT_DIR / "reports" / "optimization_impact_comparison.csv"
TEXT_OUTPUT = PROJECT_DIR / "reports" / "optimization_impact_summary.txt"

print("Loading baseline route data...")
df = pd.read_csv(INPUT_FILE)

# Create hypothetical schedule scenario
df["proposed_trip_count"] = df["trip_count"]

high_mask = df["activity_level"] == "High Scheduled Activity"
low_mask = df["activity_level"] == "Low Scheduled Activity"

# High activity: hypothetical 10% increase
df.loc[high_mask, "proposed_trip_count"] = (
    df.loc[high_mask, "trip_count"] * 1.10
).apply(math.ceil)

# Low activity: hypothetical 10% reduction, minimum 1 trip
df.loc[low_mask, "proposed_trip_count"] = (
    df.loc[low_mask, "trip_count"] * 0.90
).apply(math.floor).clip(lower=1)

# Estimate stop events proportionally to scheduled trips.
# This is an estimate, not an actual revised timetable.
df["estimated_proposed_stop_events"] = np.where(
    df["trip_count"] > 0,
    (
        df["total_stop_events"]
        * df["proposed_trip_count"]
        / df["trip_count"]
    ).round(),
    0
)

df["trip_change"] = (
    df["proposed_trip_count"] - df["trip_count"]
)

df.to_csv(ROUTE_OUTPUT, index=False)

# Baseline and proposed summary
baseline_trips = int(df["trip_count"].sum())
proposed_trips = int(df["proposed_trip_count"].sum())

baseline_events = int(df["total_stop_events"].sum())
proposed_events = int(df["estimated_proposed_stop_events"].sum())

summary = pd.DataFrame({
    "metric": [
        "total_routes",
        "scheduled_trips",
        "estimated_stop_events",
        "average_trips_per_route"
    ],
    "baseline": [
        len(df),
        baseline_trips,
        baseline_events,
        round(df["trip_count"].mean(), 2)
    ],
    "proposed_scenario": [
        len(df),
        proposed_trips,
        proposed_events,
        round(df["proposed_trip_count"].mean(), 2)
    ]
})

summary["change"] = (
    summary["proposed_scenario"] - summary["baseline"]
)

summary.to_csv(SUMMARY_OUTPUT, index=False)

# Generate text summary
adjusted_routes = int((df["trip_change"] != 0).sum())
unchanged_routes = int((df["trip_change"] == 0).sum())

with open(TEXT_OUTPUT, "w", encoding="utf-8") as file:
    file.write("ROUTERANKER - HYPOTHETICAL OPTIMIZATION SCENARIO\n")
    file.write("=" * 55 + "\n\n")
    file.write("Scenario assumptions:\n")
    file.write("- High activity routes: 10% scheduled trip increase\n")
    file.write("- Low activity routes: 10% scheduled trip reduction\n")
    file.write("- Minimum one scheduled trip per route\n")
    file.write("- Medium activity routes: no change\n\n")
    file.write("Comparison:\n")
    file.write(summary.to_string(index=False))
    file.write("\n\n")
    file.write(f"Routes with changed trip counts: {adjusted_routes}\n")
    file.write(f"Routes with unchanged trip counts: {unchanged_routes}\n\n")
    file.write(
        "IMPORTANT: This is a hypothetical schedule-based scenario. "
        "It does not establish actual passenger demand, overcrowding, "
        "service quality improvement, or real-world optimization impact.\n"
    )

print("\nScenario generated successfully!")
print("\nComparison:")
print(summary.to_string(index=False))
print("\nRoutes with changed trips:", adjusted_routes)
print("Routes unchanged:", unchanged_routes)
print("\nGenerated files:")
print(ROUTE_OUTPUT)
print(SUMMARY_OUTPUT)
print(TEXT_OUTPUT)

