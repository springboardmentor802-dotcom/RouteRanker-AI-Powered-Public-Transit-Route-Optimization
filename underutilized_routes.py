import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

route_df = pd.read_csv(DATA_DIR / "route_profile.csv")

route_df["trip_count"] = pd.to_numeric(
    route_df["trip_count"], errors="coerce"
)

route_df = route_df.dropna(subset=["route_id", "trip_count"])

# Keep one record per route
route_df = route_df.groupby("route_id", as_index=False).agg({
    "trip_count": "max"
})

# Separate routes with and without scheduled trips
zero_trip_routes = route_df[route_df["trip_count"] == 0]
active_routes = route_df[route_df["trip_count"] > 0].copy()

# Find bottom 10% among routes with scheduled trips
threshold = active_routes["trip_count"].quantile(0.10)

low_service_routes = active_routes[
    active_routes["trip_count"] <= threshold
].sort_values("trip_count")

# Save reports
low_service_routes.to_csv(
    REPORT_DIR / "low_scheduled_service_routes.csv",
    index=False
)

zero_trip_routes.to_csv(
    REPORT_DIR / "zero_trip_routes.csv",
    index=False
)

# Plot the 20 routes with the fewest scheduled trips
plot_data = low_service_routes.head(20)

plt.figure(figsize=(12, 6))
plt.bar(
    plot_data["route_id"].astype(str),
    plot_data["trip_count"]
)
plt.title("Routes with the Fewest Scheduled Trips")
plt.xlabel("Route ID")
plt.ylabel("Scheduled Trip Count")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(REPORT_DIR / "low_scheduled_service_routes.png")
plt.close()

print("Updated low-service analysis completed!")
print("Routes with scheduled trips:", len(active_routes))
print("Zero-trip routes:", len(zero_trip_routes))
print("10th percentile threshold:", threshold)
print("Low scheduled service routes:", len(low_service_routes))
print("Reports saved in reports folder.")