
import pandas as pd
from pathlib import Path
from difflib import SequenceMatcher

PROJECT_DIR = Path(__file__).resolve().parent
RAW_DIR = PROJECT_DIR / "data" / "processed"
REPORT_DIR = PROJECT_DIR / "reports"

# Load GTFS files
trips = pd.read_csv(
    RAW_DIR / "trips.txt",
    dtype=str
)

stop_times = pd.read_csv(
    RAW_DIR / "stop_times.txt",
    dtype=str
)

overlaps = pd.read_csv(
    REPORT_DIR / "overlapping_routes.csv"
)

# Convert route IDs into consistent string format
overlaps["route_a"] = pd.to_numeric(
    overlaps["route_a"], errors="coerce"
)

overlaps["route_b"] = pd.to_numeric(
    overlaps["route_b"], errors="coerce"
)

overlaps = overlaps.dropna(subset=["route_a", "route_b"])

overlaps["route_a"] = overlaps["route_a"].astype(int).astype(str)
overlaps["route_b"] = overlaps["route_b"].astype(int).astype(str)

# Clean route and trip IDs
trips = trips.dropna(subset=["route_id", "trip_id"])

# Sort stops in correct sequence
stop_times["stop_sequence"] = pd.to_numeric(
    stop_times["stop_sequence"],
    errors="coerce"
)

stop_times = stop_times.dropna(
    subset=["trip_id", "stop_id", "stop_sequence"]
)

stop_times = stop_times.sort_values(
    ["trip_id", "stop_sequence"]
)
print("\n--- DEBUG INFORMATION ---")

print("Trips shape:", trips.shape)
print("Stop times shape:", stop_times.shape)
print("Overlaps shape:", overlaps.shape)

print("\nTrips route IDs:")
print(trips["route_id"].head(10).tolist())

print("\nOverlap route IDs:")
print(overlaps[["route_a", "route_b"]].head(5))

trip_route_ids = set(trips["route_id"].astype(str))

overlap_route_ids = (
    set(overlaps["route_a"].astype(str))
    | set(overlaps["route_b"].astype(str))
)

print("\nMatching route IDs:",
      len(trip_route_ids.intersection(overlap_route_ids)))

print("Unique trips:", trips["trip_id"].nunique())
print("Unique stop-time trips:", stop_times["trip_id"].nunique())
# Select one representative trip per route.
# Choose the trip with the largest number of stops.
trip_routes = trips[["route_id", "trip_id"]]

trip_data = stop_times.merge(
    trip_routes,
    on="trip_id",
    how="inner"
)

trip_sizes = (
    trip_data.groupby(["route_id", "trip_id"])
    .size()
    .reset_index(name="stop_count")
)

representative_trips = (
    trip_sizes.sort_values(
        ["route_id", "stop_count"],
        ascending=[True, False]
    )
    .drop_duplicates("route_id")
)

# Build route stop sequences
selected = trip_data.merge(
    representative_trips[["route_id", "trip_id"]],
    on=["route_id", "trip_id"],
    how="inner"
)

route_sequences = {}

for route_id, group in selected.groupby("route_id"):
    sequence = group.sort_values("stop_sequence")["stop_id"].tolist()
    route_sequences[str(route_id)] = sequence
print("\n--- ROUTE SEQUENCE DEBUG ---")

print("Route sequences created:", len(route_sequences))

print("Sample route IDs:")
print(list(route_sequences.keys())[:10])

print("\nFirst 5 overlap pairs:")

for _, row in overlaps.head(5).iterrows():
 route_a = str(int(row["route_a"]))
route_b = str(int(row["route_b"]))
print(
        route_a,
        route_b,
        "Route A exists:", route_a in route_sequences,
        "Route B exists:", route_b in route_sequences
    )
# Compare overlapping route pairs
results = []

for _, row in overlaps.iterrows():

    route_a = str(row["route_a"])
    route_b = str(row["route_b"])

    if route_a not in route_sequences or route_b not in route_sequences:
        continue

    seq_a = route_sequences[route_a]
    seq_b = route_sequences[route_b]

    # Compare forward and reverse directions
    forward_score = SequenceMatcher(
        None, seq_a, seq_b
    ).ratio()

    reverse_score = SequenceMatcher(
        None, seq_a, seq_b[::-1]
    ).ratio()

    best_score = max(forward_score, reverse_score)

    results.append({
        "route_a": route_a,
        "route_b": route_b,
        "shared_stops": row["shared_stops"],
        "overlap_percentage": row["overlap_percentage"],
        "forward_sequence_similarity": round(forward_score * 100, 2),
        "reverse_sequence_similarity": round(reverse_score * 100, 2),
        "best_sequence_similarity": round(best_score * 100, 2)
    })

result_df = pd.DataFrame(results)

# Save exact sequence match candidates
exact_matches = result_df[
    result_df["best_sequence_similarity"] == 100
]

exact_matches.to_csv(
    REPORT_DIR / "exact_route_sequence_matches.csv",
    index=False
)

print("Exact sequence matches:", len(exact_matches))
print(
    "Saved:",
    REPORT_DIR / "exact_route_sequence_matches.csv"
)

if not result_df.empty:
    result_df["validation_status"] = result_df[
        "best_sequence_similarity"
    ].apply(
        lambda score: (
            "High sequence similarity - manual review"
            if score >= 80
            else "Low sequence similarity - do not merge"
        )
    )

    result_df = result_df.sort_values(
        "best_sequence_similarity",
        ascending=False
    )

output_file = REPORT_DIR / "route_sequence_validation.csv"
if result_df.empty:
    print("No route pairs could be validated.")
    print("Check route IDs and GTFS files.")
    exit()
result_df.to_csv(output_file, index=False)

print("ROUTE SEQUENCE VALIDATION")
print("-------------------------")
print("Route pairs checked:", len(result_df))

if not result_df.empty:
    print("\nTop validation results:")
    print(result_df.head(10).to_string(index=False))

print("\nValidation completed!")
print("Saved:", output_file)
