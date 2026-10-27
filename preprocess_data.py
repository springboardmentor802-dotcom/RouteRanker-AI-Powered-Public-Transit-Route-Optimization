
from pathlib import Path

import pandas as pd
from sklearn.preprocessing import StandardScaler


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

INPUT_FILE = Path(
    "processed_data/"
    "telangana_opendata_gtfs_tgsrtc_08_february_2026_route_features.csv"
)

OUTPUT_DIR = Path("processed_data")
OUTPUT_FILE = OUTPUT_DIR / "telangana_prepared_features.csv"

# Keep identifiers and diagnostic columns out of model features.
ID_COLUMNS = ["route_id"]

# These are outputs/diagnostics, not predictors for the first model.
EXCLUDE_COLUMNS = [
    "trips_missing_endpoint_time",
    "trips_nonpositive_duration",
    "trips_over_review_limit_flagged",
    "trips_with_long_stop_gap",
    "trips_with_high_review_stop_gap",
    "total_high_review_stop_gaps",
    "total_long_stop_gaps",
    "trips_with_invalid_stop_gap",
    "midnight_rollover_adjustments",
    "trips_excluded_from_duration_average",
]


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(INPUT_FILE)

    print("=" * 55)
    print("ROUTE RANKER - DATA PREPROCESSING")
    print("=" * 55)
    print(f"Original dataset shape: {df.shape}")

    # Keep the route identifier for reference.
    route_ids = df[ID_COLUMNS].copy()

    # Remove identifiers and diagnostic columns from predictors.
    excluded = [
        column for column in ID_COLUMNS + EXCLUDE_COLUMNS
        if column in df.columns
    ]

    features = df.drop(columns=excluded).copy()

    # Keep only numeric features in this first preparation step.
    # Non-numeric descriptive columns are not model inputs yet.
    features = features.select_dtypes(include="number")

    # Replace infinite values with missing values.
    features = features.replace([float("inf"), float("-inf")], pd.NA)

    print(f"Numeric feature count: {features.shape[1]}")
    print(f"Missing values before handling: {int(features.isna().sum().sum())}")

    # Drop columns that are entirely missing.
    all_missing = features.columns[features.isna().all()].tolist()
    if all_missing:
        print(f"Dropping entirely missing columns: {all_missing}")
        features = features.drop(columns=all_missing)

    # Fill remaining missing values using each column's median.
    # If a column is constant or has too little information,
    # it remains for now; this is not feature selection.
    medians = features.median()
    features = features.fillna(medians)

    # Remove columns with no variation; they cannot help distinguish routes.
    constant_columns = [
        column for column in features.columns
        if features[column].nunique(dropna=False) <= 1
    ]

    if constant_columns:
        print(f"Removing constant columns: {constant_columns}")
        features = features.drop(columns=constant_columns)

    if features.empty:
        raise ValueError("No usable numeric features remain.")

    # Scale numeric features so they are on comparable scales.
    scaler = StandardScaler()
    scaled_values = scaler.fit_transform(features)

    prepared = pd.DataFrame(
        scaled_values,
        columns=features.columns,
        index=features.index
    )

    # Preserve route IDs for interpreting results, not as model inputs.
    prepared.insert(0, "route_id", route_ids["route_id"])

    prepared.to_csv(OUTPUT_FILE, index=False)

    print(f"Prepared dataset shape: {prepared.shape}")
    print(f"Remaining missing values: {int(prepared.isna().sum().sum())}")
    print(f"Saved to: {OUTPUT_FILE.resolve()}")
    print("\nPreprocessing completed.")


if __name__ == "__main__":
    main()
