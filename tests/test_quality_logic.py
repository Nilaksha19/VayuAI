"""Deterministic tests for production logic; no network or credentials required."""

import pandas as pd
import pytest

from modules.quality_logic import (
    activity_options,
    best_window,
    classify_aqi,
    emission_scenario,
    fallback_plan,
    forecast_frame,
    normalise_aqi,
    precaution,
    validate_coordinates,
)


@pytest.mark.parametrize(
    "value, expected",
    [
        (0, "Good"),
        (50, "Good"),
        (51, "Moderate"),
        (100, "Moderate"),
        (101, "Unhealthy for Sensitive Groups"),
        (150, "Unhealthy for Sensitive Groups"),
        (151, "Unhealthy"),
        (200, "Unhealthy"),
        (201, "Very Unhealthy"),
        (300, "Very Unhealthy"),
        (301, "Hazardous"),
        (500, "Hazardous"),
    ],
)
def test_aqi_boundaries(value, expected):
    assert classify_aqi(value)[0] == expected


@pytest.mark.parametrize(
    "value", [None, -1, float("nan"), float("inf"), float("-inf"), "bad", True]
)
def test_invalid_aqi(value):
    assert normalise_aqi(value) is None
    assert classify_aqi(value)[0] == "Unavailable"
    assert "official" in precaution(value)


@pytest.mark.parametrize(
    "data",
    [
        {},
        None,
        {"hourly": {}},
        {"hourly": {"us_aqi": [50]}},
        {"hourly": {"time": ["2026-11-28"], "us_aqi": [1, 2]}},
    ],
)
def test_missing_or_malformed_forecasts(data):
    result = forecast_frame(data)
    assert result.empty
    assert list(result.columns) == ["time", "us_aqi", "pm2_5", "pm10"]
    assert best_window(result) is None


@pytest.fixture
def forecast():
    return forecast_frame(
        {
            "current": {"time": "2026-11-28T07:00"},
            "hourly": {
                "time": [
                    "2026-11-28T09:00",
                    "2026-11-28T06:00",
                    "invalid",
                    "2026-11-28T07:00",
                    "2026-11-28T08:00",
                    "2026-11-28T20:00",
                ],
                "us_aqi": [90, 1, 2, 180, 100, 10],
            },
        }
    )


def test_forecast_sorted_and_past_removed(forecast):
    assert forecast["time"].is_monotonic_increasing
    assert list(forecast.us_aqi) == [180, 100, 90, 10]
    assert forecast.pm2_5.isna().all()


def test_forecast_best_daytime(forecast):
    assert best_window(forecast).us_aqi == 90


def test_forecast_preferred_hours(forecast):
    assert best_window(forecast, 7, 8).us_aqi == 100
    assert best_window(forecast, 20, 21).us_aqi == 10
    assert best_window(forecast, 10, 11) is None


def test_invalid_activity_range(forecast):
    with pytest.raises(ValueError):
        activity_options(forecast, 20, 8)


def test_forecast_limit():
    data = {
        "hourly": {
            "time": pd.date_range("2026-11-28", periods=72, freq="h")
            .astype(str)
            .tolist(),
            "us_aqi": [100] * 72,
        }
    }
    assert len(forecast_frame(data)) == 48


def test_forecast_invalid_values():
    data = {
        "hourly": {
            "time": pd.date_range("2026-11-28 07:00", periods=4, freq="h")
            .astype(str)
            .tolist(),
            "us_aqi": [-1, "unknown", float("inf"), 123],
        }
    }
    frame = forecast_frame(data)
    assert frame.us_aqi.isna().sum() == 3
    assert best_window(frame).us_aqi == 123


@pytest.mark.parametrize(
    "lat,lon",
    [(91, 0), (0, 181), (-91, 0), (0, -181), (float("nan"), 1), (0, float("inf"))],
)
def test_invalid_coordinates(lat, lon):
    with pytest.raises(ValueError):
        validate_coordinates(lat, lon)


def test_valid_coordinates():
    assert validate_coordinates(22.5726, 88.3639) == (22.573, 88.364)
    assert validate_coordinates(-90, 180) == (-90, 180)


@pytest.mark.parametrize(
    "inputs, expected",
    [
        ((20, 5, 0.18, 0.08), (18, 8, 10)),
        ((20, 5, 0.08, 0.18), (8, 18, -10)),
        ((0, 5, 0.18, 0.08), (0, 0, 0)),
        ((20, 5, 0.18, 0.18), (18, 18, 0)),
        ((20, 5, 0.18, 0), (18, 0, 18)),
    ],
)
def test_emissions(inputs, expected):
    assert emission_scenario(*inputs) == pytest.approx(expected)


@pytest.mark.parametrize(
    "inputs",
    [
        (-1, 5, 0.18, 0.08),
        (20, 8, 0.18, 0.08),
        (20, 5, -0.1, 0.08),
        (20, 5, 0.18, float("nan")),
    ],
)
def test_invalid_emissions(inputs):
    with pytest.raises(ValueError):
        emission_scenario(*inputs)


def test_fallback_without_data():
    result = fallback_plan(None, {"household": [], "transport": "Private car"}, None)
    assert "not AI-generated" in result
    assert "No suitable forecast" in result
    assert "carpooling" in result


def test_fallback_with_sensitive_household(forecast):
    result = fallback_plan(
        217,
        {"household": ["Children"], "transport": "Public transport"},
        best_window(forecast),
    )
    assert "not a guarantee" in result
    assert "clinician" in result
    assert "90" in result


@pytest.mark.parametrize(
    "value, phrase",
    [
        (35, "Monitor changing"),
        (125, "Sensitive people"),
        (175, "Reduce prolonged"),
        (250, "Avoid strenuous"),
        (350, "Avoid outdoor"),
    ],
)
def test_precaution_severity(value, phrase):
    assert phrase in precaution(value)
