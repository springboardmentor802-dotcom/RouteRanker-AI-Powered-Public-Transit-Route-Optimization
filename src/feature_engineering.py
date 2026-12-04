"""
feature_engineering.py
Module for creating route-level operational, temporal, and spatial features for RouteRanker.
Encodes categorical identifiers and derives ML-ready engineering features.
Covers Week 4 Task 8.
"""

from typing import Dict, Any, Tuple
import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder

from src.schedule_analyzer import calculate_haversine_distance, time_to_minutes


def engineer_route_features(cleaned_dataset: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Derive rich operational, temporal, and spatial features for each bus route.
    
    Features Engineered:
      - route_id: String identifier (preserved for business tracking)
      - route_long_name: Clean route description string
      - route_id_encoded: Categorical integer encoding (safe for tree-based models)
      - total_trips: Total scheduled trips in feed
      - total_unique_stops: Distinct physical bus stops served by the route
      - average_stops_per_trip: Mean stops served along an individual trip
      - first_departure_hour: Earliest diurnal departure hour (0-23)
      - last_departure_hour: Latest diurnal departure hour (0-23)
      - operating_span_hours: Operating span from first to last scheduled departure
      - scheduled_service_frequency: Trips per operating span hour
      - morning_service_count: Trips departing during Morning Peak (07:00–10:59)
      - afternoon_service_count: Trips departing during Midday (11:00–15:59)
      - evening_service_count: Trips departing during Evening Peak (16:00–19:59)
      - night_service_count: Trips departing during Night / Off-hours (20:00–06:59)
      - peak_service_ratio: Fraction of daily service concentrated in peak periods
      - route_coverage_km: Geographic bounding box diagonal of all stops served (km)
      - direction_balance_ratio: Balance between Direction 0 and Direction 1 trips (0.0 to 1.0)
    """
    routes = cleaned_dataset["routes"]
    trips = cleaned_dataset["trips"]
    stops = cleaned_dataset["stops"]
    stop_times = cleaned_dataset["stop_times"]
    
    print("[FEATURE ENGINEERING] Computing route-level operational features...")
    
    # 1. Trip origin departures with timestamps
    st_sorted = stop_times.sort_values(by=["trip_id", "stop_sequence"])
    origin_departures = st_sorted.groupby("trip_id").first().reset_index()
    
    origin_departures["origin_dep_min"] = time_to_minutes(origin_departures["departure_time"])
    origin_departures["diurnal_hour"] = (origin_departures["origin_dep_min"] / 60.0).astype(int) % 24
    
    # Merge route_id and direction_id
    trips_dep = trips[["trip_id", "route_id", "direction_id"]].merge(
        origin_departures[["trip_id", "origin_dep_min", "diurnal_hour"]], on="trip_id", how="inner"
    )
    
    # 2. Vectorized temporal departures aggregation per route
    print("[FEATURE ENGINEERING] Aggregating temporal metrics across routes (vectorized)...")
    trips_dep["is_morn"] = ((trips_dep["diurnal_hour"] >= 7) & (trips_dep["diurnal_hour"] <= 10)).astype(int)
    trips_dep["is_aft"] = ((trips_dep["diurnal_hour"] >= 11) & (trips_dep["diurnal_hour"] <= 15)).astype(int)
    trips_dep["is_eve"] = ((trips_dep["diurnal_hour"] >= 16) & (trips_dep["diurnal_hour"] <= 19)).astype(int)
    trips_dep["is_dir0"] = (trips_dep["direction_id"].astype(str) == "0").astype(int)
    trips_dep["is_dir1"] = (trips_dep["direction_id"].astype(str) == "1").astype(int)
    
    route_temporal = trips_dep.groupby("route_id").agg(
        total_trips=("trip_id", "count"),
        first_departure_hour=("diurnal_hour", "min"),
        last_departure_hour=("diurnal_hour", "max"),
        morning_service_count=("is_morn", "sum"),
        afternoon_service_count=("is_aft", "sum"),
        evening_service_count=("is_eve", "sum"),
        dir0=("is_dir0", "sum"),
        dir1=("is_dir1", "sum")
    ).reset_index()
    
    route_temporal["operating_span_hours"] = np.maximum(
        1.0, (route_temporal["last_departure_hour"] - route_temporal["first_departure_hour"] + 1.0).astype(float)
    )
    route_temporal["scheduled_service_frequency"] = (
        route_temporal["total_trips"] / route_temporal["operating_span_hours"]
    ).round(2)
    route_temporal["night_service_count"] = (
        route_temporal["total_trips"] - (
            route_temporal["morning_service_count"] +
            route_temporal["afternoon_service_count"] +
            route_temporal["evening_service_count"]
        )
    )
    route_temporal["peak_service_ratio"] = (
        (route_temporal["morning_service_count"] + route_temporal["evening_service_count"]) /
        np.maximum(1, route_temporal["total_trips"])
    ).round(4)
    
    min_dir = np.minimum(route_temporal["dir0"], route_temporal["dir1"])
    max_dir = np.maximum(1, np.maximum(route_temporal["dir0"], route_temporal["dir1"]))
    route_temporal["direction_balance_ratio"] = np.where(
        (route_temporal["dir0"] + route_temporal["dir1"]) > 0,
        np.round(min_dir / max_dir, 4),
        0.0
    )
    route_temporal.drop(columns=["dir0", "dir1"], inplace=True)
    
    # 3. Vectorized spatial and stop coverage per route
    print("[FEATURE ENGINEERING] Calculating spatial coverage and stops per route (vectorized)...")
    merged_stops = trips[["trip_id", "route_id"]].merge(
        stop_times[["trip_id", "stop_id", "stop_sequence"]], on="trip_id", how="inner"
    ).merge(
        stops[["stop_id", "stop_lat", "stop_lon"]], on="stop_id", how="inner"
    )
    
    route_spatial = merged_stops.groupby("route_id").agg(
        total_unique_stops=("stop_id", "nunique"),
        lat_min=("stop_lat", "min"),
        lat_max=("stop_lat", "max"),
        lon_min=("stop_lon", "min"),
        lon_max=("stop_lon", "max")
    ).reset_index()
    
    coverage = calculate_haversine_distance(
        route_spatial["lat_min"].values, route_spatial["lon_min"].values,
        route_spatial["lat_max"].values, route_spatial["lon_max"].values
    )
    route_spatial["route_coverage_km"] = np.round(coverage, 2)
    route_spatial.drop(columns=["lat_min", "lat_max", "lon_min", "lon_max"], inplace=True)
    
    # Average stops per trip
    spt = stop_times.groupby("trip_id").size().reset_index(name="trip_stops")
    spt_route = spt.merge(trips[["trip_id", "route_id"]], on="trip_id", how="inner")
    avg_spt = spt_route.groupby("route_id")["trip_stops"].mean().reset_index(name="average_stops_per_trip")
    avg_spt["average_stops_per_trip"] = avg_spt["average_stops_per_trip"].round(2)
    
    # 4. Assemble final feature DataFrame
    print("[FEATURE ENGINEERING] Assembling and encoding final feature table...")
    df_features = routes[["route_id", "route_long_name"]].copy()
    df_features = df_features.merge(route_temporal, on="route_id", how="left")
    df_features = df_features.merge(route_spatial, on="route_id", how="left")
    df_features = df_features.merge(avg_spt, on="route_id", how="left")
    
    # Fill any isolated routes with 0
    numeric_cols = [
        "total_trips", "first_departure_hour", "last_departure_hour",
        "operating_span_hours", "scheduled_service_frequency", "morning_service_count",
        "afternoon_service_count", "evening_service_count", "night_service_count",
        "peak_service_ratio", "direction_balance_ratio", "total_unique_stops",
        "route_coverage_km", "average_stops_per_trip"
    ]
    for col in numeric_cols:
        df_features[col] = df_features[col].fillna(0.0)
        
    # Integer casting
    int_cols = [
        "total_trips", "first_departure_hour", "last_departure_hour",
        "morning_service_count", "afternoon_service_count", "evening_service_count",
        "night_service_count", "total_unique_stops"
    ]
    for col in int_cols:
        df_features[col] = df_features[col].astype(int)
        
    # Categorical Encoding for route_id
    le = LabelEncoder()
    df_features["route_id_encoded"] = le.fit_transform(df_features["route_id"])
    
    print(f"[FEATURE ENGINEERING] Created feature matrix for {len(df_features):,} routes with {len(df_features.columns)} attributes.")
    return df_features
