
import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
INPUT_FILE = PROJECT_DIR / "reports" / "route_optimization_suggestions.csv"
OUTPUT_FILE = PROJECT_DIR / "reports" / "baseline_metrics.csv"

df = pd.read_csv(INPUT_FILE)

metrics = {
    "metric": [
        "total_routes",
        "total_scheduled_trips",
        "total_stop_events",
        "average_trips_per_route",
        "average_active_hours",
        "high_activity_routes",
        "medium_activity_routes",
        "low_activity_routes"
    ],
    "baseline_value": [
        len(df),
        df["trip_count"].sum(),
        df["total_stop_events"].sum(),
        round(df["trip_count"].mean(), 2),
        round(df["active_hours"].mean(), 2),
        (df["activity_level"] == "High Scheduled Activity").sum(),
        (df["activity_level"] == "Medium Scheduled Activity").sum(),
        (df["activity_level"] == "Low Scheduled Activity").sum()
    ]
}

result = pd.DataFrame(metrics)
result.to_csv(OUTPUT_FILE, index=False)

print("Baseline metrics saved successfully!")
print(result.to_string(index=False))
print(f"\nSaved to: {OUTPUT_FILE}")
