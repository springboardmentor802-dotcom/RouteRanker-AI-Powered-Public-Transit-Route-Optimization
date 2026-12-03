import numpy as np
import pandas as pd
import pytest

import preprocess_data


@pytest.fixture
def setup_output_dir(tmp_path, monkeypatch):
    output_dir = tmp_path / "processed_data"
    output_dir.mkdir()
    monkeypatch.setattr(preprocess_data, "DATA_DIR", output_dir)
    return output_dir


def create_input(tmp_path, filename="delhi_route_features.csv", **overrides):
    data = {
        "route_id": [f"R{i}" for i in range(20)],
        "mean_trips": [float(i + 1) for i in range(20)],
        "route_type": [0, 1] * 10,
        "trips_missing_endpoint_time": [0] * 20,
    }
    data.update(overrides)
    input_file = tmp_path / filename
    pd.DataFrame(data).to_csv(input_file, index=False)
    return input_file


def test_preprocess_creates_train_and_validation_files(
    tmp_path, setup_output_dir
):
    input_file = create_input(tmp_path)

    preprocess_data.preprocess_dataset(input_file)

    train_file = setup_output_dir / "delhi_train_features.csv"
    val_file = setup_output_dir / "delhi_validation_features.csv"

    assert train_file.exists()
    assert val_file.exists()

    train = pd.read_csv(train_file)
    val = pd.read_csv(val_file)

    assert len(train) == 16
    assert len(val) == 4


def test_preprocess_prevents_route_id_overlap(
    tmp_path, setup_output_dir
):
    input_file = create_input(tmp_path)

    preprocess_data.preprocess_dataset(input_file)

    train = pd.read_csv(setup_output_dir / "delhi_train_features.csv")
    val = pd.read_csv(setup_output_dir / "delhi_validation_features.csv")

    assert set(train["route_id"]).isdisjoint(set(val["route_id"]))


def test_preprocess_excludes_route_id_and_diagnostic_features(
    tmp_path, setup_output_dir
):
    input_file = create_input(tmp_path)

    preprocess_data.preprocess_dataset(input_file)

    train = pd.read_csv(setup_output_dir / "delhi_train_features.csv")

    assert "route_id" in train.columns
    assert "mean_trips" in train.columns
    assert "trips_missing_endpoint_time" not in train.columns
    assert "route_type_0" in train.columns
    assert "route_type_1" in train.columns


def test_preprocess_handles_missing_and_infinite_values(
    tmp_path, setup_output_dir
):
    input_file = create_input(
        tmp_path,
        mean_trips=[
            1.0, 2.0, np.nan, np.inf, 5.0,
            6.0, 7.0, 8.0, 9.0, 10.0,
            11.0, 12.0, 13.0, 14.0, 15.0,
            16.0, 17.0, 18.0, 19.0, 20.0,
        ],
    )

    preprocess_data.preprocess_dataset(input_file)

    for filename in [
        "delhi_train_features.csv",
        "delhi_validation_features.csv",
    ]:
        result = pd.read_csv(setup_output_dir / filename)
        assert not result.isna().any().any()
        assert np.isfinite(result.select_dtypes(include="number")).all().all()


def test_preprocess_rejects_missing_route_id(tmp_path):
    input_file = tmp_path / "missing_id.csv"
    pd.DataFrame({"mean_trips": [1, 2, 3]}).to_csv(
        input_file, index=False
    )

    with pytest.raises(ValueError, match="Missing required route_id"):
        preprocess_data.preprocess_dataset(input_file)


def test_preprocess_rejects_empty_dataset(tmp_path):
    input_file = tmp_path / "empty.csv"
    pd.DataFrame({"route_id": [], "mean_trips": []}).to_csv(
        input_file, index=False
    )

    with pytest.raises(ValueError, match="Dataset is empty"):
        preprocess_data.preprocess_dataset(input_file)


def test_preprocess_rejects_missing_route_ids(tmp_path):
    input_file = tmp_path / "null_ids.csv"
    pd.DataFrame({
        "route_id": ["R1", None, "R3"],
        "mean_trips": [1, 2, 3],
    }).to_csv(input_file, index=False)

    with pytest.raises(ValueError, match="route_id contains missing values"):
        preprocess_data.preprocess_dataset(input_file)


def test_preprocess_rejects_duplicate_route_ids(tmp_path):
    input_file = tmp_path / "duplicate_ids.csv"
    pd.DataFrame({
        "route_id": ["R1", "R1", "R3"],
        "mean_trips": [1, 2, 3],
    }).to_csv(input_file, index=False)

    with pytest.raises(ValueError, match="Duplicate route IDs"):
        preprocess_data.preprocess_dataset(input_file)


def test_preprocess_rejects_no_usable_features(tmp_path):
    input_file = tmp_path / "no_features.csv"
    pd.DataFrame({
        "route_id": ["R1", "R2", "R3"],
        "trips_missing_endpoint_time": [1, 2, 3],
    }).to_csv(input_file, index=False)

    with pytest.raises(ValueError, match="No usable features remain"):
        preprocess_data.preprocess_dataset(input_file)
