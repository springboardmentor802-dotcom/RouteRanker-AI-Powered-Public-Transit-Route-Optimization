from pathlib import Path
import json
import warnings

import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBRegressor


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path("external_data/delhi_ticketing_oct2026")

INPUT_FILE = BASE_DIR / (
    "delhi_date_aware_route_hour_schedule_passenger_comparison_oct2026.csv"
)

OUTPUT_DIR = Path("processed_data/delhi_passenger_demand")
MODEL_DIR = OUTPUT_DIR / "saved_models"

TRAIN_END_DATE = "2026-10-24"
TEST_START_DATE = "2026-10-25"

TARGET = "recorded_passengers"

CALENDAR_MIN_HISTORY = 3

CATEGORICAL_FEATURES = [
    "gtfs_route_id",
    "agency_name",
    "hour",
    "day_of_week",
]

NUMERIC_FEATURES = [
    "scheduled_stop_events",
    "scheduled_stop_activity_index",
    "scheduled_trip_starts",
    "schedule_record_available",
    "is_weekend",
]

ALL_FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES


# ============================================================
# METRICS
# ============================================================

def calculate_metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    predicted = np.maximum(predicted, 0)

    return {
        "rows": int(len(actual)),
        "MAE": float(mean_absolute_error(actual, predicted)),
        "RMSE": float(np.sqrt(mean_squared_error(actual, predicted))),
        "R2": (
            float(r2_score(actual, predicted))
            if len(actual) > 1
            else None
        ),
    }


def add_metric_rows(rows, model_name, actual, predicted, test_subset):
    result = calculate_metrics(actual, predicted)

    rows.append({
        "model": model_name,
        "test_subset": test_subset,
        **result,
    })


# ============================================================
# LOAD AND VALIDATE DATA
# ============================================================

print("Loading Delhi passenger comparison data...")

if not INPUT_FILE.exists():
    raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

df = pd.read_csv(INPUT_FILE, low_memory=False)

required_columns = (
    [
        column for column in ALL_FEATURES
        if column not in ["day_of_week", "is_weekend"]
    ]
    + [
        TARGET,
        "service_date",
        "ticket_observation_available",
        "ticket_records",
    ]
)

missing_columns = sorted(set(required_columns) - set(df.columns))

if missing_columns:
    raise ValueError(f"Missing required columns: {missing_columns}")

# Only observed ticket records are valid supervised targets.
df = df[
    df["ticket_observation_available"].eq(True)
].copy()

df["service_date"] = pd.to_datetime(
    df["service_date"],
    errors="raise"
)

df[TARGET] = pd.to_numeric(
    df[TARGET],
    errors="coerce"
)

if df[TARGET].isna().any():
    raise ValueError("Observed passenger target contains missing values.")

if (df[TARGET] < 0).any():
    raise ValueError("Negative passenger targets detected.")

if (df[TARGET] == 0).any():
    raise ValueError(
        "Zero passenger targets detected. Review source semantics before training."
    )

# Calendar features.
df["day_of_week"] = df["service_date"].dt.day_of_week
df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)

# Keep categorical values categorical.
for column in CATEGORICAL_FEATURES:
    df[column] = df[column].astype(str)

# The schedule availability flag must be explicit.
df["schedule_record_available"] = (
    pd.to_numeric(
        df["schedule_record_available"],
        errors="raise"
    ).astype(int)
)

if not df["schedule_record_available"].isin([0, 1]).all():
    raise ValueError("Invalid schedule_record_available values detected.")

# Do not silently accept invalid numeric predictors.
for column in NUMERIC_FEATURES:
    df[column] = pd.to_numeric(df[column], errors="coerce")

if df[ALL_FEATURES].isna().any().any():
    raise ValueError("Missing values detected in model predictors.")

if not np.isfinite(
    df[NUMERIC_FEATURES].to_numpy(dtype=float)
).all():
    raise ValueError("Infinite numeric predictor values detected.")

# Confirm unique observation key.
key_columns = ["service_date", "hour", "gtfs_route_id"]

if df.duplicated(key_columns).any():
    raise ValueError("Duplicate route/date/hour observations detected.")


# ============================================================
# CHRONOLOGICAL TRAIN / TEST SPLIT
# ============================================================

train = df[
    df["service_date"] <= TRAIN_END_DATE
].copy()

test = df[
    df["service_date"] >= TEST_START_DATE
].copy()

if train.empty or test.empty:
    raise ValueError("Training or testing split is empty.")

if train["service_date"].max() >= test["service_date"].min():
    raise ValueError("Chronological split overlap detected.")

X_train = train[ALL_FEATURES]
X_test = test[ALL_FEATURES]

y_train = train[TARGET].to_numpy(dtype=float)
y_test = test[TARGET].to_numpy(dtype=float)

train_routes = set(train["gtfs_route_id"])
test_routes = set(test["gtfs_route_id"])

unseen_route_mask = ~test["gtfs_route_id"].isin(train_routes)
matched_mask = test["schedule_record_available"].eq(1)
unmatched_mask = ~matched_mask

print("\n========== CHRONOLOGICAL SPLIT ==========")
print("Training rows:", len(train))
print("Testing rows:", len(test))
print("Training dates:", train["service_date"].min(), "to", train["service_date"].max())
print("Testing dates:", test["service_date"].min(), "to", test["service_date"].max())
print("Training routes:", len(train_routes))
print("Testing routes:", len(test_routes))
print("Unseen test route observations:", int(unseen_route_mask.sum()))
print("Unique unseen test routes:", int(test.loc[unseen_route_mask, "gtfs_route_id"].nunique()))


# ============================================================
# HISTORICAL ROUTE + HOUR BASELINE
# ============================================================

print("\nCalculating historical route/hour baseline...")

route_hour_mean = train.groupby(
    ["gtfs_route_id", "hour"]
)[TARGET].mean()

route_mean = train.groupby(
    "gtfs_route_id"
)[TARGET].mean()

hour_mean = train.groupby(
    "hour"
)[TARGET].mean()

global_mean = float(train[TARGET].mean())

test_keys = pd.MultiIndex.from_frame(
    test[["gtfs_route_id", "hour"]]
)

baseline_predictions = pd.Series(
    test_keys.map(route_hour_mean),
    index=test.index,
    dtype=float,
)

baseline_predictions = baseline_predictions.fillna(
    test["gtfs_route_id"].map(route_mean)
)

baseline_predictions = baseline_predictions.fillna(
    test["hour"].map(hour_mean)
)

baseline_predictions = baseline_predictions.fillna(global_mean)

baseline_predictions = baseline_predictions.to_numpy(dtype=float)


# ============================================================
# WEEKDAY / WEEKEND CALENDAR BASELINE
# ============================================================

print("\nCalculating weekday/weekend calendar baseline...")

calendar_group_columns = [
    "gtfs_route_id",
    "hour",
    "is_weekend",
]

calendar_history = train.groupby(
    calendar_group_columns
)[TARGET].agg(["mean", "count"])

eligible_calendar_history = calendar_history[
    calendar_history["count"] >= CALENDAR_MIN_HISTORY
]

calendar_test_keys = pd.MultiIndex.from_frame(
    test[calendar_group_columns]
)

calendar_baseline_series = pd.Series(
    calendar_test_keys.map(eligible_calendar_history["mean"]),
    index=test.index,
    dtype=float,
)

# Fall back to the original route/hour baseline whenever
# the weekday/weekend group has fewer than 3 observations.
calendar_baseline_series = calendar_baseline_series.fillna(
    pd.Series(baseline_predictions, index=test.index)
)

calendar_baseline_predictions = (
    calendar_baseline_series.to_numpy(dtype=float)
)

calendar_specific_count = int(
    calendar_test_keys.isin(eligible_calendar_history.index).sum()
)

calendar_fallback_count = int(
    len(test) - calendar_specific_count
)

print("Calendar history threshold:", CALENDAR_MIN_HISTORY)
print("Calendar-specific predictions:", calendar_specific_count)
print("Fallback predictions:", calendar_fallback_count)
print(
    "Calendar-specific coverage:",
    f"{calendar_specific_count / len(test) * 100:.2f}%"
)


# ============================================================
# PREPROCESSING
# ============================================================

preprocessor = ColumnTransformer(
    transformers=[
        (
            "categorical",
            OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=True,
            ),
            CATEGORICAL_FEATURES,
        ),
        (
            "numeric",
            "passthrough",
            NUMERIC_FEATURES,
        ),
    ],
    remainder="drop",
)


# Log-transform the target during fitting. Predictions are
# automatically converted back to passenger-count units.
def make_model(estimator):
    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("regressor", estimator),
    ])

    return TransformedTargetRegressor(
        regressor=pipeline,
        func=np.log1p,
        inverse_func=np.expm1,
    )


# ============================================================
# MODEL DEFINITIONS
# ============================================================

models = {
    "Random Forest": make_model(
        RandomForestRegressor(
            n_estimators=250,
            max_depth=18,
            min_samples_split=5,
            min_samples_leaf=3,
            max_features=0.8,
            random_state=42,
            n_jobs=-1,
        )
    ),

    "XGBoost": make_model(
        XGBRegressor(
            objective="reg:squarederror",
            n_estimators=400,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            reg_lambda=5,
            tree_method="hist",
            random_state=42,
            n_jobs=4,
            verbosity=0,
        )
    ),
}


# ============================================================
# TRAIN AND PREDICT
# ============================================================

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

predictions = pd.DataFrame({
    "service_date": test["service_date"].dt.strftime("%Y-%m-%d"),
    "hour": test["hour"].to_numpy(),
    "gtfs_route_id": test["gtfs_route_id"].astype(int).to_numpy(),
    "agency_name": test["agency_name"].to_numpy(),
    "actual_recorded_passengers": y_test,
    "schedule_record_available": matched_mask.to_numpy(),
    "unseen_route": unseen_route_mask.to_numpy(),
    "baseline_route_hour": baseline_predictions,
    "baseline_weekday_weekend": calendar_baseline_predictions,
})

all_metric_rows = []

print("\n========== BASELINE EVALUATION ==========")

evaluation_subsets = [
    ("all_test_rows", np.ones(len(test), dtype=bool)),
    ("schedule_matched", matched_mask.to_numpy()),
    ("schedule_unmatched", unmatched_mask.to_numpy()),
    ("unseen_routes", unseen_route_mask.to_numpy()),
]

for baseline_name, baseline_values in [
    ("Route-hour historical baseline", baseline_predictions),
    ("Weekday-weekend calendar baseline", calendar_baseline_predictions),
]:
    for subset_name, mask in evaluation_subsets:
        add_metric_rows(
            all_metric_rows,
            baseline_name,
            y_test[mask],
            baseline_values[mask],
            subset_name,
        )


# ============================================================
# TRAIN MACHINE LEARNING MODELS
# ============================================================

for model_name, model in models.items():
    print(f"\n========== TRAINING {model_name.upper()} ==========")

    model.fit(X_train, y_train)

    model_predictions = np.asarray(
        model.predict(X_test),
        dtype=float,
    )

    model_predictions = np.maximum(model_predictions, 0)

    predictions[
        f"{model_name.lower().replace(' ', '_')}_prediction"
    ] = model_predictions

    joblib.dump(
        model,
        MODEL_DIR / f"{model_name.lower().replace(' ', '_')}_passenger_model.joblib",
    )

    print("Model saved.")

    for subset_name, mask in evaluation_subsets:
        add_metric_rows(
            all_metric_rows,
            model_name,
            y_test[mask],
            model_predictions[mask],
            subset_name,
        )


# ============================================================
# SAVE RESULTS
# ============================================================

metrics_df = pd.DataFrame(all_metric_rows)

metrics_path = OUTPUT_DIR / "passenger_model_evaluation_metrics.csv"
predictions_path = OUTPUT_DIR / "passenger_model_test_predictions.csv"

metrics_df.to_csv(metrics_path, index=False)
predictions.to_csv(predictions_path, index=False)

metadata = {
    "project": "RouteRanker",
    "dataset": "Delhi DTC and DIMTS ticket observations",
    "target": TARGET,
    "target_interpretation": (
        "Recorded passengers from ticketing transactions; "
        "not necessarily a complete count of all boardings."
    ),
    "training_start": str(train["service_date"].min().date()),
    "training_end": str(train["service_date"].max().date()),
    "testing_start": str(test["service_date"].min().date()),
    "testing_end": str(test["service_date"].max().date()),
    "training_rows": int(len(train)),
    "testing_rows": int(len(test)),
    "training_route_count": int(len(train_routes)),
    "testing_route_count": int(len(test_routes)),
    "unseen_test_route_observation_count": int(unseen_route_mask.sum()),
    "unseen_test_route_count": int(test.loc[unseen_route_mask, "gtfs_route_id"].nunique()),
    "features": ALL_FEATURES,
    "excluded_predictors": [
        "ticket_records",
        "recorded_passengers",
        "contributing_service_day_offsets",
        "service_date",
    ],
    "missing_ticket_observations_treated_as_zero": False,
    "schedule_unavailable_rows_retained": True,
    "calendar_baseline": {
        "grouping": [
            "gtfs_route_id",
            "hour",
            "is_weekend",
        ],
        "minimum_training_observations": CALENDAR_MIN_HISTORY,
        "fallback": "route_hour_historical_baseline",
        "calendar_specific_test_predictions": calendar_specific_count,
        "fallback_test_predictions": calendar_fallback_count,
    },
    "random_seed": 42,
}

with open(
    OUTPUT_DIR / "passenger_model_metadata.json",
    "w",
    encoding="utf-8",
) as file:
    json.dump(metadata, file, indent=4)


# ============================================================
# FINAL REPORT
# ============================================================

print("\n========== FINAL MODEL COMPARISON ==========")

print(
    metrics_df.to_string(
        index=False,
        float_format=lambda value: f"{value:.4f}",
    )
)

print("\nSaved metrics:", metrics_path)
print("Saved predictions:", predictions_path)
print("Saved metadata:", OUTPUT_DIR / "passenger_model_metadata.json")
print("Saved models:", MODEL_DIR)

print("\nTraining completed.")
