import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"

route_df = pd.read_csv(DATA_DIR / "route_profile.csv")
hourly_df = pd.read_csv(DATA_DIR / "hourly_route_profile.csv")

print("\n--- ROUTE PROFILE ---")
print(route_df.info())
print("\nColumns:", route_df.columns.tolist())
print("\nMissing values:\n", route_df.isnull().sum())
print("\nRoute type values:\n", route_df["route_type"].value_counts(dropna=False))
print("\nTrip count statistics:\n", route_df["trip_count"].describe())

print("\n--- HOURLY PROFILE ---")
print(hourly_df.info())
print("\nColumns:", hourly_df.columns.tolist())
print("\nMissing values:\n", hourly_df.isnull().sum())