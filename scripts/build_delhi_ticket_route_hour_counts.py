import re
from pathlib import Path
import pandas as pd

BASE = Path("external_data/delhi_ticketing_oct2026")
TICKET_FILE = BASE / "October-Delhi.csv"
AUDIT_FILE = BASE / "route_label_gtfs_audit.csv"
GTFS_ROUTES = Path("dataset/bus/routes.txt")
GTFS_AGENCIES = Path("dataset/bus/agency.txt")

def normalize(value):
    if pd.isna(value):
        return ""
    return re.sub(r"[^a-z0-9]", "", str(value).lower())

print("Loading route audit...")
audit = pd.read_csv(AUDIT_FILE, dtype=str)
audit["ticket_records"] = pd.to_numeric(
    audit["ticket_records"], errors="coerce"
).fillna(0)

unique = audit[
    audit["match_status"].str.lower().eq("unique")
].copy()

if not (unique["route_long_name_candidate_count"] == "1").all():
    raise ValueError("Unique labels do not all have exactly one long-name candidate.")

unique["gtfs_route_id"] = unique["route_long_name_route_ids"].str.strip()

if unique["gtfs_route_id"].str.contains(";", na=False).any():
    raise ValueError("A supposedly unique route has multiple candidate IDs.")

unique["route_key"] = unique["ticket_route_label"].map(normalize)

if unique["route_key"].duplicated().any():
    raise ValueError("Duplicate normalized ticket route labels in unique mapping.")

print("Loading GTFS route and agency reference...")
routes = pd.read_csv(GTFS_ROUTES, dtype=str)
agencies = pd.read_csv(GTFS_AGENCIES, dtype=str)

required_route_cols = {"route_id", "agency_id", "route_long_name"}
required_agency_cols = {"agency_id", "agency_name"}

if not required_route_cols.issubset(routes.columns):
    raise ValueError(f"Missing GTFS route columns: {required_route_cols - set(routes.columns)}")

if not required_agency_cols.issubset(agencies.columns):
    raise ValueError(f"Missing GTFS agency columns: {required_agency_cols - set(agencies.columns)}")

if routes["route_id"].duplicated().any():
    raise ValueError("GTFS routes.txt contains duplicate route IDs.")

route_reference = routes.merge(
    agencies[["agency_id", "agency_name"]],
    on="agency_id",
    how="left",
    validate="many_to_one"
)

unique = unique.merge(
    route_reference[["route_id", "agency_id", "agency_name", "route_long_name"]],
    left_on="gtfs_route_id",
    right_on="route_id",
    how="left",
    validate="many_to_one"
)

if unique["agency_name"].isna().any():
    missing = unique[unique["agency_name"].isna()]
    raise ValueError(
        "Some unique route candidates could not be linked to a GTFS agency:\n"
        + missing[["ticket_route_label", "gtfs_route_id"]].head(20).to_string(index=False)
    )

mapping = unique[[
    "ticket_route_label", "route_key", "gtfs_route_id",
    "agency_id", "agency_name", "route_long_name", "ticket_records"
]].copy()

mapping.to_csv(BASE / "unique_ticket_to_gtfs_route_mapping.csv", index=False)

route_map = dict(zip(mapping["route_key"], mapping["gtfs_route_id"]))
agency_map = dict(zip(mapping["route_key"], mapping["agency_name"]))
status_map = dict(zip(audit["ticket_route_label"].map(normalize), audit["match_status"]))

print("\nUnique route mapping by agency:")
print(mapping.groupby("agency_name").agg(
    route_labels=("ticket_route_label", "count"),
    audited_ticket_records=("ticket_records", "sum")
).to_string())

print("\nProcessing ticket CSV in chunks...")
aggregate_parts = []
status_totals = {}
invalid_timestamp = 0
invalid_passenger = 0
input_records = 0
input_passengers = 0
mapped_records = 0
mapped_passengers = 0
unresolved_records = 0
unresolved_passengers = 0

for chunk_no, chunk in enumerate(
    pd.read_csv(TICKET_FILE, chunksize=200_000, dtype={"route": str}),
    start=1
):
    input_records += len(chunk)

    chunk["route_key"] = chunk["route"].map(normalize)
    chunk["mapping_status"] = chunk["route_key"].map(status_map).fillna("not_in_route_audit")

    chunk["passenger_count"] = pd.to_numeric(
        chunk["passenger_count"], errors="coerce"
    )

    valid_passenger = (
        chunk["passenger_count"].notna()
        & chunk["passenger_count"].ge(0)
    )

    invalid_passenger += int((~valid_passenger).sum())
    input_passengers += chunk.loc[valid_passenger, "passenger_count"].sum()

    chunk["created_at_utc"] = pd.to_datetime(
        chunk["created_at"], format="mixed", errors="coerce", utc=True
    )
    invalid_timestamp += int(chunk["created_at_utc"].isna().sum())

    for status, group in chunk.groupby("mapping_status", dropna=False):
        entry = status_totals.setdefault(
            str(status), {"ticket_records": 0, "recorded_passengers": 0}
        )
        entry["ticket_records"] += len(group)
        entry["recorded_passengers"] += group.loc[
            group["passenger_count"].notna(), "passenger_count"
        ].sum()

    is_mapped = chunk["mapping_status"].eq("unique")
    mapped_records += int(is_mapped.sum())
    unresolved_records += int((~is_mapped).sum())

    mapped_passengers += chunk.loc[
        is_mapped & valid_passenger, "passenger_count"
    ].sum()

    unresolved_passengers += chunk.loc[
        (~is_mapped) & valid_passenger, "passenger_count"
    ].sum()

    eligible = (
        is_mapped
        & valid_passenger
        & chunk["created_at_utc"].notna()
    )

    if eligible.any():
        part = chunk.loc[eligible, [
            "route_key", "passenger_count", "created_at_utc"
        ]].copy()

        part["service_datetime_ist"] = (
            part["created_at_utc"].dt.tz_convert("Asia/Kolkata")
        )
        part["service_date"] = (
            part["service_datetime_ist"].dt.strftime("%Y-%m-%d")
        )
        part["hour"] = part["service_datetime_ist"].dt.hour
        part["gtfs_route_id"] = part["route_key"].map(route_map)
        part["agency_name"] = part["route_key"].map(agency_map)

        grouped = part.groupby(
            ["service_date", "hour", "gtfs_route_id", "agency_name"],
            as_index=False
        ).agg(
            ticket_records=("passenger_count", "size"),
            recorded_passengers=("passenger_count", "sum")
        )

        aggregate_parts.append(grouped)

    print(f"Processed chunk {chunk_no}: {input_records:,} records")

if not aggregate_parts:
    raise ValueError("No eligible mapped ticket records were found.")

print("\nCombining hourly aggregates...")
result = pd.concat(aggregate_parts, ignore_index=True)

result = result.groupby(
    ["service_date", "hour", "gtfs_route_id", "agency_name"],
    as_index=False
).agg(
    ticket_records=("ticket_records", "sum"),
    recorded_passengers=("recorded_passengers", "sum")
)

result = result.sort_values(
    ["service_date", "hour", "agency_name", "gtfs_route_id"]
)

output = BASE / "delhi_route_hour_observed_ticket_counts.csv"
result.to_csv(output, index=False)

status_df = pd.DataFrame([
    {
        "mapping_status": status,
        "ticket_records": values["ticket_records"],
        "recorded_passengers": values["recorded_passengers"]
    }
    for status, values in status_totals.items()
])

status_df.to_csv(
    BASE / "delhi_ticket_mapping_status_summary.csv",
    index=False
)

print("\n========== VALIDATION SUMMARY ==========")
print("Input ticket records:", f"{input_records:,}")
print("Input recorded passengers:", f"{input_passengers:,.0f}")
print("Mapped ticket records:", f"{mapped_records:,}")
print("Mapped recorded passengers:", f"{mapped_passengers:,.0f}")
print("Unresolved ticket records:", f"{unresolved_records:,}")
print("Unresolved recorded passengers:", f"{unresolved_passengers:,.0f}")
print("Invalid passenger values:", f"{invalid_passenger:,}")
print("Invalid timestamps:", f"{invalid_timestamp:,}")

print("\nMapping status:")
print(status_df.to_string(index=False))

print("\n========== OUTPUT VALIDATION ==========")
print("Hourly rows:", f"{len(result):,}")
print("Unique GTFS routes:", result["gtfs_route_id"].nunique())
print("Agencies:", result["agency_name"].nunique())
print("Total hourly ticket records:", f"{result['ticket_records'].sum():,}")
print("Total hourly recorded passengers:", f"{result['recorded_passengers'].sum():,.0f}")
print("Null values:", int(result.isna().sum().sum()))
print("Duplicate route-hour keys:", int(result.duplicated(
    ["service_date", "hour", "gtfs_route_id"]
).sum()))

print("\nDate range:", result["service_date"].min(), "to", result["service_date"].max())
print("Hour range:", result["hour"].min(), "to", result["hour"].max())

if result["ticket_records"].sum() > mapped_records:
    raise ValueError("Hourly ticket records exceed mapped records.")

if result["recorded_passengers"].sum() > mapped_passengers:
    raise ValueError("Hourly passenger sum exceeds mapped passenger sum.")

print("\nCreated:")
print(output)
print(BASE / "unique_ticket_to_gtfs_route_mapping.csv")
print(BASE / "delhi_ticket_mapping_status_summary.csv")
