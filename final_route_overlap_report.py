
import pandas as pd
from pathlib import Path

# -------------------------------------------------
# 1. File paths
# -------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent

DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

EXACT_FILE = REPORT_DIR / "exact_matches_with_route_details.csv"
MULTIPLE_FILE = REPORT_DIR / "multiple_trip_validation.csv"
PROFILE_FILE = DATA_DIR / "route_profile.csv"
TRIPS_FILE = DATA_DIR / "trips.txt"
STOP_TIMES_FILE = DATA_DIR / "stop_times.txt"


def normalize_id(value):
    return str(int(float(value)))


print("Loading RouteRanker data...")

# -------------------------------------------------
# 2. Load existing analysis results
# -------------------------------------------------

exact = pd.read_csv(EXACT_FILE, dtype={"route_a": str, "route_b": str})
multiple = pd.read_csv(MULTIPLE_FILE)
profile = pd.read_csv(PROFILE_FILE, dtype={"route_id": str})

exact["route_a"] = exact["route_a"].apply(normalize_id)
exact["route_b"] = exact["route_b"].apply(normalize_id)

multiple["route_a"] = multiple["route_a"].apply(normalize_id)
multiple["route_b"] = multiple["route_b"].apply(normalize_id)

profile["route_id"] = profile["route_id"].apply(normalize_id)

# -------------------------------------------------
# 3. Aggregate multiple-trip validation
#    Compare matching directions only
# -------------------------------------------------

same_direction = multiple[
    multiple["direction_a"] == multiple["direction_b"]
].copy()

multiple_summary = (
    same_direction.groupby(["route_a", "route_b"])
    .agg(
        directions_compared=("direction_a", "nunique"),
        average_multi_trip_similarity=(
            "average_best_similarity", "mean"
        ),
        average_matching_trip_percentage=(
            "matching_trip_percentage", "mean"
        ),
        max_unique_patterns_a=("trips_a_checked", "max"),
        max_unique_patterns_b=("trips_b_checked", "max")
    )
    .reset_index()
)

# -------------------------------------------------
# 4. Calculate first and last departure times
# -------------------------------------------------

print("Calculating departure time ranges...")

trips = pd.read_csv(TRIPS_FILE, dtype=str)

stop_times = pd.read_csv(
    STOP_TIMES_FILE,
    dtype={"trip_id": str, "stop_id": str}
)

stop_times["stop_sequence"] = pd.to_numeric(
    stop_times["stop_sequence"],
    errors="coerce"
)

stop_times = stop_times.dropna(subset=["stop_sequence"])

# Find the first stop of every trip
first_stops = (
    stop_times.sort_values("stop_sequence")
    .groupby("trip_id")
    .first()
    .reset_index()
)

trip_departures = trips.merge(
    first_stops[["trip_id", "departure_time"]],
    on="trip_id",
    how="left"
)

trip_departures["route_id"] = (
    trip_departures["route_id"].apply(normalize_id)
)

trip_departures["direction_id"] = (
    trip_departures["direction_id"].fillna("unknown")
)

# Summarize schedule by route and direction
timing = (
    trip_departures.groupby(["route_id", "direction_id"])
    .agg(
        first_departure=("departure_time", "min"),
        last_departure=("departure_time", "max"),
        timing_trip_count=("trip_id", "nunique")
    )
    .reset_index()
)


def make_timing_summary(route_id):
    rows = timing[timing["route_id"] == route_id]

    if rows.empty:
        return "Timing unavailable"

    parts = []

    for row in rows.itertuples(index=False):
        parts.append(
            f"Direction {row.direction_id}: "
            f"{row.first_departure} - {row.last_departure}"
        )

    return "; ".join(parts)


# -------------------------------------------------
# 5. Prepare final route pair report
# -------------------------------------------------

print("Preparing final report...")

report = exact.copy()
# Remove previously merged route details to avoid duplicate columns
columns_to_remove = [
    "route_a_name",
    "route_b_name",
    "route_a_short_name",
    "route_b_short_name",
    "route_a_trip_count",
    "route_b_trip_count",
    "route_a_number",
    "route_b_number",
    "route_a_scheduled_trips",
    "route_b_scheduled_trips"
]

report = report.drop(
    columns=columns_to_remove,
    errors="ignore"
)

# Add multiple-trip comparison results
report = report.merge(
    multiple_summary,
    on=["route_a", "route_b"],
    how="left"
)

# Add route A details
route_a_profile = profile[
    ["route_id", "route_long_name", "route_short_name", "trip_count"]
].rename(
    columns={
        "route_id": "route_a",
        "route_long_name": "route_a_name",
        "route_short_name": "route_a_number",
        "trip_count": "route_a_scheduled_trips"
    }
)

report = report.merge(
    route_a_profile,
    on="route_a",
    how="left"
)

# Add route B details
route_b_profile = profile[
    ["route_id", "route_long_name", "route_short_name", "trip_count"]
].rename(
    columns={
        "route_id": "route_b",
        "route_long_name": "route_b_name",
        "route_short_name": "route_b_number",
        "trip_count": "route_b_scheduled_trips"
    }
)

report = report.merge(
    route_b_profile,
    on="route_b",
    how="left"
)

# Add departure timing information
report["route_a_departure_windows"] = report["route_a"].apply(
    make_timing_summary
)

report["route_b_departure_windows"] = report["route_b"].apply(
    make_timing_summary
)

# -------------------------------------------------
# 6. Classification
# -------------------------------------------------

def classify_route(row):

    similarity = row.get("best_sequence_similarity", 0)
    matching = row.get("average_matching_trip_percentage", 0)

    if pd.isna(similarity):
        similarity = 0

    if pd.isna(matching):
        matching = 0

    if similarity >= 95 and matching >= 80:
        return "High-priority overlap candidate - manual review"

    elif similarity >= 75 or matching >= 60:
        return "Potential route variant - further review"

    else:
        return "Low-confidence overlap candidate"


report["overlap_classification"] = report.apply(
    classify_route,
    axis=1
)

report["recommendation"] = (
    "Review stop sequences, timings, service details and route operations. "
    "Do not merge automatically."
)

# -------------------------------------------------
# 7. Select final columns
# -------------------------------------------------

final_columns = [
    "route_a",
    "route_b",
    "route_a_name",
    "route_b_name",
    "route_a_number",
    "route_b_number",
    "shared_stops",
    "overlap_percentage",
    "forward_sequence_similarity",
    "reverse_sequence_similarity",
    "best_sequence_similarity",
    "directions_compared",
    "average_multi_trip_similarity",
    "average_matching_trip_percentage",
    "max_unique_patterns_a",
    "max_unique_patterns_b",
    "route_a_scheduled_trips",
    "route_b_scheduled_trips",
    "route_a_departure_windows",
    "route_b_departure_windows",
    "overlap_classification",
    "recommendation"
]

final_columns = [
    column for column in final_columns
    if column in report.columns
]

report = report[final_columns]

report = report.sort_values(
    "overlap_percentage",
    ascending=False
)

# -------------------------------------------------
# 8. Save CSV report
# -------------------------------------------------

csv_path = REPORT_DIR / "final_route_overlap_report.csv"

report.to_csv(csv_path, index=False)

# -------------------------------------------------
# 9. Save readable text summary
# -------------------------------------------------

txt_path = REPORT_DIR / "final_route_overlap_summary.txt"

with open(txt_path, "w", encoding="utf-8") as file:

    file.write("ROUTERANKER - FINAL ROUTE OVERLAP ANALYSIS\n")
    file.write("=" * 55 + "\n\n")

    file.write(f"Total candidate route pairs: {len(report)}\n\n")

    file.write(
        "IMPORTANT DATA LIMITATION:\n"
        "This analysis uses scheduled GTFS trips and stop sequences. "
        "It does not contain passenger counts or actual overcrowding data.\n\n"
    )

    file.write(
        "The results identify potential overlapping route variants. "
        "They do not confirm duplicate routes.\n\n"
    )

    for index, row in report.iterrows():

        file.write("-" * 55 + "\n")

        file.write(
            f"Route pair: {row['route_a']} - {row['route_b']}\n"
        )

        file.write(
            f"Route A: {row['route_a_name']} "
            f"({row['route_a_number']})\n"
        )

        file.write(
            f"Route B: {row['route_b_name']} "
            f"({row['route_b_number']})\n"
        )

        file.write(
            f"Shared stops: {row['shared_stops']}\n"
        )

        file.write(
            f"Stop overlap: {row['overlap_percentage']}%\n"
        )

        file.write(
            f"Best sequence similarity: "
            f"{row['best_sequence_similarity']}%\n"
        )

        file.write(
            f"Average multiple-trip similarity: "
            f"{row.get('average_multi_trip_similarity', 'N/A')}%\n"
        )

        file.write(
            f"Route A scheduled trips: "
            f"{row['route_a_scheduled_trips']}\n"
        )

        file.write(
            f"Route B scheduled trips: "
            f"{row['route_b_scheduled_trips']}\n"
        )

        file.write(
            f"Route A departure windows: "
            f"{row['route_a_departure_windows']}\n"
        )

        file.write(
            f"Route B departure windows: "
            f"{row['route_b_departure_windows']}\n"
        )

        file.write(
            f"Classification: {row['overlap_classification']}\n"
        )

        file.write(
            f"Recommendation: {row['recommendation']}\n"
        )

        file.write("\n")

print("\nFinal route overlap report generated successfully!")

print("CSV report:", csv_path)
print("Text summary:", txt_path)

print("\nTotal candidate pairs:", len(report))

print("\nClassification summary:")
print(report["overlap_classification"].value_counts().to_string())

print("\nTop 10 route pairs:")
print(report.head(10).to_string(index=False))
