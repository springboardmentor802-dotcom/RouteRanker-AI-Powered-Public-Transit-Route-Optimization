import math

import numpy as np
import pandas as pd
import pytest

from feature_engineering import (
    read_gtfs,
    clean_ids,
    parse_time,
    parse_date,
    haversine_km,
    build_service_dates,
)


def test_read_gtfs_valid_file(tmp_path):
    file = tmp_path / "routes.txt"
    file.write_text("route_id,route_short_name\n101,10A\n", encoding="utf-8")

    result = read_gtfs(tmp_path, "routes.txt")

    assert len(result) == 1
    assert result.iloc[0]["route_id"] == "101"


def test_read_gtfs_missing_required_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_gtfs(tmp_path, "routes.txt")


def test_read_gtfs_missing_optional_file(tmp_path):
    result = read_gtfs(tmp_path, "calendar_dates.txt", required=False)

    assert result is None


def test_clean_ids_strips_whitespace_and_fills_missing_values():
    df = pd.DataFrame({
        "route_id": [" 101 ", None, " 202 "],
        "other": [" A ", " B ", " C "],
    })

    result = clean_ids(df, ["route_id"])

    assert result["route_id"].tolist() == ["101", "", "202"]
    assert result["other"].tolist() == [" A ", " B ", " C "]


@pytest.mark.parametrize(
    "value, expected",
    [
        ("08:30:15", 30615),
        ("25:10:00", 90600),
        ("00:00:00", 0),
    ],
)
def test_parse_time_valid_values(value, expected):
    assert parse_time(value) == expected


@pytest.mark.parametrize(
    "value",
    ["25:60:00", "12:30", "invalid", None],
)
def test_parse_time_invalid_values(value):
    assert math.isnan(parse_time(value))


def test_parse_date_valid_value():
    result = parse_date("20261005")

    assert result == pd.Timestamp("2026-10-05")


def test_parse_date_value_with_decimal_suffix():
    result = parse_date("20261005.0")

    assert result == pd.Timestamp("2026-10-05")


def test_parse_date_invalid_value():
    assert pd.isna(parse_date("invalid-date"))


def test_haversine_distance_one_degree_at_equator():
    result = haversine_km(0, 0, 0, 1)

    assert result == pytest.approx(111.195, abs=0.01)


def test_build_service_dates_applies_addition_and_removal():
    calendar = pd.DataFrame([{
        "service_id": "WEEKDAY",
        "start_date": "20261005",
        "end_date": "20261011",
        "monday": "1",
        "tuesday": "0",
        "wednesday": "0",
        "thursday": "0",
        "friday": "1",
        "saturday": "0",
        "sunday": "0",
    }])

    exceptions = pd.DataFrame([
        {
            "service_id": "WEEKDAY",
            "date": "20261009",
            "exception_type": 2,
        },
        {
            "service_id": "WEEKDAY",
            "date": "20261011",
            "exception_type": 1,
        },
    ])

    result = build_service_dates(calendar, exceptions)

    dates = set(result["service_date"].dt.strftime("%Y%m%d"))

    assert dates == {"20261005", "20261011"}
    assert len(result) == 2


def test_build_service_dates_supports_exceptions_only():
    exceptions = pd.DataFrame([{
        "service_id": "SPECIAL",
        "date": "20261010",
        "exception_type": 1,
    }])

    result = build_service_dates(None, exceptions)

    assert len(result) == 1
    assert result.iloc[0]["service_id"] == "SPECIAL"
    assert result.iloc[0]["service_date"] == pd.Timestamp("2026-10-10")


def test_build_service_dates_rejects_missing_exception_columns():
    exceptions = pd.DataFrame([{
        "service_id": "SPECIAL",
        "date": "20261010",
    }])

    with pytest.raises(ValueError, match="calendar_dates.txt missing columns"):
        build_service_dates(None, exceptions)
