
import pandas as pd
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(exist_ok=True)

print("Loading datasets for final validation...")

# Load datasets
routes = pd.read_csv(
    DATA_DIR / "final_route_profile.csv",
    dtype={"route_id": str}
)

hourly = pd.read_csv(
    DATA_DIR / "estimated_hourly_passengers_bmtc.csv",
    dtype={"route_id": str}
)

original = pd.read_csv(
    DATA_DIR / "route_profile.csv",
    dtype={"route_id": str}
)

history = pd.read_csv(
    DATA_DIR / "cleaned_passenger_data.csv"
)

# Historical passenger reference
reference_total = history.loc[
    history["year"] == "2019-20",
    "daily_passengers"
].iloc[0]

# Separate passenger estimation scope
included = routes[
    routes["passenger_scope"] == "Included"
]

excluded = routes[
    routes["passenger_scope"] == "Excluded"
]

# Store validation results
results = []

def check(description, condition):
    status = "PASS" if condition else "FAIL"

    results.append({
        "validation": description,
        "status": status
    })

    print(f"{description}: {status}")


# 1. Route and trip validation
check(
    "Total route count matches",
    len(routes) == len(original)
)

check(
    "Original route IDs retained",
    set(routes["route_id"]) == set(original["route_id"])
)

check(
    "No duplicate route IDs",
    not routes["route_id"].duplicated().any()
)

check(
    "Scheduled trip count matches",
    routes["trip_count"].sum()
    == original["trip_count"].sum()
)

check(
    "No negative trip counts",
    routes["trip_count"].ge(0).all()
)

# 2. Hourly record validation
check(
    "No duplicate route-hour records",
    not hourly.duplicated(
        ["route_id", "hour"]
    ).any()
)

check(
    "No missing hourly passenger estimates",
    hourly["estimated_hourly_passengers"].notna().all()
)

check(
    "No negative hourly passenger estimates",
    hourly["estimated_hourly_passengers"].ge(0).all()
)

# 3. Passenger scope validation
check(
    "Included routes have valid estimates",
    included["estimated_daily_passengers"].notna().all()
    and included["estimated_daily_passengers"].ge(0).all()
)

check(
    "Excluded routes have no passenger estimates",
    excluded["estimated_daily_passengers"].isna().all()
)

check(
    "Excluded routes absent from hourly data",
    not hourly["route_id"].isin(
        excluded["route_id"]
    ).any()
)

check(
    "All eligible active routes have hourly estimates",
    set(hourly["route_id"]) ==
    set(included.loc[
        included["trip_count"] > 0,
        "route_id"
    ])
)

# 4. Passenger total validation
daily_total = routes["estimated_daily_passengers"].sum()

hourly_total = hourly[
    "estimated_hourly_passengers"
].sum()

check(
    "Daily total matches historical reference",
    np.isclose(
        daily_total, reference_total,
        rtol=0, atol=0.01
    )
)

check(
    "Hourly total matches daily total",
    np.isclose(
        hourly_total, daily_total,
        rtol=0, atol=0.01
    )
)

# 5. Individual route passenger validation
hourly_by_route = hourly.groupby("route_id")[
    "estimated_hourly_passengers"
].sum()

route_check = included.set_index("route_id")[
    ["estimated_daily_passengers"]
].copy()

route_check["hourly_total"] = (
    hourly_by_route.reindex(
        route_check.index,
        fill_value=0
    )
)

check(
    "Individual route passenger totals match",
    np.allclose(
        route_check["estimated_daily_passengers"],
        route_check["hourly_total"],
        rtol=0,
        atol=0.01
    )
)

# 6. Route length validation
available_lengths = routes["route_length_km"].dropna()

check(
    "Calculated route lengths are positive",
    available_lengths.gt(0).all()
)

check(
    "Missing route lengths correctly flagged",
    routes.loc[
        routes["route_length_km"].isna(),
        "route_length_status"
    ].eq("Length unavailable").all()
)

check(
    "Short route lengths correctly flagged",
    routes.loc[
        routes["route_length_km"] < 1,
        "route_length_status"
    ].eq("Short route - Review").all()
)

check(
    "Long route lengths correctly flagged",
    routes.loc[
        routes["route_length_km"] > 100,
        "route_length_status"
    ].eq("Long route - Review").all()
)

# Save validation report
report = pd.DataFrame(results)

report.to_csv(
    REPORT_DIR / "final_dataset_validation.csv",
    index=False
)

passed = (report["status"] == "PASS").sum()
failed = (report["status"] == "FAIL").sum()

# Display final summary
print("\nFINAL VALIDATION SUMMARY")
print("Total checks:", len(report))
print("Passed checks:", passed)
print("Failed checks:", failed)

print("\nTotal routes:", len(routes))
print("Total scheduled trips:", routes["trip_count"].sum())
print("Hourly passenger records:", len(hourly))
print("Estimated daily passengers:", round(daily_total, 2))
print("Estimated hourly passengers:", round(hourly_total, 2))

print("\nValidation report saved successfully!")

if failed == 0:
    print("All dataset consistency checks passed!")
else:
    raise ValueError("Some validation checks failed.")
