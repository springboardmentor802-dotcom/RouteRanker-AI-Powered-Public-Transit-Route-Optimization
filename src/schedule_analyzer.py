"""
schedule_analyzer.py
Module for GTFS schedule analytics, headway computation, trip duration calculation,
geodesic distance estimation, and commercial operating speed profiling.
"""

from typing import Dict, Tuple
import pandas as pd
import numpy as np


def time_to_minutes(time_series: pd.Series) -> pd.Series:
    """Vectorized conversion of GTFS 'HH:MM:SS' time strings to float minutes from midnight."""
    # Split strings by ':'
    time_parts = time_series.str.split(":", expand=True).astype(float)
    return time_parts[0] * 60.0 + time_parts[1] + time_parts[2] / 60.0


def calculate_haversine_distance(lat1: np.ndarray, lon1: np.ndarray,
                                 lat2: np.ndarray, lon2: np.ndarray) -> np.ndarray:
    """Calculate the great circle distance between two points on the earth in kilometers."""
    R = 6371.0088  # Earth radius in kilometers
    
    phi1 = np.radians(lat1)
    phi2 = np.radians(lat2)
    delta_phi = np.radians(lat2 - lat1)
    delta_lambda = np.radians(lon2 - lon1)
    
    a = np.sin(delta_phi / 2.0)**2 + np.cos(phi1) * np.cos(phi2) * np.sin(delta_lambda / 2.0)**2
    c = 2.0 * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))
    return R * c


def compute_trip_level_metrics(stop_times_df: pd.DataFrame, stops_df: pd.DataFrame) -> pd.DataFrame:
    """Compute start time, end time, duration, distance, and commercial speed for every scheduled trip.
    
    Args:
        stop_times_df: Raw stop_times DataFrame.
        stops_df: Raw stops DataFrame with stop_lat, stop_lon.
        
    Returns:
        DataFrame indexed by trip_id with duration_min, distance_km, avg_speed_kmh, and stops_count.
    """
    print("[SCHEDULE] Parsing stop times to cumulative minutes...")
    st = stop_times_df.copy()
    st["dep_min"] = time_to_minutes(st["departure_time"])
    st["arr_min"] = time_to_minutes(st["arrival_time"])
    
    # Merge stop coordinates for distance computation
    st = st.merge(stops_df[["stop_id", "stop_lat", "stop_lon"]], on="stop_id", how="left")
    st = st.sort_values(by=["trip_id", "stop_sequence"])
    
    # Calculate stop-to-stop segment distances and travel times
    st["next_trip_id"] = st["trip_id"].shift(-1)
    st["next_lat"] = st["stop_lat"].shift(-1)
    st["next_lon"] = st["stop_lon"].shift(-1)
    st["next_arr_min"] = st["arr_min"].shift(-1)
    
    is_same_trip = (st["trip_id"] == st["next_trip_id"])
    
    # Calculate segment distance
    st["segment_dist_km"] = np.where(
        is_same_trip,
        calculate_haversine_distance(
            st["stop_lat"].values, st["stop_lon"].values,
            st["next_lat"].values, st["next_lon"].values
        ),
        0.0
    )
    
    st["segment_time_min"] = np.where(
        is_same_trip,
        np.maximum(0.0, st["next_arr_min"] - st["dep_min"]),
        0.0
    )
    
    print("[SCHEDULE] Aggregating trip metrics across 44,892 trips...")
    trip_agg = st.groupby("trip_id").agg(
        start_min=("dep_min", "first"),
        end_min=("arr_min", "last"),
        stops_count=("stop_sequence", "count"),
        total_dist_km=("segment_dist_km", "sum")
    ).reset_index()
    
    trip_agg["duration_min"] = np.maximum(1.0, trip_agg["end_min"] - trip_agg["start_min"])
    # Filter realistic urban commercial speeds (e.g. between 5 and 65 km/h)
    trip_agg["speed_kmh"] = (trip_agg["total_dist_km"] / (trip_agg["duration_min"] / 60.0))
    trip_agg["speed_kmh"] = trip_agg["speed_kmh"].clip(lower=5.0, upper=65.0)
    
    return trip_agg, st


def compute_route_headways(trips_df: pd.DataFrame, stop_times_df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Compute scheduled headways (interval between consecutive departures on the same route).
    
    Args:
        trips_df: Raw trips DataFrame (route_id, trip_id, direction_id).
        stop_times_df: Raw stop_times DataFrame.
        
    Returns:
        Tuple of (all_headways_df, route_headway_summary_df).
    """
    print("[SCHEDULE] Computing origin departures for headway analysis...")
    # Find origin departure for each trip (stop_sequence == 1 or minimum sequence)
    st_sorted = stop_times_df.sort_values(by=["trip_id", "stop_sequence"])
    origins = st_sorted.groupby("trip_id").first().reset_index()
    origins["origin_dep_min"] = time_to_minutes(origins["departure_time"])
    
    merged = trips_df.merge(origins[["trip_id", "origin_dep_min", "departure_time"]], on="trip_id", how="inner")
    # Direction defaults to '0' if missing
    merged["direction_id"] = merged["direction_id"].fillna("0")
    
    # Sort by route, direction, and departure time
    merged = merged.sort_values(by=["route_id", "direction_id", "origin_dep_min"])
    
    # Compute headway: difference to previous departure
    merged["prev_route_id"] = merged["route_id"].shift(1)
    merged["prev_direction_id"] = merged["direction_id"].shift(1)
    merged["prev_dep_min"] = merged["origin_dep_min"].shift(1)
    
    is_same_corridor = (merged["route_id"] == merged["prev_route_id"]) & (merged["direction_id"] == merged["prev_direction_id"])
    merged["headway_min"] = np.where(is_same_corridor, merged["origin_dep_min"] - merged["prev_dep_min"], np.nan)
    
    # Filter headways to valid departures (exclude extreme overnight gaps > 180 min)
    valid_headways = merged[merged["headway_min"].notna() & (merged["headway_min"] > 0) & (merged["headway_min"] <= 180)].copy()
    
    # Tag peak periods based on departure hour of the day
    dep_hour = (valid_headways["origin_dep_min"] / 60.0) % 24.0
    valid_headways["is_morning_peak"] = (dep_hour >= 8.0) & (dep_hour < 11.0)
    valid_headways["is_evening_peak"] = (dep_hour >= 17.0) & (dep_hour < 20.0)
    valid_headways["period"] = "Off-Peak"
    valid_headways.loc[valid_headways["is_morning_peak"], "period"] = "Morning Peak (08-11h)"
    valid_headways.loc[valid_headways["is_evening_peak"], "period"] = "Evening Peak (17-20h)"
    
    print(f"[SCHEDULE] Computed {len(valid_headways):,} valid consecutive headway intervals.")
    
    # Aggregate at route level
    route_summary = valid_headways.groupby("route_id").agg(
        total_intervals=("headway_min", "count"),
        avg_headway_min=("headway_min", "mean"),
        median_headway_min=("headway_min", "median"),
        min_headway_min=("headway_min", "min"),
        max_headway_min=("headway_min", "max"),
        std_headway_min=("headway_min", "std")
    ).reset_index()
    
    # Peak-specific headway
    peak_headways = valid_headways[valid_headways["is_morning_peak"] | valid_headways["is_evening_peak"]]
    peak_agg = peak_headways.groupby("route_id")["headway_min"].mean().reset_index()
    peak_agg.columns = ["route_id", "peak_avg_headway_min"]
    
    route_summary = route_summary.merge(peak_agg, on="route_id", how="left")
    route_summary["peak_avg_headway_min"] = route_summary["peak_avg_headway_min"].fillna(route_summary["avg_headway_min"])
    
    return valid_headways, route_summary


def build_route_performance_table(
    routes_df: pd.DataFrame,
    trips_df: pd.DataFrame,
    trip_metrics_df: pd.DataFrame,
    route_headway_df: pd.DataFrame
) -> pd.DataFrame:
    """Combine route attributes, trips, durations, distances, speed, and headways into a master route profile."""
    # Merge trips with their computed metrics
    trips_with_metrics = trips_df.merge(trip_metrics_df, on="trip_id", how="inner")
    
    # Aggregate trip metrics up to route level
    route_trip_agg = trips_with_metrics.groupby("route_id").agg(
        total_scheduled_trips=("trip_id", "count"),
        avg_trip_duration_min=("duration_min", "mean"),
        avg_route_distance_km=("total_dist_km", "mean"),
        avg_commercial_speed_kmh=("speed_kmh", "mean"),
        avg_stops_served=("stops_count", "mean")
    ).reset_index()
    
    # Merge with routes.txt metadata
    master = routes_df[["route_id", "route_long_name", "agency_id", "route_type"]].merge(
        route_trip_agg, on="route_id", how="left"
    )
    
    # Merge with headway summary
    master = master.merge(route_headway_df, on="route_id", how="left")
    
    # Round numerical columns for presentation
    master["avg_trip_duration_min"] = master["avg_trip_duration_min"].round(1)
    master["avg_route_distance_km"] = master["avg_route_distance_km"].round(2)
    master["avg_commercial_speed_kmh"] = master["avg_commercial_speed_kmh"].round(1)
    master["avg_stops_served"] = master["avg_stops_served"].round(1)
    master["avg_headway_min"] = master["avg_headway_min"].round(1)
    master["peak_avg_headway_min"] = master["peak_avg_headway_min"].round(1)
    master["min_headway_min"] = master["min_headway_min"].round(1)
    master["max_headway_min"] = master["max_headway_min"].round(1)
    
    return master
