from pathlib import Path
import argparse
import json

import numpy as np
import pandas as pd
import xgboost as xgb


DATA_DIR = Path("processed_data")
MODEL_DIR = DATA_DIR / "classification_evaluation" / "saved_models"
OUTPUT_DIR = DATA_DIR / "classification_evaluation" / "new_route_predictions"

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

TARGET = "mean_scheduled_trips_per_active_service_day"


def prepare_raw_features(df):
    if "route_id" not in df.columns:
        raise ValueError("Input must contain route_id.")

    if df.empty:
        raise ValueError("Input file is empty.")

    if df["route_id"].isna().any():
        raise ValueError("Missing route_id values.")

    if df["route_id"].duplicated().any():
        raise ValueError("Duplicate route_id values.")

    features = df.drop(
        columns=["route_id", TARGET] + EXCLUDE_COLUMNS,
        errors="ignore",
    ).copy()

    numeric_columns = features.select_dtypes(
        include="number"
    ).columns.tolist()

    categorical_columns = [
        col for col in ["route_type"] if col in features.columns
    ]

    selected_columns = list(dict.fromkeys(
        numeric_columns + categorical_columns
    ))

    features = features[selected_columns].copy()
    features = features.replace([np.inf, -np.inf], np.nan)

    return features


def reconstruct_training_parameters(reference_file, model_features):
    reference = pd.read_csv(reference_file)
    features = prepare_raw_features(reference)

    # Reproduce the original deterministic 80:20 training split.
    rng = np.random.default_rng(42)
    shuffled = rng.permutation(len(features))
    split_point = int(len(features) * 0.80)
    train_idx = shuffled[:split_point]

    X_train = features.iloc[train_idx].copy()

    # Match original preprocessing.
    X_train = X_train.drop(
        columns=X_train.columns[X_train.isna().all()].tolist()
    )

    if "route_type" in X_train.columns:
        X_train["route_type"] = X_train["route_type"].astype("string")
        X_train = pd.get_dummies(
            X_train,
            columns=["route_type"],
            dtype=float,
        )

    constant_columns = [
        col for col in X_train.columns
        if X_train[col].nunique(dropna=True) <= 1
    ]

    X_train = X_train.drop(columns=constant_columns)

    medians = X_train.median()
    X_train = X_train.fillna(medians)

    means = X_train.mean()
    stds = X_train.std(ddof=0).replace(0, 1)

    missing = [
        feature for feature in model_features
        if feature not in X_train.columns
    ]

    if missing:
        raise ValueError(
            f"Model features unavailable after preprocessing: {missing}"
        )

    return X_train.columns.tolist(), medians, means, stds


def predict(dataset, input_file, output_file=None):
    metadata_file = MODEL_DIR / f"{dataset}_metadata.json"
    model_file = MODEL_DIR / f"{dataset}_xgboost.json"
    reference_file = DATA_DIR / f"{dataset}_route_features.csv"

    for path in [metadata_file, model_file, reference_file]:
        if not path.exists():
            raise FileNotFoundError(f"Required file not found: {path}")

    metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
    model_features = metadata["features"]

    if TARGET in model_features:
        raise ValueError("Target leakage: target found in model features.")

    new_df = pd.read_csv(input_file)
    raw_new = prepare_raw_features(new_df)

    if (
        any(f.startswith("route_type_") for f in model_features)
        and "route_type" not in raw_new.columns
    ):
        raise ValueError(
            "This model requires route_type to generate its one-hot features."
        )

    required_raw = [
        f for f in model_features
        if not f.startswith("route_type_")
    ]
    missing_raw = [f for f in required_raw if f not in raw_new.columns]

    if missing_raw:
        raise ValueError(f"Required input features missing: {missing_raw}")

    training_columns, medians, means, stds = (
        reconstruct_training_parameters(reference_file, model_features)
    )

    # Apply the training-time categorical encoding.
    if "route_type" in raw_new.columns:
        raw_new["route_type"] = raw_new["route_type"].astype("string")
        raw_new = pd.get_dummies(
            raw_new,
            columns=["route_type"],
            dtype=float,
        )

    # Match the exact training feature layout.
    X_new = raw_new.reindex(
        columns=training_columns,
        fill_value=0,
    )

    X_new = X_new.replace([np.inf, -np.inf], np.nan)
    X_new = X_new.fillna(medians)

    # Apply training-time scaling parameters.
    X_new = (X_new - means) / stds

    X_new = X_new[model_features].astype(float)

    if not np.isfinite(X_new.to_numpy()).all():
        raise ValueError("Non-finite values remain after preprocessing.")

    model = xgb.Booster()
    model.load_model(str(model_file))

    matrix = xgb.DMatrix(
        X_new.to_numpy(),
        feature_names=model_features,
    )

    probabilities = model.predict(matrix)
    predicted_numbers = probabilities.argmax(axis=1)

    classes = metadata["classes"]
    predicted_labels = [
        classes[str(int(number))]
        for number in predicted_numbers
    ]

    result = pd.DataFrame({
        "route_id": new_df["route_id"].to_numpy(),
        "predicted_class_number": predicted_numbers,
        "predicted_class": predicted_labels,
        "probability_low": probabilities[:, 0],
        "probability_medium": probabilities[:, 1],
        "probability_high": probabilities[:, 2],
    })

    if output_file is None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        output_file = OUTPUT_DIR / f"{dataset}_new_route_predictions.csv"
    else:
        output_file = Path(output_file)
        output_file.parent.mkdir(parents=True, exist_ok=True)

    result.to_csv(output_file, index=False)

    print("\nINFERENCE SUCCESS")
    print("Dataset:", dataset)
    print("Input routes:", len(new_df))
    print("Features used:", len(model_features))
    print("Class distribution:")
    print(result["predicted_class"].value_counts().to_string())
    print("Saved predictions:", output_file)


def main():
    parser = argparse.ArgumentParser(
        description="Predict scheduled-service intensity for new routes."
    )

    parser.add_argument(
        "--dataset",
        required=True,
        help="Dataset name matching the saved model metadata.",
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to the new route-feature CSV.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional prediction CSV output path.",
    )

    args = parser.parse_args()
    predict(args.dataset, args.input, args.output)


if __name__ == "__main__":
    main()
