from pathlib import Path
import hashlib
import re
import math
import numpy as np
import pandas as pd

BASE = Path("dataset")
OUT = Path("processed_data/optimization/frequency_patterns")
CANDIDATE_FILE = OUT / "frequency_scenario_candidates_all_datasets.csv"

candidates = pd.read_csv(CANDIDATE_FILE, dtype=str).fillna("")
results = []
errors = []

periods = [
    (0, 300, "Early morning"),
    (300, 600, "Morning peak"),
    (600, 960, "Midday"),
    (960, 1200, "Evening peak"),
    (1200, 1440, "Late evening")
]

def parse_time(value):
    m = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d)", str(value).strip())
    if not m:
        return np.nan
    h, minute, sec = map(int, m.groups())
    return h * 3600 + minute * 60 + sec

def period_name(minute):
    for start, end, name in periods:
        if start <= minute < end:
            return name
    return ""

key_cols = [
    "route_id", "service_id", "active_days", "direction_id",
    "pattern_id", "stop_count", "time_period", "service_day_offset"
]

for i, tf in enumerate(sorted(BASE.rglob("trips.txt")), 1):
    root = tf.parent
    wanted = candidates[candidates["dataset"] == root.name].copy()

    if wanted.empty:
        print(f"[{i}/10] {root.name}: no candidates; skipped")
        continue

    print(f"[{i}/10] Simulating: {root.name}")

    try:
        trips = pd.read_csv(tf, dtype=str)
        if "direction_id" not in trips:
            trips["direction_id"] = ""

        trips = trips[["trip_id", "route_id", "service_id", "direction_id"]]

        cal_file = root / "calendar.txt"
        day_map = {}
        if cal_file.exists():
            cal = pd.read_csv(cal_file, dtype=str).fillna("")
            days = ["monday", "tuesday", "wednesday", "thursday",
                    "friday", "saturday", "sunday"]
            for _, row in cal.iterrows():
                day_map[row["service_id"]] = "".join(
                    d[0].upper() for d in days if row.get(d, "0") == "1"
                ) or "UNKNOWN"

        st = pd.read_csv(
            root / "stop_times.txt",
            usecols=["trip_id", "stop_sequence", "stop_id",
                     "departure_time", "arrival_time"],
            dtype=str, low_memory=False
        )
        st["seq"] = pd.to_numeric(st["stop_sequence"], errors="coerce")
        st = st.dropna(subset=["trip_id", "stop_id", "seq"])
        st = st.sort_values(["trip_id", "seq"], kind="mergesort")

        patterns = st.groupby("trip_id", sort=False).agg(
            stop_pattern=("stop_id", tuple),
            first_departure=("departure_time", "first"),
            first_arrival=("arrival_time", "first"),
            stop_count=("stop_id", "size")
        ).reset_index()

        patterns["pattern_id"] = patterns["stop_pattern"].map(
            lambda p: hashlib.sha1(
                "\x1f".join(map(str, p)).encode()
            ).hexdigest()[:12]
        )

        dep = patterns["first_departure"].fillna("").str.strip()
        arr = patterns["first_arrival"].fillna("").str.strip()
        patterns["departure_seconds"] = [
            parse_time(d) if parse_time(d) == parse_time(d) else parse_time(a)
            for d, a in zip(dep, arr)
        ]
        patterns = patterns.dropna(subset=["departure_seconds"])
        patterns["departure_seconds"] = patterns["departure_seconds"].astype(int)

        data = patterns.merge(trips, on="trip_id", how="inner")
        del st, patterns, trips

        data["active_days"] = data["service_id"].map(
            lambda s: day_map.get(s, "UNKNOWN")
        )
        data["service_day_offset"] = data["departure_seconds"] // 86400
        data["minute_of_day"] = (data["departure_seconds"] % 86400) // 60
        data["time_period"] = data["minute_of_day"].map(period_name)
        data["stop_count"] = data["stop_count"].astype(int)

        for col in key_cols:
            data[col] = data[col].fillna("").astype(str)
            wanted[col] = wanted[col].astype(str)

        wanted_keys = set(
            map(tuple, wanted[key_cols].itertuples(index=False, name=None))
        )

        for keys, group in data.groupby(key_cols, sort=False, dropna=False):
            keys = tuple(map(str, keys))
            if keys not in wanted_keys:
                continue

            times = np.array(sorted(group["departure_seconds"].unique()))
            n = len(times)
            baseline_gaps = np.diff(times) / 60

            for reduction in (0.10, 0.20):
                keep_n = max(1, math.ceil(n * (1 - reduction)))
                keep_idx = np.linspace(0, n - 1, keep_n).round().astype(int)
                kept_times = times[keep_idx]
                removed_times = np.setdiff1d(times, kept_times)

                gaps = np.diff(kept_times) / 60
                removed_records = int(
                    group["departure_seconds"].isin(removed_times).sum()
                )

                p90 = float(np.percentile(gaps, 90)) if len(gaps) else np.nan
                max_gap = float(np.max(gaps)) if len(gaps) else np.nan

                results.append({
                    "dataset": root.name,
                    **dict(zip(key_cols, keys)),
                    "scenario": f"{int(reduction * 100)}pct_fewer_slots",
                    "baseline_unique_departures": n,
                    "retained_unique_departures": len(kept_times),
                    "removed_unique_departures": len(removed_times),
                    "baseline_trip_records": len(group),
                    "estimated_removed_trip_records": removed_records,
                    "baseline_p90_headway_min": (
                        float(np.percentile(baseline_gaps, 90))
                        if len(baseline_gaps) else np.nan
                    ),
                    "scenario_p90_headway_min": p90,
                    "scenario_max_headway_min": max_gap,
                    "minimum_departures_pass": len(kept_times) >= 20,
                    "p90_limit_pass": not np.isnan(p90) and p90 <= 15,
                    "max_gap_limit_pass": not np.isnan(max_gap) and max_gap <= 30,
                    "exploratory_screen_pass": (
                        len(kept_times) >= 20
                        and not np.isnan(p90) and p90 <= 15
                        and not np.isnan(max_gap) and max_gap <= 30
                    )
                })

        del data
    except Exception as exc:
        errors.append({"dataset": root.name, "error": str(exc)})
        print("ERROR:", exc)

if results:
    result = pd.DataFrame(results)
    result.to_csv(OUT / "frequency_adjustment_scenario_results.csv", index=False)

    summary = result.groupby(["dataset", "scenario"]).agg(
        candidate_groups=("route_id", "size"),
        groups_passing_all_limits=("exploratory_screen_pass", "sum"),
        total_slots_removed=("removed_unique_departures", "sum"),
        estimated_trip_records_removed=("estimated_removed_trip_records", "sum"),
        mean_baseline_p90=("baseline_p90_headway_min", "mean"),
        mean_scenario_p90=("scenario_p90_headway_min", "mean"),
        worst_scenario_max_gap=("scenario_max_headway_min", "max")
    ).reset_index()

    summary.to_csv(
        OUT / "frequency_adjustment_scenario_summary.csv", index=False
    )

    print("\n========== SCENARIO SUMMARY ==========")
    print(summary.to_string(index=False))
    print("\nDetailed scenario rows:", len(result))

if errors:
    pd.DataFrame(errors).to_csv(
        OUT / "frequency_adjustment_scenario_errors.csv", index=False
    )
    print("\nERRORS:")
    print(pd.DataFrame(errors).to_string(index=False))
else:
    print("\nNo processing errors.")

print("\nOutput folder:", OUT.resolve())
