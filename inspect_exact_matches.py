import pandas as pd
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent

matches = pd.read_csv(
    PROJECT_DIR / "reports" / "exact_route_sequence_matches.csv",
    dtype={"route_a": str, "route_b": str}
)

routes = pd.read_csv(
    PROJECT_DIR / "data" / "processed" / "route_profile.csv",
    dtype={"route_id": str}
)

# Select route details
route_details = routes[
    ["route_id", "route_long_name", "route_short_name", "trip_count"]
].drop_duplicates("route_id")

# Add Route A details
result = matches.merge(
    route_details,
    left_on="route_a",
    right_on="route_id",
    how="left"
)

result = result.rename(columns={
    "route_long_name": "route_a_name",
    "route_short_name": "route_a_short_name",
    "trip_count": "route_a_trip_count"
})

result = result.drop(columns=["route_id"])

# Add Route B details
result = result.merge(
    route_details,
    left_on="route_b",
    right_on="route_id",
    how="left"
)

result = result.rename(columns={
    "route_long_name": "route_b_name",
    "route_short_name": "route_b_short_name",
    "trip_count": "route_b_trip_count"
})

result = result.drop(columns=["route_id"])

output = PROJECT_DIR / "reports" / "exact_matches_with_route_details.csv"

result.to_csv(output, index=False)

print("Exact matches with route details:", len(result))
print(result.head(10).to_string(index=False))
print("Saved:", output)