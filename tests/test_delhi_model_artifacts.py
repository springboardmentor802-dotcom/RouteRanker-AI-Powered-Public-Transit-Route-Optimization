import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "processed_data" / "delhi_passenger_demand"

METADATA_FILE = MODEL_DIR / "passenger_model_metadata.json"
METRICS_FILE = MODEL_DIR / "passenger_model_evaluation_metrics.csv"
PREDICTIONS_FILE = MODEL_DIR / "passenger_model_test_predictions.csv"


@pytest.fixture(scope="module")
def metadata():
    return json.loads(METADATA_FILE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def metrics():
    return pd.read_csv(METRICS_FILE)


@pytest.fixture(scope="module")
def predictions():
    return pd.read_csv(PREDICTIONS_FILE)


def test_model_artifacts_exist():
    assert METADATA_FILE.is_file()
    assert METRICS_FILE.is_file()
    assert PREDICTIONS_FILE.is_file()
    assert (MODEL_DIR / "saved_models" / "random_forest_passenger_model.joblib").is_file()
    assert (MODEL_DIR / "saved_models" / "xgboost_passenger_model.joblib").is_file()


def test_metadata_has_correct_delhi_target_and_date_split(metadata):
    assert metadata["target"] == "recorded_passengers"
    assert metadata["training_start"] == "2026-10-01"
    assert metadata["training_end"] == "2026-10-24"
    assert metadata["testing_start"] == "2026-10-25"
    assert metadata["testing_end"] == "2026-10-31"
    assert metadata["training_rows"] == 149726
    assert metadata["testing_rows"] == 45064


def test_metadata_excludes_target_and_leakage_columns(metadata):
    assert "recorded_passengers" not in metadata["features"]
    assert "ticket_records" not in metadata["features"]
    assert "recorded_passengers" in metadata["excluded_predictors"]
    assert "service_date" in metadata["excluded_predictors"]


def test_prediction_file_has_expected_rows_and_unique_keys(predictions):
    assert len(predictions) == 45064
    assert not predictions.duplicated(
        ["service_date", "hour", "gtfs_route_id"]
    ).any()


def test_predictions_have_valid_values(predictions):
    assert predictions.isna().sum().sum() == 0
    assert (predictions["actual_recorded_passengers"] >= 0).all()

    prediction_columns = [
        "baseline_route_hour",
        "baseline_weekday_weekend",
        "random_forest_prediction",
        "xgboost_prediction",
    ]

    for column in prediction_columns:
        values = pd.to_numeric(predictions[column], errors="raise")
        assert np.isfinite(values).all(), column
        assert (values >= 0).all(), column


def test_prediction_dates_and_coverage_counts(predictions):
    dates = pd.to_datetime(predictions["service_date"])
    assert dates.min() == pd.Timestamp("2026-10-25")
    assert dates.max() == pd.Timestamp("2026-10-31")

    assert int(predictions["schedule_record_available"].sum()) == 38568
    assert int((~predictions["schedule_record_available"]).sum()) == 6496
    assert int(predictions["unseen_route"].sum()) == 9


def test_evaluation_metrics_match_reported_calendar_baseline(metrics):
    row = metrics[
        (metrics["model"] == "Weekday-weekend calendar baseline")
        & (metrics["test_subset"] == "all_test_rows")
    ]

    assert len(row) == 1
    result = row.iloc[0]

    assert result["rows"] == 45064
    assert result["MAE"] == pytest.approx(2.336639, abs=0.000001)
    assert result["RMSE"] == pytest.approx(3.982883, abs=0.000001)
    assert result["R2"] == pytest.approx(0.797553, abs=0.000001)


def test_calendar_baseline_outperforms_ml_models_on_all_test_rows(metrics):
    all_rows = metrics[metrics["test_subset"] == "all_test_rows"]
    mae = all_rows.set_index("model")["MAE"]

    assert mae["Weekday-weekend calendar baseline"] < mae["Random Forest"]
    assert mae["Weekday-weekend calendar baseline"] < mae["XGBoost"]
