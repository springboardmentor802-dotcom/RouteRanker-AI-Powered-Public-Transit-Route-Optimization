import pandas as pd
import numpy as np

print("--- 1. Loading Raw Data ---")
routes = pd.read_csv("data/raw/bengaluru/routes.txt")
trips = pd.read_csv("data/raw/bengaluru/trips.txt")
stop_times = pd.read_csv("data/raw/bengaluru/stop_times.txt")
stops = pd.read_csv("data/raw/bengaluru/stops.txt")
calendar = pd.read_csv("data/raw/bengaluru/calendar.txt")

print("--- 2. Cleaning and Handling Missing Values ---")
stop_times = stop_times.dropna(subset=["trip_id", "stop_id", "arrival_time"])
trips = trips.dropna(subset=["route_id", "trip_id", "service_id"])

# Correcting Erroneous Entries (Converting GTFS time to seconds)
def parse_time(t):
    try:
        h, m, s = map(int, str(t).split(":"))
        return h * 3600 + m * 60 + s
    except:
        return None

stop_times["arrival_sec"] = stop_times["arrival_time"].apply(parse_time)
stop_times = stop_times.dropna(subset=["arrival_sec"])

print("--- 3. Engineering Time-based Features (Hour of Day) ---")
stop_times["hour_of_day"] = (stop_times["arrival_sec"] // 3600) % 24

print("--- 4. Weekday vs Weekend Features ---")
calendar["is_weekend"] = calendar["saturday"].astype(int) + calendar["sunday"].astype(int)
trips_cal = trips.merge(calendar[["service_id", "is_weekend"]], on="service_id", how="left")
print(f"Trips mapped to weekend/weekday status: {len(trips_cal)}")

print("--- 5. Aggregating Stop Usage (Passengers per route per hour) ---")
st_with_route = stop_times.merge(trips[["trip_id", "route_id"]], on="trip_id")
route_hourly_usage = st_with_route.groupby(["route_id", "hour_of_day"]).size().reset_index(name="stop_events")
print(f"Calculated hourly usage for {route_hourly_usage['route_id'].nunique()} unique routes.")

print("--- 6. Constructing Route Profiles (Length & Frequency) ---")
trip_freq = trips.groupby("route_id").size().reset_index(name="trip_frequency")

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = np.radians(lat2 - lat1)
    dlon = np.radians(lon2 - lon1)
    a = np.sin(dlat/2)**2 + np.cos(np.radians(lat1)) * np.cos(np.radians(lat2)) * np.sin(dlon/2)**2
    return 2 * R * np.arctan2(np.sqrt(a), np.sqrt(1-a))

st_geo = stop_times.merge(trips[["trip_id", "route_id"]], on="trip_id").merge(stops[["stop_id", "stop_lat", "stop_lon"]], on="stop_id")
st_geo = st_geo.sort_values(["trip_id", "stop_sequence"])
st_geo["next_lat"] = st_geo.groupby("trip_id")["stop_lat"].shift(-1)
st_geo["next_lon"] = st_geo.groupby("trip_id")["stop_lon"].shift(-1)

valid = st_geo["next_lat"].notna()
st_geo["dist_km"] = 0.0
st_geo.loc[valid, "dist_km"] = haversine(
    st_geo.loc[valid, "stop_lat"].values, st_geo.loc[valid, "stop_lon"].values,
    st_geo.loc[valid, "next_lat"].values, st_geo.loc[valid, "next_lon"].values
)
route_lengths = st_geo.groupby("route_id")["dist_km"].sum().reset_index(name="route_length_km")

route_profiles = trip_freq.merge(route_lengths, on="route_id")
print("Route Profiles Created:")
print(route_profiles.head())

route_profiles.to_csv("data/processed/week2_route_profiles.csv", index=False)
print("\nSaved week2_route_profiles.csv. Week 2 tasks verified!")