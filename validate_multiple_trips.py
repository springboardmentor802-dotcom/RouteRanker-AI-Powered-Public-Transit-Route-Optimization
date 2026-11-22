
import pandas as pd
from difflib import SequenceMatcher
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

MAX_TRIPS = 10
MATCH_THRESHOLD = 95


def normalize_id(value):
    return str(int(float(value)))


print("Loading GTFS files...")

trips = pd.read_csv(
    DATA_DIR / "trips.txt",
    dtype=str
)

stop_times = pd.read_csv(
    DATA_DIR / "stop_times.txt",
    dtype={"trip_id": str, "stop_id": str}
)

candidates = pd.read_csv(
    REPORT_DIR / "exact_route_sequence_matches.csv"
)

# Normalize route IDs
candidates["route_a"] = candidates["route_a"].apply(normalize_id)
candidates["route_b"] = candidates["route_b"].apply(normalize_id)

trips["route_id"] = trips["route_id"].apply(normalize_id)
trips["direction_id"] = trips["direction_id"].fillna("unknown")

# Sort stops in their actual sequence
stop_times["stop_sequence"] = pd.to_numeric(
    stop_times["stop_sequence"],
    errors="coerce"
)

stop_times = stop_times.dropna(subset=["stop_sequence"])

stop_times = stop_times.sort_values(
    ["trip_id", "stop_sequence"]
)

# Create one stop sequence for each trip
trip_sequences = (
    stop_times.groupby("trip_id")["stop_id"]
    .agg(list)
    .to_dict()
)

# Connect trips with their route and direction
trip_info = trips[
    ["trip_id", "route_id", "direction_id"]
].drop_duplicates("trip_id")

route_direction_trips = {}

for row in trip_info.itertuples(index=False):
    trip_id = row.trip_id

    if trip_id not in trip_sequences:
        continue

    key = (row.route_id, row.direction_id)

    route_direction_trips.setdefault(key, []).append(
        (trip_id, trip_sequences[trip_id])
    )


def get_unique_trips(route_id, direction):
    records = route_direction_trips.get(
        (route_id, direction), []
    )

    unique = []
    seen = set()

    for trip_id, sequence in records:
        sequence_key = tuple(sequence)

        if sequence_key not in seen:
            seen.add(sequence_key)
            unique.append((trip_id, sequence))

    # Select up to MAX_TRIPS distinct patterns
    if len(unique) > MAX_TRIPS:
        indexes = [
            round(i * (len(unique) - 1) / (MAX_TRIPS - 1))
            for i in range(MAX_TRIPS)
        ]
        unique = [unique[i] for i in indexes]

    return unique


def similarity(seq_a, seq_b):
    return SequenceMatcher(
        None,
        seq_a,
        seq_b,
        autojunk=False
    ).ratio() * 100


results = []

print("Comparing multiple trips...")

for pair in candidates.itertuples(index=False):

    route_a = pair.route_a
    route_b = pair.route_b

    directions_a = sorted({
        direction
        for rid, direction in route_direction_trips
        if rid == route_a
    })

    directions_b = sorted({
        direction
        for rid, direction in route_direction_trips
        if rid == route_b
    })

    for dir_a in directions_a:
        trips_a = get_unique_trips(route_a, dir_a)

        for dir_b in directions_b:
            trips_b = get_unique_trips(route_b, dir_b)

            if not trips_a or not trips_b:
                continue

            # Best match for every trip in both directions
            scores_a = [
                max(similarity(seq_a, seq_b) for _, seq_b in trips_b)
                for _, seq_a in trips_a
            ]

            scores_b = [
                max(similarity(seq_b, seq_a) for _, seq_a in trips_a)
                for _, seq_b in trips_b
            ]

            average_score = (
                sum(scores_a) / len(scores_a)
                + sum(scores_b) / len(scores_b)
            ) / 2

            match_rate = (
                sum(s >= MATCH_THRESHOLD for s in scores_a)
                + sum(s >= MATCH_THRESHOLD for s in scores_b)
            ) / (len(scores_a) + len(scores_b)) * 100

            results.append({
                "route_a": route_a,
                "route_b": route_b,
                "direction_a": dir_a,
                "direction_b": dir_b,
                "trips_a_checked": len(trips_a),
                "trips_b_checked": len(trips_b),
                "average_best_similarity": round(average_score, 2),
                "matching_trip_percentage": round(match_rate, 2)
            })


result_df = pd.DataFrame(results)

if not result_df.empty:
    result_df = result_df.sort_values(
        ["matching_trip_percentage", "average_best_similarity"],
        ascending=False
    )

output_path = REPORT_DIR / "multiple_trip_validation.csv"

result_df.to_csv(output_path, index=False)

print("\nMultiple-trip validation completed!")
print("Route-direction comparisons:", len(result_df))
print("Output:", output_path)

if not result_df.empty:
    print("\nTop 10 results:")
    print(result_df.head(10).to_string(index=False))
else:
    print("No route-direction comparisons were generated.")
