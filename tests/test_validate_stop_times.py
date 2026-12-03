import pandas as pd
import pytest

from validate_stop_times import to_seconds, validate


@pytest.mark.parametrize(
    "value, expected",
    [
        ("08:30:15", 30615),
        ("25:10:00", 90600),
        ("00:00:00", 0),
    ],
)
def test_to_seconds_valid_values(value, expected):
    assert to_seconds(value) == expected


@pytest.mark.parametrize(
    "value",
    ["12:60:00", "12:30:60", "12:30", "invalid", None, -1],
)
def test_to_seconds_invalid_values(value):
    assert to_seconds(value) is None


def write_stop_times(folder, rows):
    pd.DataFrame(rows).to_csv(folder / "stop_times.txt", index=False)


def test_validate_detects_midnight_rollover(tmp_path, capsys):
    write_stop_times(tmp_path, [
        {
            "trip_id": "T1",
            "stop_sequence": "1",
            "stop_id": "S1",
            "arrival_time": "23:50:00",
            "departure_time": "23:55:00",
        },
        {
            "trip_id": "T1",
            "stop_sequence": "2",
            "stop_id": "S2",
            "arrival_time": "00:10:00",
            "departure_time": "00:15:00",
        },
    ])

    validate(tmp_path)
    output = capsys.readouterr().out

    assert "Detected midnight rollovers: 1" in output
    assert "Remaining arrival-order violations: 0" in output
    assert "Remaining departure-order violations: 0" in output


def test_validate_detects_invalid_time_format(tmp_path, capsys):
    write_stop_times(tmp_path, [
        {
            "trip_id": "T1",
            "stop_sequence": "1",
            "stop_id": "S1",
            "arrival_time": "invalid",
            "departure_time": "08:05:00",
        },
    ])

    validate(tmp_path)
    output = capsys.readouterr().out

    assert "Invalid arrival/departure formats: 1 / 0" in output


def test_validate_detects_duplicate_trip_sequence(tmp_path, capsys):
    write_stop_times(tmp_path, [
        {
            "trip_id": "T1",
            "stop_sequence": "1",
            "stop_id": "S1",
            "arrival_time": "08:00:00",
            "departure_time": "08:05:00",
        },
        {
            "trip_id": "T1",
            "stop_sequence": "1",
            "stop_id": "S2",
            "arrival_time": "08:10:00",
            "departure_time": "08:15:00",
        },
    ])

    validate(tmp_path)
    output = capsys.readouterr().out

    assert "Duplicate trip/sequence pairs: 1" in output


def test_validate_reports_missing_required_columns(tmp_path, capsys):
    pd.DataFrame({
        "trip_id": ["T1"],
        "stop_sequence": ["1"],
    }).to_csv(tmp_path / "stop_times.txt", index=False)

    validate(tmp_path)
    output = capsys.readouterr().out

    assert "Missing columns:" in output
    assert "arrival_time" in output
    assert "departure_time" in output


def test_validate_detects_non_midnight_time_decrease(tmp_path, capsys):
    write_stop_times(tmp_path, [
        {
            "trip_id": "T1",
            "stop_sequence": "1",
            "stop_id": "S1",
            "arrival_time": "10:00:00",
            "departure_time": "10:05:00",
        },
        {
            "trip_id": "T1",
            "stop_sequence": "2",
            "stop_id": "S2",
            "arrival_time": "09:00:00",
            "departure_time": "09:05:00",
        },
    ])

    validate(tmp_path)
    output = capsys.readouterr().out

    assert "Remaining arrival-order violations: 1" in output


def test_validate_reports_invalid_stop_sequence(tmp_path, capsys):
    write_stop_times(tmp_path, [
        {
            "trip_id": "T1",
            "stop_sequence": "not-a-number",
            "stop_id": "S1",
            "arrival_time": "08:00:00",
            "departure_time": "08:05:00",
        },
    ])

    validate(tmp_path)
    output = capsys.readouterr().out

    assert "Invalid stop sequences: 1" in output
