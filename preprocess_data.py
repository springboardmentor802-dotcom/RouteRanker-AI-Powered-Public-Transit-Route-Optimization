
from pathlib import Path

import numpy as np
import pandas as pd


DATA_DIR = Path("processed_data")
TEST_SIZE = 0.20
RANDOM_SEED = 42

# Exclude diagnostic columns rather than using them as model predictors.
EXCLUDE_COLUMNS = [
    "trips_missing_endpoint_time",
    "trips_nonpositive_duration",
    "trips_over_review_limit_flagged",
    "trips_with_raw_times_over_review_limit",
    "trips_with_long_stop_gap",
    "trips_with_high_review_stop_gap",
    "total_high_review_stop_gaps",
    "total_long_stop_gaps",
    "trips_with_invalid_stop_gap",
    "midnight_rollover_adjustments",
    "trips_excluded_from_duration_average",
]


def preprocess_dataset(input_file):
    print("\n" + "=" * 65)
    print(f"Processing: {input_file.name}")
    print("=" * 65)

    df = pd.read_csv(input_file)

    if "route_id" not in df.columns:
        raise ValueError("Missing required route_id column.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    route_ids = df["route_id"].copy()

    if route_ids.isna().any():
        raise ValueError("route_id contains missing values.")

    if route_ids.duplicated().any():
        raise ValueError(
            "Duplicate route IDs found. Resolve them before splitting "
            "to prevent the same route appearing in both sets."
        )

    # Exclude identifiers and diagnostic columns from model features.
    features = df.drop(
        columns=["route_id"] + EXCLUDE_COLUMNS,
        errors="ignore",
    ).copy()

    # route_type is a category code, not a continuous measurement.
    categorical_columns = [
        col for col in ["route_type"] if col in features.columns
    ]

    # Keep numeric features and explicitly identified categorical columns.
    numeric_columns = features.select_dtypes(include="number").columns.tolist()
    selected_columns = list(dict.fromkeys(
        numeric_columns + categorical_columns
    ))
    features = features[selected_columns].copy()

    # Replace infinite numeric values with missing values.
    features = features.replace([np.inf, -np.inf], np.nan)

    # Drop features that are completely missing in this dataset.
    all_missing = features.columns[features.isna().all()].tolist()
    if all_missing:
        print("Dropping entirely missing columns:", all_missing)
        features = features.drop(columns=all_missing)

    if features.shape[1] == 0:
        raise ValueError("No usable features remain.")

    # Split before fitting imputation, encoding, or scaling.
    rng = np.random.default_rng(RANDOM_SEED)
    shuffled = rng.permutation(len(features))
    split_point = int(len(features) * (1 - TEST_SIZE))

    train_idx = shuffled[:split_point]
    val_idx = shuffled[split_point:]

    X_train = features.iloc[train_idx].copy()
    X_val = features.iloc[val_idx].copy()

    id_train = route_ids.iloc[train_idx]
    id_val = route_ids.iloc[val_idx]

    # Drop features entirely missing in the training set.
    # Their training medians cannot be estimated reliably.
    train_all_missing = X_train.columns[X_train.isna().all()].tolist()
    if train_all_missing:
        print(
            "Dropping features entirely missing in training:",
            train_all_missing,
        )
        X_train = X_train.drop(columns=train_all_missing)
        X_val = X_val.drop(columns=train_all_missing)

    if X_train.shape[1] == 0:
        raise ValueError("No usable training features remain.")

    # One-hot encode route_type, if present.
    if "route_type" in X_train.columns:
        X_train["route_type"] = X_train["route_type"].astype("string")
        X_val["route_type"] = X_val["route_type"].astype("string")

        X_train = pd.get_dummies(
            X_train, columns=["route_type"], dtype=float
        )
        X_val = pd.get_dummies(
            X_val, columns=["route_type"], dtype=float
        )

        # Ensure validation uses exactly the training feature columns.
        X_val = X_val.reindex(columns=X_train.columns, fill_value=0)

    # Remove constant features using training data only.
    constant_columns = [
        col for col in X_train.columns
        if X_train[col].nunique(dropna=True) <= 1
    ]

    if constant_columns:
        print("Removing constant features:", constant_columns)
        X_train = X_train.drop(columns=constant_columns)
        X_val = X_val.drop(columns=constant_columns)

    if X_train.shape[1] == 0:
        raise ValueError("No varying features remain.")

    # Learn medians from training data only.
    medians = X_train.median()
    X_train = X_train.fillna(medians)
    X_val = X_val.fillna(medians)

    if X_train.isna().any().any() or X_val.isna().any().any():
        raise ValueError(
            "Missing values remain after imputation; inspect the features."
        )

    # Learn scaling parameters from training data only.
    means = X_train.mean()
    stds = X_train.std(ddof=0).replace(0, 1)

    X_train = (X_train - means) / stds
    X_val = (X_val - means) / stds

    # Preserve route IDs for identification, not as model inputs.
    train_output = X_train.copy()
    val_output = X_val.copy()

    train_output.insert(0, "route_id", id_train)
    val_output.insert(0, "route_id", id_val)

    # Give each dataset its own output files.
    dataset_name = input_file.name.replace(
        "_route_features.csv", ""
    )

    train_file = DATA_DIR / f"{dataset_name}_train_features.csv"
    val_file = DATA_DIR / f"{dataset_name}_validation_features.csv"

    train_output.to_csv(train_file, index=False)
    val_output.to_csv(val_file, index=False)

    # Verify the split and outputs.
    overlap = set(train_output["route_id"]) & set(val_output["route_id"])

    if overlap:
        raise ValueError("Route ID overlap detected between the splits.")

    if train_output["route_id"].duplicated().any():
        raise ValueError("Duplicate route IDs in training output.")

    if val_output["route_id"].duplicated().any():
        raise ValueError("Duplicate route IDs in validation output.")

    if train_output.isna().any().any() or val_output.isna().any().any():
        raise ValueError("Missing values remain in saved outputs.")

    print(f"Input shape: {df.shape}")
    print(f"Training shape: {train_output.shape}")
    print(f"Validation shape: {val_output.shape}")
    print(f"Features retained: {X_train.shape[1]}")
    print("Missing values: 0")
    print("Overlapping route IDs: 0")
    print(f"Saved training: {train_file.name}")
    print(f"Saved validation: {val_file.name}")
    print("Status: SUCCESS")


def main():
    # Match the 10 intended datasets explicitly.
    # Exclude telangana_route_features.csv to avoid processing
    # the additional Telangana feature file as an eleventh dataset.
    input_files = sorted(
        path
        for path in DATA_DIR.glob("*_route_features.csv")
        if path.name != "telangana_route_features.csv"
    )

    if len(input_files) != 10:
        raise ValueError(
            f"Expected 10 intended dataset files, found {len(input_files)}. "
            "Review the input filenames before proceeding."
        )

    successful = []
    failed = []

    print(f"Datasets found: {len(input_files)}")

    for input_file in input_files:
        try:
            preprocess_dataset(input_file)
            successful.append(input_file.name)
        except Exception as error:
            failed.append((input_file.name, str(error)))
            print(f"STATUS: FAILED - {error}")

    print("\n" + "=" * 65)
    print("BATCH PREPROCESSING SUMMARY")
    print("=" * 65)
    print(f"Successful datasets: {len(successful)} / {len(input_files)}")
    print(f"Failed datasets: {len(failed)} / {len(input_files)}")

    if failed:
        print("\nFailures requiring attention:")
        for filename, error in failed:
            print(f"- {filename}: {error}")

    if len(successful) != 10:
        raise SystemExit(
            "Not all 10 datasets passed. Fix the reported failures "
            "before marking Week 4 complete."
        )

    print("\nAll 10 datasets passed preprocessing and validation.")


if __name__ == "__main__":
    main()
