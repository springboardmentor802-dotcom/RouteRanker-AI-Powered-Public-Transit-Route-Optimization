"""
inspector.py
Module for GTFS dataset quality inspection, data profiling, and relational integrity verification.
"""

from typing import Dict, Any, List
import pandas as pd
import numpy as np


def inspect_dataframe(df: pd.DataFrame, table_name: str) -> Dict[str, Any]:
    """Perform comprehensive data profiling on a single GTFS table.
    
    Args:
        df: Pandas DataFrame of the GTFS table.
        table_name: Identifier for the table (e.g. 'routes.txt').
        
    Returns:
        Dictionary containing profiling metrics.
    """
    row_count = len(df)
    col_count = len(df.columns)
    duplicate_count = int(df.duplicated().sum())
    duplicate_pct = round((duplicate_count / row_count * 100), 2) if row_count > 0 else 0.0
    mem_usage_mb = round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2)
    
    columns_info = []
    for col in df.columns:
        col_series = df[col]
        # Treat both pandas NaN and whitespace-only/empty strings as missing
        is_null_mask = col_series.isna() | (col_series.astype(str).str.strip().isin(["", "nan", "None"]))
        missing_count = int(is_null_mask.sum())
        missing_pct = round((missing_count / row_count * 100), 2) if row_count > 0 else 0.0
        unique_count = int(col_series.nunique(dropna=True))
        
        # Sample values
        sample_vals = col_series.dropna().unique()[:3].tolist()
        
        columns_info.append({
            "column_name": col,
            "data_type": str(col_series.dtype),
            "missing_count": missing_count,
            "missing_pct": missing_pct,
            "unique_count": unique_count,
            "sample_values": sample_vals
        })
        
    return {
        "table_name": table_name,
        "row_count": row_count,
        "column_count": col_count,
        "duplicate_rows": duplicate_count,
        "duplicate_pct": duplicate_pct,
        "memory_usage_mb": mem_usage_mb,
        "columns": columns_info
    }


def inspect_all_tables(dataset: Dict[str, pd.DataFrame]) -> Dict[str, Dict[str, Any]]:
    """Run inspection across all loaded GTFS tables.
    
    Args:
        dataset: Dictionary of {table_name: DataFrame}.
        
    Returns:
        Dictionary of {table_name: inspection_dict}.
    """
    reports = {}
    for name, df in dataset.items():
        reports[name] = inspect_dataframe(df, f"{name}.txt")
    return reports


def build_inspection_summary_table(inspections: Dict[str, Dict[str, Any]]) -> pd.DataFrame:
    """Flatten table inspection results into a structured Pandas DataFrame.
    
    Args:
        inspections: Result of inspect_all_tables.
        
    Returns:
        pd.DataFrame summarizing all tables.
    """
    rows = []
    for name, info in inspections.items():
        total_missing = sum(col["missing_count"] for col in info["columns"])
        rows.append({
            "Table Name": info["table_name"],
            "Row Count": info["row_count"],
            "Column Count": info["column_count"],
            "Duplicate Rows": info["duplicate_rows"],
            "Duplicate (%)": info["duplicate_pct"],
            "Total Missing Cells": total_missing,
            "Memory (MB)": info["memory_usage_mb"],
            "Columns List": ", ".join(col["column_name"] for col in info["columns"])
        })
    return pd.DataFrame(rows)


def verify_relational_integrity(dataset: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """Verify primary key / foreign key relationships across the GTFS dataset.
    
    GTFS Relational Architecture:
      agency.txt (agency_id)   <-- routes.txt (agency_id)
      routes.txt (route_id)    <-- trips.txt (route_id)
      calendar.txt (service_id)<-- trips.txt (service_id)
      trips.txt (trip_id)      <-- stop_times.txt (trip_id)
      stops.txt (stop_id)      <-- stop_times.txt (stop_id)
    
    Args:
        dataset: Dictionary of DataFrames.
        
    Returns:
        Dictionary summarizing relational consistency.
    """
    checks = {}
    
    # 1. routes -> trips
    if "routes" in dataset and "trips" in dataset:
        route_ids_routes = set(dataset["routes"]["route_id"])
        route_ids_trips = set(dataset["trips"]["route_id"])
        orphan_trips_routes = route_ids_trips - route_ids_routes
        routes_without_trips = route_ids_routes - route_ids_trips
        checks["routes_to_trips"] = {
            "relation": "trips.route_id -> routes.route_id",
            "is_valid": len(orphan_trips_routes) == 0,
            "orphan_trip_route_ids": len(orphan_trips_routes),
            "unserviced_route_ids": len(routes_without_trips),
            "description": "Every trip corresponds to an existing defined route."
        }

    # 2. trips -> stop_times
    if "trips" in dataset and "stop_times" in dataset:
        trip_ids_trips = set(dataset["trips"]["trip_id"])
        trip_ids_st = set(dataset["stop_times"]["trip_id"])
        orphan_st_trips = trip_ids_st - trip_ids_trips
        trips_without_st = trip_ids_trips - trip_ids_st
        checks["trips_to_stop_times"] = {
            "relation": "stop_times.trip_id -> trips.trip_id",
            "is_valid": len(orphan_st_trips) == 0,
            "orphan_stop_times_trip_ids": len(orphan_st_trips),
            "trips_without_stop_times": len(trips_without_st),
            "description": "Every stop-time event references a valid scheduled trip."
        }

    # 3. stops -> stop_times
    if "stops" in dataset and "stop_times" in dataset:
        stop_ids_stops = set(dataset["stops"]["stop_id"])
        stop_ids_st = set(dataset["stop_times"]["stop_id"])
        orphan_st_stops = stop_ids_st - stop_ids_stops
        stops_without_st = stop_ids_stops - stop_ids_st
        checks["stops_to_stop_times"] = {
            "relation": "stop_times.stop_id -> stops.stop_id",
            "is_valid": len(orphan_st_stops) == 0,
            "orphan_stop_ids_in_times": len(orphan_st_stops),
            "stops_never_visited": len(stops_without_st),
            "description": "Every scheduled arrival/departure references a physical bus stop."
        }

    # 4. calendar -> trips
    if "calendar" in dataset and "trips" in dataset:
        calendar_services = set(dataset["calendar"]["service_id"])
        trips_services = set(dataset["trips"]["service_id"])
        orphan_service_ids = trips_services - calendar_services
        checks["calendar_to_trips"] = {
            "relation": "trips.service_id -> calendar.service_id",
            "is_valid": len(orphan_service_ids) == 0,
            "orphan_service_ids": len(orphan_service_ids),
            "description": "Every trip references an active service schedule."
        }
        
    # 5. agency -> routes
    if "agency" in dataset and "routes" in dataset:
        agency_ids = set(dataset["agency"]["agency_id"])
        route_agencies = set(dataset["routes"]["agency_id"])
        orphan_agency_ids = route_agencies - agency_ids
        checks["agency_to_routes"] = {
            "relation": "routes.agency_id -> agency.agency_id",
            "is_valid": len(orphan_agency_ids) == 0,
            "orphan_agency_ids": len(orphan_agency_ids),
            "description": "Every route is operated by an authorized transit agency."
        }
        
    return checks


def compute_transit_network_metrics(dataset: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """Calculate key transit network operational metrics from the GTFS tables without fabrication.
    
    Args:
        dataset: Dictionary of GTFS DataFrames.
        
    Returns:
        Dictionary of calculated transit network characteristics.
    """
    metrics = {}
    
    if "routes" in dataset:
        metrics["total_routes"] = int(len(dataset["routes"]))
        
    if "trips" in dataset:
        trips_df = dataset["trips"]
        metrics["total_trips"] = int(len(trips_df))
        trips_per_route = trips_df.groupby("route_id").size()
        metrics["trips_per_route"] = {
            "min": int(trips_per_route.min()),
            "median": float(trips_per_route.median()),
            "mean": round(float(trips_per_route.mean()), 2),
            "max": int(trips_per_route.max())
        }
        direction_dist = trips_df["direction_id"].value_counts().to_dict()
        metrics["trips_by_direction"] = {str(k): int(v) for k, v in direction_dist.items()}
        
    if "stops" in dataset:
        stops_df = dataset["stops"]
        metrics["total_stops"] = int(len(stops_df))
        metrics["geographic_bounds"] = {
            "lat_min": round(float(stops_df["stop_lat"].min()), 5),
            "lat_max": round(float(stops_df["stop_lat"].max()), 5),
            "lon_min": round(float(stops_df["stop_lon"].min()), 5),
            "lon_max": round(float(stops_df["stop_lon"].max()), 5),
        }
        
    if "stop_times" in dataset:
        st_df = dataset["stop_times"]
        metrics["total_scheduled_stop_events"] = int(len(st_df))
        stops_per_trip = st_df.groupby("trip_id").size()
        metrics["stops_per_trip"] = {
            "min": int(stops_per_trip.min()),
            "median": float(stops_per_trip.median()),
            "mean": round(float(stops_per_trip.mean()), 2),
            "max": int(stops_per_trip.max())
        }
        visits_per_stop = st_df.groupby("stop_id").size()
        metrics["visits_per_stop"] = {
            "min": int(visits_per_stop.min()),
            "median": float(visits_per_stop.median()),
            "mean": round(float(visits_per_stop.mean()), 2),
            "max": int(visits_per_stop.max())
        }
        
    return metrics
