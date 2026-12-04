"""
backend/services/gtfs_service.py
Service for parsing, validating, and auditing uploaded GTFS text files.
Enforces GTFS specification schema, column presence, null checks, and dataset summaries.
"""

from pathlib import Path
import io
import pandas as pd
import numpy as np

REQUIRED_COLUMNS = {
    "routes.txt": ["route_id", "route_type"],  # must also have route_short_name or route_long_name
    "trips.txt": ["route_id", "service_id", "trip_id"],
    "stops.txt": ["stop_id", "stop_name", "stop_lat", "stop_lon"],
    "stop_times.txt": ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"],
    "calendar.txt": ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"],
    "calendar_dates.txt": ["service_id", "date", "exception_type"],
    "agency.txt": ["agency_name", "agency_url", "agency_timezone"],
    "feed_info.txt": ["feed_publisher_name", "feed_publisher_url", "feed_lang"],
    "shapes.txt": ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"]
}

OPTIONAL_FILES = ["calendar.txt", "calendar_dates.txt", "agency.txt", "feed_info.txt", "shapes.txt"]

class GTFSService:
    def __init__(self):
        pass

    def validate_file_content(self, filename: str, content_bytes: bytes):
        """Validate an uploaded GTFS text file for schema correctness, encoding, and row counts."""
        base_name = Path(filename).name.lower()
        if base_name not in REQUIRED_COLUMNS:
            return {
                "filename": filename,
                "valid": False,
                "error": f"Unknown or unsupported GTFS file: '{filename}'. Expected one of {list(REQUIRED_COLUMNS.keys())}"
            }

        # Fast and memory-efficient parsing using BytesIO directly
        try:
            df = pd.read_csv(
                io.BytesIO(content_bytes),
                nrows=1000,
                dtype=str,
                encoding="utf-8",
                encoding_errors="replace"
            )
        except Exception:
            try:
                df = pd.read_csv(
                    io.BytesIO(content_bytes),
                    nrows=1000,
                    dtype=str,
                    encoding="latin-1"
                )
            except Exception as e:
                return {
                    "filename": filename,
                    "valid": False,
                    "error": f"CSV parse error: {str(e)}"
                }

        # Strip whitespace from columns
        actual_cols = [str(c).strip() for c in df.columns]
        df.columns = actual_cols

        # Check required columns
        expected_cols = REQUIRED_COLUMNS[base_name]
        missing_cols = [c for c in expected_cols if c not in actual_cols]

        # GTFS special rule for routes.txt: must have route_short_name OR route_long_name
        if base_name == "routes.txt":
            has_name = ("route_short_name" in actual_cols) or ("route_long_name" in actual_cols)
            if not has_name:
                missing_cols.append("route_short_name or route_long_name")

        if missing_cols:
            return {
                "filename": filename,
                "valid": False,
                "rows": max(0, content_bytes.count(b'\n') - 1),
                "columns": actual_cols,
                "missing_columns": missing_cols,
                "error": f"Missing mandatory GTFS columns: {', '.join(missing_cols)}"
            }

        # Rapid row count via fast newline counting
        total_rows = max(0, content_bytes.count(b'\n') - 1)
        if total_rows == 0 and len(df) > 0:
            total_rows = len(df)

        # Quality profiling on sampled records
        cols_to_check = [c for c in expected_cols if c in actual_cols]
        null_counts = {str(k): int(v) for k, v in df[cols_to_check].isnull().sum().to_dict().items()} if cols_to_check else {}
        duplicate_rows = int(df.duplicated().sum())

        # Clean sample records to avoid non-compliant JSON NaN/null floats
        sample_records = []
        for record in df.head(3).to_dict(orient="records"):
            clean_rec = {}
            for k, v in record.items():
                if pd.isna(v):
                    clean_rec[str(k)] = ""
                else:
                    clean_rec[str(k)] = str(v)
            sample_records.append(clean_rec)

        return {
            "filename": filename,
            "valid": True,
            "rows": total_rows,
            "columns": actual_cols,
            "missing_columns": [],
            "null_counts": null_counts,
            "duplicate_rows": duplicate_rows,
            "size_kb": round(len(content_bytes) / 1024, 2),
            "sample": sample_records
        }

    def compute_upload_batch_summary(self, validation_results: list):
        """Synthesize overall dataset validation status across uploaded files."""
        total_files = len(validation_results)
        valid_files = sum(1 for r in validation_results if r.get("valid"))
        has_errors = any(not r.get("valid") for r in validation_results)
        
        # Check core requirements
        uploaded_names = {r["filename"].lower() for r in validation_results}
        core_files = ["routes.txt", "trips.txt", "stops.txt", "stop_times.txt"]
        missing_core = [cf for cf in core_files if cf not in uploaded_names]

        status = "Ready for Ingestion" if (valid_files >= 4 and not missing_core) else "Incomplete Feed"

        dataset_metrics = {}
        for r in validation_results:
            fname = Path(r["filename"]).name.lower()
            if r.get("valid") and "rows" in r:
                dataset_metrics[fname] = r["rows"]

        return {
            "total_uploaded": total_files,
            "valid_count": valid_files,
            "has_errors": has_errors,
            "missing_core_files": missing_core,
            "status": status,
            "dataset_metrics": dataset_metrics,
            "file_details": validation_results
        }

gtfs_service = GTFSService()

