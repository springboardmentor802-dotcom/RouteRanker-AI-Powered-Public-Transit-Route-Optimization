import pandas as pd
from pathlib import Path


DATA_DIR = Path("processed_data")
OUTPUT_DIR = DATA_DIR / "optimization"

EXCLUDED_FILE = "telangana_route_features.csv"

REQUIRED_COLUMNS = [
    "route_id",
    "total_trips",
    "mean_scheduled_trips_per_active_service_day",
    "mean_trip_duration_minutes",
    "mean_trip_straight_line_distance_km",
    "distinct_stops_served",
]


def main():
    files = sorted(DATA_DIR.glob("*_route_features.csv"))
    files = [f for f in files if f.name != EXCLUDED_FILE]

    if len(files) != 10:
        raise ValueError(
            f"Expected exactly 10 official dataset files; found {len(files)}."
        )

    all_audits = []
    all_summaries = []

    for file in files:
        df = pd.read_csv(file, dtype={"route_id": "string"})

        missing_columns = set(REQUIRED_COLUMNS) - set(df.columns)
        if missing_columns:
            raise ValueError(
                f"{file.name} is missing columns: {sorted(missing_columns)}"
            )

        dataset = file.name.removesuffix("_route_features.csv")

        numeric_columns = [
            "total_trips",
            "mean_scheduled_trips_per_active_service_day",
            "mean_trip_duration_minutes",
            "mean_trip_straight_line_distance_km",
            "distinct_stops_served",
        ]

        for column in numeric_columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")

        original_count = len(df)

        # Inactive routes are excluded from candidate screening.
        active = df[df["total_trips"] > 0].copy()
        inactive_count = original_count - len(active)

        if active.empty:
            raise ValueError(f"No active routes found in {file.name}")

        frequency = active[
            "mean_scheduled_trips_per_active_service_day"
        ]
        duration = active["mean_trip_duration_minutes"]
        distance = active["mean_trip_straight_line_distance_km"]

        if frequency.notna().sum() == 0:
            raise ValueError(f"No valid frequency values in {file.name}")

        # Dataset-specific quartile thresholds.
        frequency_q25 = frequency.quantile(0.25)
        frequency_median = frequency.median()
        duration_q75 = duration.quantile(0.75)
        distance_q75 = distance.quantile(0.75)

        # Adaptive rule avoids classifying tied-frequency datasets
        # as predominantly low-frequency.
        if frequency_q25 < frequency_median:
            low_frequency = (
                frequency.notna() & (frequency <= frequency_q25)
            )
            frequency_rule = "<= Q25"
        else:
            low_frequency = (
                frequency.notna() & (frequency < frequency_q25)
            )
            frequency_rule = "< Q25"

        long_duration = (
            duration.notna() & (duration >= duration_q75)
        )
        long_distance = (
            distance.notna() & (distance >= distance_q75)
        )

        # A candidate must have low frequency and at least one
        # available long-duration or long-distance indicator.
        candidate = low_frequency & (long_duration | long_distance)

        active["dataset"] = dataset
        active["frequency_q25_threshold"] = frequency_q25
        active["frequency_median"] = frequency_median
        active["frequency_comparison_rule"] = frequency_rule
        active["duration_q75_threshold"] = duration_q75
        active["distance_q75_threshold"] = distance_q75

        active["low_frequency_flag"] = low_frequency
        active["long_duration_flag"] = long_duration
        active["long_distance_flag"] = long_distance

        active["frequency_missing"] = frequency.isna()
        active["duration_missing"] = duration.isna()
        active["distance_missing"] = distance.isna()
        active["stop_count_missing"] = (
            active["distinct_stops_served"].isna()
        )

        active["zero_stop_count_flag"] = (
            active["distinct_stops_served"].eq(0)
        )

        active["screening_data_incomplete"] = (
            active[
                [
                    "frequency_missing",
                    "duration_missing",
                    "distance_missing",
                    "stop_count_missing",
                ]
            ].any(axis=1)
        )

        active["review_candidate"] = candidate

        active["candidate_reason"] = ""

        active.loc[
            candidate & long_duration & long_distance,
            "candidate_reason"
        ] = "Low frequency + long duration + long distance"

        active.loc[
            candidate & long_duration & ~long_distance,
            "candidate_reason"
        ] = "Low frequency + long duration"

        active.loc[
            candidate & ~long_duration & long_distance,
            "candidate_reason"
        ] = "Low frequency + long distance"

        all_audits.append(active)

        candidate_count = int(candidate.sum())

        all_summaries.append({
            "dataset": dataset,
            "total_routes": original_count,
            "active_routes": len(active),
            "inactive_routes_excluded": inactive_count,
            "low_frequency_routes": int(low_frequency.sum()),
            "review_candidates": candidate_count,
            "frequency_q25": frequency_q25,
            "frequency_median": frequency_median,
            "frequency_rule": frequency_rule,
            "duration_q75": duration_q75,
            "distance_q75": distance_q75,
            "missing_frequency": int(frequency.isna().sum()),
            "missing_duration": int(duration.isna().sum()),
            "missing_distance": int(distance.isna().sum()),
            "missing_stop_count": int(
                active["distinct_stops_served"].isna().sum()
            ),
            "zero_stop_count_routes": int(
                active["zero_stop_count_flag"].sum()
            ),
            "routes_with_incomplete_screening_data": int(
                active["screening_data_incomplete"].sum()
            ),
            "candidates_long_duration": int(
                (candidate & long_duration).sum()
            ),
            "candidates_long_distance": int(
                (candidate & long_distance).sum()
            ),
        })

        print(
            f"{dataset}: active={len(active)}, "
            f"candidates={candidate_count}, "
            f"inactive excluded={inactive_count}"
        )

    audit_df = pd.concat(all_audits, ignore_index=True)
    # ---------------------------------------------------------
    # PASSENGER EVIDENCE INTEGRATION
    # Only join the passenger observations to the matching
    # bus GTFS dataset. Missing observations are not zero.
    # ---------------------------------------------------------

    passenger_path = (
        DATA_DIR / "bus_route_features_with_observed_passengers.csv"
    )

    passenger_columns = [
        "observed_ticket_dates",
        "observed_route_hour_rows",
        "observed_ticket_hours",
        "total_ticket_records",
        "total_recorded_passengers",
        "mean_passengers_per_observed_route_hour",
        "median_passengers_per_observed_route_hour",
        "agency_name",
        "peak_observed_hour",
        "peak_hour_recorded_passengers",
        "has_observed_passenger_data",
    ]

    if not passenger_path.exists():
        raise FileNotFoundError(
            f"Passenger evidence file not found: {passenger_path}"
        )

    passenger_df = pd.read_csv(
        passenger_path,
        dtype={"route_id": "string"},
    )

    required_passenger_columns = {
        "route_id",
        *passenger_columns,
    }

    missing_passenger_columns = (
        required_passenger_columns - set(passenger_df.columns)
    )

    if missing_passenger_columns:
        raise ValueError(
            "Passenger file is missing columns: "
            f"{sorted(missing_passenger_columns)}"
        )

    if passenger_df["route_id"].isna().any():
        raise ValueError(
            "Passenger feature file contains missing route IDs."
        )

    if passenger_df["route_id"].duplicated().any():
        raise ValueError(
            "Passenger feature file contains duplicate route IDs. "
            "Resolve duplicates before merging."
        )

    # Normalize route IDs consistently as strings.
    audit_df["route_id"] = audit_df["route_id"].astype("string")

    # Preserve original row positions during the merge.
    bus_mask = audit_df["dataset"].eq("bus")
    bus_audit = audit_df.loc[bus_mask].copy()
    bus_audit["_audit_row_id"] = bus_audit.index

    bus_audit = bus_audit.merge(
        passenger_df[["route_id", *passenger_columns]],
        on="route_id",
        how="left",
        validate="many_to_one",
        indicator=True,
        sort=False,
    )

    # Determine whether a route has observed ticketing data.
    has_observation = (
        bus_audit["has_observed_passenger_data"]
        .fillna(False)
        .astype(bool)
    )

    bus_audit["passenger_data_status"] = (
        "no_route_match_in_passenger_file"
    )

    matched = bus_audit["_merge"].eq("both")

    bus_audit.loc[
        matched & ~has_observation,
        "passenger_data_status"
    ] = "no_observed_ticketing_data"

    bus_audit.loc[
        matched & has_observation,
        "passenger_data_status"
    ] = "observed_ticketing_data_available"

    # Add passenger columns to the full audit table.
    for column in passenger_columns:
        audit_df[column] = pd.NA

    audit_df["passenger_data_status"] = (
        "not_available_for_dataset"
    )

    # Restore enriched rows using their original row positions.
    bus_audit = bus_audit.set_index("_audit_row_id")

    for column in passenger_columns:
        audit_df.loc[bus_audit.index, column] = (
            bus_audit[column].reindex(bus_audit.index)
        )

    audit_df.loc[
        bus_audit.index,
        "passenger_data_status"
    ] = bus_audit["passenger_data_status"]

    print("\nPASSENGER EVIDENCE MATCH SUMMARY")
    print(
        audit_df.loc[
            audit_df["dataset"].eq("bus"),
            "passenger_data_status"
        ]
        .value_counts(dropna=False)
        .to_string()
    )

    print(
        "\nObserved passenger routes among bus review candidates:",
        int(
            (
                audit_df["dataset"].eq("bus")
                & audit_df["review_candidate"]
                & audit_df["passenger_data_status"].eq(
                    "observed_ticketing_data_available"
                )
            ).sum()
        ),
    )
    summary_df = pd.DataFrame(all_summaries)

    candidate_df = audit_df[
        audit_df["review_candidate"]
    ].copy()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    candidate_path = (
        OUTPUT_DIR / "inefficient_route_candidates_all_datasets.csv"
    )
    audit_path = (
        OUTPUT_DIR / "inefficient_route_screening_all_active_routes.csv"
    )
    summary_path = (
        OUTPUT_DIR / "inefficient_route_candidate_summary.csv"
    )

    candidate_df.to_csv(candidate_path, index=False)
    audit_df.to_csv(audit_path, index=False)
    summary_df.to_csv(summary_path, index=False)

    print("\nSCREENING SUMMARY")
    print(summary_df[
        ["dataset", "active_routes", "review_candidates"]
    ].to_string(index=False))

    print(f"\nTotal active routes: {len(audit_df)}")
    print(f"Total review candidates: {len(candidate_df)}")
    print(f"Total inactive routes excluded: "
          f"{summary_df['inactive_routes_excluded'].sum()}")

    print("\nOUTPUT FILES")
    print(candidate_path)
    print(audit_path)
    print(summary_path)

    print(
        "\nNote: These are review candidates based on scheduled GTFS "
        "indicators, not confirmed inefficient routes or passenger-demand "
        "measurements."
    )


if __name__ == "__main__":
    main()
