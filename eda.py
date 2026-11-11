
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Project folder
PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"

# Load processed datasets
route_df = pd.read_csv(DATA_DIR / "route_profile.csv")
hourly_df = pd.read_csv(DATA_DIR / "hourly_route_profile.csv")

# Load GTFS datasets for geographical heatmap
stops_df = pd.read_csv(DATA_DIR / "stops.txt", dtype={"stop_id": str})
stop_times_df = pd.read_csv(DATA_DIR / "stop_times.txt", dtype={"stop_id": str, "trip_id": str})
trips_df = pd.read_csv(DATA_DIR / "trips.txt", dtype={"trip_id": str})

# Connect stop times with routes
route_stops = stop_times_df.merge(
    trips_df[["trip_id", "route_id"]],
    on="trip_id",
    how="left"
)

# Connect route stops with geographical coordinates
route_stops = route_stops.merge(
    stops_df[["stop_id", "stop_lat", "stop_lon"]],
    on="stop_id",
    how="left"
)

# Remove records without valid coordinates
route_stops["stop_lat"] = pd.to_numeric(route_stops["stop_lat"], errors="coerce")
route_stops["stop_lon"] = pd.to_numeric(route_stops["stop_lon"], errors="coerce")

valid_stops = route_stops.dropna(subset=["stop_lat", "stop_lon"])

print("Total scheduled stop events:", len(route_stops))
print("Events with valid coordinates:", len(valid_stops))
print("Events without coordinates:", len(route_stops) - len(valid_stops))

# Create geographical stop-event density heatmap
plt.figure(figsize=(10, 8))

plt.hexbin(
    valid_stops["stop_lon"],
    valid_stops["stop_lat"],
    gridsize=40,
    mincnt=1
)

plt.colorbar(label="Scheduled Stop Events")
plt.title("Bengaluru Route Activity Density Heatmap")
plt.xlabel("Longitude")
plt.ylabel("Latitude")
plt.tight_layout()

plt.savefig(PROJECT_DIR / "reports" / "route_density_heatmap.png")
plt.show()

print("Route density heatmap saved successfully!")

# 1. Basic information
print("Route Profile Shape:", route_df.shape)
print("Hourly Profile Shape:", hourly_df.shape)

print("\nRoute Profile Columns:")
print(route_df.columns.tolist())

print("\nFirst 5 Routes:")
print(route_df.head())

# 2. Top 10 routes by scheduled trip count
top_routes = (
    route_df.sort_values("trip_count", ascending=False)
    .head(10)
)

plt.figure(figsize=(10, 5))
plt.bar(
    top_routes["route_id"].astype(str),
    top_routes["trip_count"]
)
plt.title("Top 10 Routes by Scheduled Trip Count")
plt.xlabel("Route ID")
plt.ylabel("Scheduled Trip Count")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(PROJECT_DIR / "reports" / "top_routes.png")
plt.show()

# 3. Stop events by hour
hourly_summary = hourly_df.groupby("hour")["stop_event_count"].sum()

plt.figure(figsize=(10, 5))
plt.plot(hourly_summary.index, hourly_summary.values, marker="o")
plt.title("Hourly Stop Event Pattern")
plt.xlabel("Hour of Day")
plt.ylabel("Total Stop Events")
plt.xticks(range(0, 24))
plt.grid(True)
plt.tight_layout()
plt.savefig(PROJECT_DIR / "reports" / "hourly_pattern.png")
plt.show()

print("\nEDA completed. Graphs saved in reports folder.")

report_path = PROJECT_DIR / "reports" / "eda_report.txt"

with open(report_path, "w", encoding="utf-8") as file:
    file.write("RouteRanker - EDA Report\n")
    file.write("========================\n\n")

    file.write(f"Total routes analysed: {len(route_df)}\n")
    file.write(
        f"Routes with scheduled trips: "
        f"{(route_df['trip_count'] > 0).sum()}\n"
    )

    file.write("\nTop 10 routes by scheduled trip count:\n")
    file.write(
        top_routes[["route_id", "trip_count"]]
        .to_string(index=False)
    )

    file.write("\n\nHourly stop-event totals:\n")
    file.write(hourly_summary.to_string())

    file.write(
        "\n\nNote: Stop events represent scheduled transit activity, "
        "not passenger counts.\n"
    )

report_path = PROJECT_DIR / "reports" / "eda_report.txt"    
with open(report_path, "w", encoding="utf-8") as file:
    file.write("RouteRanker - EDA Report\n")
    file.write("========================\n\n")

    file.write(f"Total routes analysed: {len(route_df)}\n")
    file.write(
        f"Routes with scheduled trips: "
        f"{(route_df['trip_count'] > 0).sum()}\n"
    )

    file.write("\nTop 10 routes by scheduled trip count:\n")
    file.write(
        top_routes[["route_id", "trip_count"]]
        .to_string(index=False)
    )

    file.write("\n\nHourly stop-event totals:\n")
    file.write(hourly_summary.to_string())

    file.write(
        "\n\nNote: Stop events represent scheduled transit activity, "
        "not passenger counts.\n"
    )

print("EDA report saved successfully.")