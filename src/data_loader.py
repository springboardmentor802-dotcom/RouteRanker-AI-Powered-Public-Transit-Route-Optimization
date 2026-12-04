"""
data_loader.py
Module for loading and validating GTFS dataset files for RouteRanker.
"""

from pathlib import Path
from typing import Dict, Optional
import pandas as pd


# Explicit data type mappings for GTFS files to prevent precision loss or type inference bugs
GTFS_DTYPES = {
    "routes.txt": {
        "route_id": str,
        "route_long_name": str,
        "agency_id": str,
        "route_type": str,
    },
    "trips.txt": {
        "route_id": str,
        "trip_id": str,
        "service_id": str,
        "direction_id": str,
        "trip_short_name": str,
    },
    "stop_times.txt": {
        "trip_id": str,
        "stop_sequence": "int64",
        "stop_id": str,
        "departure_time": str,
        "arrival_time": str,
        "timepoint": str,
    },
    "stops.txt": {
        "stop_id": str,
        "stop_name": str,
        "zone_id": str,
        "stop_lat": "float64",
        "stop_lon": "float64",
        "stop_desc": str,
    },
    "calendar.txt": {
        "service_id": str,
        "start_date": str,
        "end_date": str,
        "monday": "int64",
        "tuesday": "int64",
        "wednesday": "int64",
        "thursday": "int64",
        "friday": "int64",
        "saturday": "int64",
        "sunday": "int64",
    },
    "agency.txt": {
        "agency_id": str,
        "agency_name": str,
        "agency_url": str,
        "agency_timezone": str,
        "agency_lang": str,
    },
    "feed_info.txt": {
        "feed_publisher_name": str,
        "feed_publisher_url": str,
        "feed_contact_email": str,
        "feed_contact_url": str,
        "feed_lang": str,
        "feed_start_date": str,
        "feed_end_date": str,
        "feed_version": str,
    },
}

CORE_GTFS_FILES = [
    "routes.txt",
    "trips.txt",
    "stop_times.txt",
    "stops.txt",
    "calendar.txt",
]

AUXILIARY_GTFS_FILES = [
    "agency.txt",
    "feed_info.txt",
]


def check_dataset_availability(data_dir: str = "data/raw") -> Dict[str, bool]:
    """Check availability of each GTFS file in the directory.
    
    Args:
        data_dir: Path to raw GTFS files.
        
    Returns:
        Dict mapping filename to boolean existence flag.
    """
    path = Path(data_dir)
    status = {}
    for filename in CORE_GTFS_FILES + AUXILIARY_GTFS_FILES:
        status[filename] = (path / filename).exists()
    return status


def load_gtfs_file(filename: str, data_dir: str = "data/raw") -> Optional[pd.DataFrame]:
    """Load a single GTFS text file into a Pandas DataFrame with typed columns.
    
    Args:
        filename: Name of the GTFS file (e.g. 'routes.txt').
        data_dir: Directory where the file resides.
        
    Returns:
        pd.DataFrame or None if file doesn't exist.
    """
    filepath = Path(data_dir) / filename
    if not filepath.exists():
        return None
    
    dtypes = GTFS_DTYPES.get(filename, None)
    df = pd.read_csv(filepath, dtype=dtypes, low_memory=False)
    # Strip whitespace from string columns to ensure clean joins
    for col in df.select_dtypes(include=["object"]).columns:
        df[col] = df[col].astype(str).str.strip()
    return df


def load_gtfs_dataset(data_dir: str = "data/raw") -> Dict[str, pd.DataFrame]:
    """Load all available GTFS files into a dictionary of DataFrames.
    
    Args:
        data_dir: Path to directory containing raw GTFS files.
        
    Returns:
        Dictionary mapping table name (e.g. 'routes') to DataFrame.
    """
    dataset = {}
    path = Path(data_dir)
    
    all_files = CORE_GTFS_FILES + AUXILIARY_GTFS_FILES
    for filename in all_files:
        table_key = filename.replace(".txt", "")
        df = load_gtfs_file(filename, data_dir=str(path))
        if df is not None:
            dataset[table_key] = df
            print(f"[LOADED] {filename:15s} -> {len(df):,} rows, {len(df.columns)} columns")
        else:
            print(f"[MISSING] {filename:15s}")
            
    return dataset
