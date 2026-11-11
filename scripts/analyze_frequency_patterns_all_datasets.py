from pathlib import Path
import hashlib
import re
import pandas as pd
import numpy as np

BASE = Path("dataset")
OUT = Path("processed_data/optimization/frequency_patterns")
OUT.mkdir(parents=True, exist_ok=True)

PERIODS = [
    (0, 300, "Early morning"),
    (300, 600, "Morning peak"),
    (600, 960, "Midday"),
    (960, 1200, "Evening peak"),
    (1200, 1440, "Late evening"),
]

DAY_COLS = [
    "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "sunday"
]

def parse_gtfs_time(value):
    if pd.isna(value) or not str(value).strip():
        return np.nan
    match = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d)", str(value).strip())
    if not match:
        return np.nan
    h, m, s = map(int, match.groups())
    return h * 3600 + m * 60 + s

def active_day_map(root, used_services):
    result = {}
    cal_file = root / "calendar.txt"
    if not cal_file.exists():
        return result

    cal = pd.read_csv(cal_file, dtype=str).fillna("")
    for _, row in cal.iterrows():
        sid = row["service_id"].strip()
        if sid in used_services:
            active = "".join(
                day[0].upper() for day in DAY_COLS
                if row.get(day, "0").strip() == "1"
            )
            result[sid] = {
                "active_days": active or "UNKNOWN",
                "calendar_start": row.get("start_date", ""),
                "calendar_end": row.get("end_date", "")
            }
    return result

all_results = []
dataset_summaries = []
errors = []

trip_files = sorted(BASE.rglob("trips.txt"))

for index, trips_file in enumerate(trip_files, 1):
    root = trips_file.parent
    print(f"\n[{index}/{len(trip_files)}] Processing: {root.name}")

    try:
        trips = pd.read_csv(trips_file, dtype=str)
        required = {"trip_id", "route_id", "service_id"}
        if not required.issubset(trips.columns):
            raise ValueError(f"Missing trips columns: {required - set(trips.columns)}")

        if "direction_id" not in trips.columns:
            trips["direction_id"] = ""

        trips = trips[
            ["trip_id", "route_id", "service_id", "direction_id"]
        ].copy()

        used_services = set(trips["service_id"].dropna())
        day_info = active_day_map(root, used_services)

        stop_file = root / "stop_times.txt"
        if not stop_file.exists():
            raise FileNotFoundError("stop_times.txt not found")

        header = pd.read_csv(stop_file, nrows=0).columns.tolist()
        needed = ["trip_id", "stop_sequence", "stop_id"]
        if "departure_time" in header:
            needed.append("departure_time")
        if "arrival_time" in header:
            needed.append("arrival_time")

        st = pd.read_csv(
            stop_file, usecols=needed, dtype=str, low_memory=False
        )

        if "departure_time" not in st.columns:
            st["departure_time"] = ""
        if "arrival_time" not in st.columns:
            st["arrival_time"] = ""

        st["sequence_num"] = pd.to_numeric(
            st["stop_sequence"], errors="coerce"
        )
        st = st.dropna(subset=["trip_id", "stop_id", "sequence_num"])
        st = st.sort_values(
            ["trip_id", "sequence_num"], kind="mergesort"
        )

        # Build each trip's exact ordered stop pattern and first-stop time.
        patterns = st.groupby("trip_id", sort=False).agg(
            stop_pattern=("stop_id", tuple),
            first_departure=("departure_time", "first"),
            first_arrival=("arrival_time", "first"),
            stop_count=("stop_id", "size")
        ).reset_index()

        patterns["pattern_id"] = patterns["stop_pattern"].map(
            lambda p: hashlib.sha1(
                "\x1f".join(map(str, p)).encode("utf-8")
            ).hexdigest()[:12]
        )

        patterns["departure_used"] = patterns["first_departure"].where(
            patterns["first_departure"].astype(str).str.strip() != "",
            patterns["first_arrival"]
        )
        patterns["departure_seconds"] = patterns["departure_used"].map(
            parse_gtfs_time
        )
        patterns = patterns.dropna(subset=["departure_seconds"])

        del st

        data = patterns.merge(trips, on="trip_id", how="inner")
        del patterns, trips

        data["departure_seconds"] = data["departure_seconds"].astype(int)
        data["service_day_offset"] = data["departure_seconds"] // 86400
        data["minute_of_day"] = (
            data["departure_seconds"] % 86400
        ) // 60

        def get_period(minute):
            for start, end, label in PERIODS:
                if start <= minute < end:
                    return label
            return None

        data["time_period"] = data["minute_of_day"].map(get_period)
        data["active_days"] = data["service_id"].map(
            lambda sid: day_info.get(sid, {}).get("active_days", "UNKNOWN")
        )
        data["calendar_start"] = data["service_id"].map(
            lambda sid: day_info.get(sid, {}).get("calendar_start", "")
        )
        data["calendar_end"] = data["service_id"].map(
            lambda sid: day_info.get(sid, {}).get("calendar_end", "")
        )

        group_cols = [
            "route_id", "service_id", "active_days", "direction_id",
            "pattern_id", "stop_count", "time_period", "service_day_offset"
        ]

        rows = []
        for keys, group in data.groupby(group_cols, dropna=False, sort=False):
            times = sorted(group["departure_seconds"].unique())
            gaps = np.diff(times) / 60.0

            unique_count = len(times)
            trip_records = len(group)
            p90 = float(np.percentile(gaps, 90)) if len(gaps) else np.nan
            max_gap = float(np.max(gaps)) if len(gaps) else np.nan
            median_gap = float(np.median(gaps)) if len(gaps) else np.nan

            row = dict(zip(group_cols, keys))
            row.update({
                "trip_records": trip_records,
                "unique_departures": unique_count,
                "duplicate_departure_records": trip_records - unique_count,
                "median_headway_min": median_gap,
                "p90_headway_min": p90,
                "max_headway_min": max_gap,
                "candidate_flag": (
                    unique_count >= 20
                    and not np.isnan(p90) and p90 <= 15
                    and not np.isnan(max_gap) and max_gap <= 30
                )
            })
            rows.append(row)

        result = pd.DataFrame(rows)
        result.insert(0, "dataset", root.name)

        slug = re.sub(r"[^A-Za-z0-9]+", "_", root.name).strip("_").lower()
        result.to_csv(OUT / f"{slug}_headway_by_pattern_period.csv", index=False)
        all_results.append(result)

        dataset_summaries.append({
            "dataset": root.name,
            "trips_in_gtfs": len(data),
            "pattern_period_groups": len(result),
            "groups_with_20plus_departures": int(
                (result["unique_departures"] >= 20).sum()
            ),
            "exploratory_candidates": int(result["candidate_flag"].sum()),
            "duplicate_departure_records": int(
                result["duplicate_departure_records"].sum()
            ),
            "services_with_calendar": len(day_info),
            "services_used": len(used_services)
        })

        print("Trips with usable first-stop time:", len(data))
        print("Pattern-period groups:", len(result))
        print("Exploratory candidates:", int(result["candidate_flag"].sum()))

        del data, result

    except Exception as exc:
        errors.append({"dataset": root.name, "error": str(exc)})
        print("ERROR:", exc)

if all_results:
    combined = pd.concat(all_results, ignore_index=True)
    combined.to_csv(
        OUT / "frequency_patterns_all_datasets.csv", index=False
    )

    candidates = combined[combined["candidate_flag"]].copy()
    candidates.to_csv(
        OUT / "frequency_scenario_candidates_all_datasets.csv", index=False
    )

    summary = pd.DataFrame(dataset_summaries)
    summary.to_csv(
        OUT / "frequency_pattern_dataset_summary.csv", index=False
    )

    print("\n========== ALL-DATASET FREQUENCY SUMMARY ==========")
    print(summary.to_string(index=False))
    print("\nTotal pattern-period groups:", len(combined))
    print("Total exploratory candidates:", len(candidates))

if errors:
    pd.DataFrame(errors).to_csv(OUT / "frequency_analysis_errors.csv", index=False)
    print("\nDATASETS WITH ERRORS:")
    print(pd.DataFrame(errors).to_string(index=False))
else:
    print("\nNo dataset processing errors.")

print("\nOutput folder:", OUT.resolve())
