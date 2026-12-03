import numpy as np
import pandas as pd
import pytest

from predict_new_routes import (
    prepare_raw_features,
    reconstruct_training_parameters,
)


def test_prepare_raw_features_selects_numeric_and_route_type():
    df = pd.DataFrame({
        "route_id": ["R1", "R2"],
        "mean_trip_duration_minutes": [30.0, 45.0],
        "route_type": ["bus", "tram"],
        "description": ["A", "B"],
        "mean_scheduled_trips_per_active_service_day": [10, 20],
        "trips_missing_endpoint_time": [1, 2],
    })

    result = prepare_raw_features(df)

    assert result.columns.tolist() == [
        "mean_trip_duration_minutes",
        "route_type",
    ]


def test_prepare_raw_features_rejects_missing_route_id():
    with pytest.raises(ValueError, match="route_id"):
        prepare_raw_features(pd.DataFrame({"duration": [10]}))


def test_prepare_raw_features_rejects_empty_input():
    with pytest.raises(ValueError, match="empty"):
        prepare_raw_features(pd.DataFrame(columns=["route_id", "duration"]))


def test_prepare_raw_features_rejects_null_route_ids():
    df = pd.DataFrame({
        "route_id": ["R1", None],
        "duration": [10, 20],
    })

    with pytest.raises(ValueError, match="Missing route_id"):
        prepare_raw_features(df)


def test_prepare_raw_features_rejects_duplicate_route_ids():
    df = pd.DataFrame({
        "route_id": ["R1", "R1"],
        "duration": [10, 20],
    })

    with pytest.raises(ValueError, match="Duplicate route_id"):
        prepare_raw_features(df)


def test_prepare_raw_features_converts_infinity_to_missing():
    df = pd.DataFrame({
        "route_id": ["R1", "R2", "R3"],
        "duration": [10.0, np.inf, -np.inf],
    })

    result = prepare_raw_features(df)

    assert result["duration"].iloc[0] == 10.0
    assert result["duration"].iloc[1:].isna().all()


def test_reconstruct_training_parameters_returns_encoded_columns(tmp_path):
    reference = pd.DataFrame({
        "route_id": [f"R{i}" for i in range(20)],
        "duration": [float(i + 10) for i in range(20)],
        "route_type": ["bus", "tram"] * 10,
        "mean_scheduled_trips_per_active_service_day": [i + 1 for i in range(20)],
    })

    reference_file = tmp_path / "reference.csv"
    reference.to_csv(reference_file, index=False)

    columns, medians, means, stds = reconstruct_training_parameters(
        reference_file,
        ["duration", "route_type_bus"],
    )

    assert "duration" in columns
    assert "route_type_bus" in columns
    assert "route_type_tram" in columns
    assert "mean_scheduled_trips_per_active_service_day" not in columns
    assert medians.notna().all()
    assert np.isfinite(means.to_numpy()).all()
    assert np.isfinite(stds.to_numpy()).all()
    assert (stds > 0).all()


def test_reconstruct_training_parameters_rejects_unavailable_model_feature(tmp_path):
    reference = pd.DataFrame({
        "route_id": [f"R{i}" for i in range(20)],
        "duration": [float(i + 10) for i in range(20)],
    })

    reference_file = tmp_path / "reference.csv"
    reference.to_csv(reference_file, index=False)

    with pytest.raises(ValueError, match="Model features unavailable"):
        reconstruct_training_parameters(
            reference_file,
            ["feature_not_present"],
        )

def _configure_prediction_test(tmp_path, monkeypatch, metadata):
    import json
    import predict_new_routes as prediction_module

    model_dir = tmp_path / "models"
    data_dir = tmp_path / "data"
    model_dir.mkdir()
    data_dir.mkdir()

    (model_dir / "sample_metadata.json").write_text(
        json.dumps(metadata), encoding="utf-8"
    )
    (model_dir / "sample_xgboost.json").write_text(
        "placeholder", encoding="utf-8"
    )
    pd.DataFrame({
        "route_id": [f"R{i}" for i in range(20)],
        "duration": [float(i + 10) for i in range(20)],
        "route_type": ["bus", "tram"] * 10,
    }).to_csv(data_dir / "sample_route_features.csv", index=False)

    monkeypatch.setattr(prediction_module, "MODEL_DIR", model_dir)
    monkeypatch.setattr(prediction_module, "DATA_DIR", data_dir)

    return prediction_module


def test_predict_rejects_target_leakage(tmp_path, monkeypatch):
    module = _configure_prediction_test(
        tmp_path,
        monkeypatch,
        {
            "features": [
                "mean_scheduled_trips_per_active_service_day",
                "duration",
            ]
        },
    )

    input_file = tmp_path / "new_routes.csv"
    pd.DataFrame({"route_id": ["N1"], "duration": [20.0]}).to_csv(
        input_file, index=False
    )

    with pytest.raises(ValueError, match="Target leakage"):
        module.predict("sample", input_file)


def test_predict_rejects_missing_required_raw_features(tmp_path, monkeypatch):
    module = _configure_prediction_test(
        tmp_path,
        monkeypatch,
        {"features": ["duration", "missing_feature"]},
    )

    input_file = tmp_path / "new_routes.csv"
    pd.DataFrame({"route_id": ["N1"], "duration": [20.0]}).to_csv(
        input_file, index=False
    )

    with pytest.raises(ValueError, match="Required input features missing"):
        module.predict("sample", input_file)


def test_predict_requires_route_type_for_one_hot_model(tmp_path, monkeypatch):
    module = _configure_prediction_test(
        tmp_path,
        monkeypatch,
        {"features": ["duration", "route_type_bus"]},
    )

    input_file = tmp_path / "new_routes.csv"
    pd.DataFrame({"route_id": ["N1"], "duration": [20.0]}).to_csv(
        input_file, index=False
    )

    with pytest.raises(ValueError, match="requires route_type"):
        module.predict("sample", input_file)


def test_predict_rejects_missing_model_artifacts(tmp_path, monkeypatch):
    import predict_new_routes as prediction_module

    empty_models = tmp_path / "empty_models"
    empty_data = tmp_path / "empty_data"
    empty_models.mkdir()
    empty_data.mkdir()

    monkeypatch.setattr(prediction_module, "MODEL_DIR", empty_models)
    monkeypatch.setattr(prediction_module, "DATA_DIR", empty_data)

    input_file = tmp_path / "new_routes.csv"
    pd.DataFrame({"route_id": ["N1"], "duration": [20.0]}).to_csv(
        input_file, index=False
    )

    with pytest.raises(FileNotFoundError, match="Required file not found"):
        prediction_module.predict("sample", input_file)
