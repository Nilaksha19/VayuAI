"""Pure decision-support functions shared by the Streamlit UI and tests."""

import math

import pandas as pd


def normalise_aqi(value):
    """Accept finite, nonnegative numeric AQI; reject unavailable/invalid values."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and number >= 0 else None


def classify_aqi(aqi):
    aqi = normalise_aqi(aqi)
    if aqi is None:
        return "Unavailable", "#475569"
    for upper, label, color in [
        (50, "Good", "#166534"),
        (100, "Moderate", "#854d0e"),
        (150, "Unhealthy for Sensitive Groups", "#9a3412"),
        (200, "Unhealthy", "#b91c1c"),
        (300, "Very Unhealthy", "#7e22ce"),
    ]:
        if aqi <= upper:
            return label, color
    return "Hazardous", "#881337"


def forecast_frame(data):
    """Normalise hourly model data; preserve local wall time and reject invalid readings."""
    columns = ["time", "us_aqi", "pm2_5", "pm10"]
    empty = pd.DataFrame(columns=columns)
    if not isinstance(data, dict) or not data.get("hourly"):
        return empty
    try:
        frame = pd.DataFrame(data["hourly"])
        if "time" not in frame:
            return empty
        frame["time"] = pd.to_datetime(frame["time"], errors="coerce")
        for col in columns[1:]:
            numbers = (
                pd.to_numeric(frame[col], errors="coerce")
                if col in frame
                else pd.Series(float("nan"), index=frame.index)
            )
            frame[col] = numbers.where(
                numbers.map(lambda v: pd.notna(v) and math.isfinite(v) and v >= 0)
            )
        current = data.get("current") or {}
        start = pd.to_datetime(current.get("time"), errors="coerce")
        frame = (
            frame.dropna(subset=["time"]).sort_values("time").drop_duplicates("time")
        )
        if pd.notna(start):
            frame = frame[frame["time"] >= start]
        return frame[columns].head(48).reset_index(drop=True)
    except (ValueError, TypeError, AttributeError, OverflowError):
        return empty


def activity_options(frame, start=7, end=19):
    """Filter the first 24 forecast hours to the requested local time range."""
    if not 0 <= start <= end <= 23:
        raise ValueError("Invalid activity hours")
    if frame.empty:
        return frame.copy()
    rows = frame.head(24).dropna(subset=["us_aqi"]).copy()
    return rows[rows["time"].dt.hour.between(start, end)]


def best_window(frame, start=7, end=19):
    rows = activity_options(frame, start, end)
    return None if rows.empty else rows.loc[rows["us_aqi"].idxmin()]


def validate_coordinates(latitude, longitude):
    """Validate and round coordinates to limit precision sent to the API."""
    lat, lon = float(latitude), float(longitude)
    if not (
        math.isfinite(lat)
        and math.isfinite(lon)
        and -90 <= lat <= 90
        and -180 <= lon <= 180
    ):
        raise ValueError("Invalid coordinates")
    return round(lat, 3), round(lon, 3)


def emission_scenario(distance, days, baseline_factor, alternative_factor):
    """Return weekly baseline, alternative and savings in kg CO2."""
    if (
        any(
            not math.isfinite(v) or v < 0
            for v in (distance, days, baseline_factor, alternative_factor)
        )
        or days > 7
    ):
        raise ValueError("Invalid emission assumptions")
    before = distance * days * baseline_factor
    after = distance * days * alternative_factor
    return before, after, before - after


def precaution(aqi):
    aqi = normalise_aqi(aqi)
    if aqi is None:
        return (
            "Check official local air quality reports before planning outdoor activity."
        )
    if aqi > 300:
        return "Avoid outdoor physical activity. Stay in cleaner indoor air where possible."
    if aqi > 200:
        return "Avoid strenuous outdoor activity; sensitive people should avoid outdoor physical activity where possible."
    if aqi > 150:
        return "Reduce prolonged or heavy outdoor exertion; sensitive people should avoid it."
    if aqi > 100:
        return "Sensitive people should reduce prolonged or heavy outdoor exertion."
    return "Monitor changing conditions and personal symptoms; sensitive people may need additional precautions."


def fallback_plan(aqi, profile, window):
    line = "No suitable forecast window is available."
    if window is not None:
        line = f"Lowest predicted daytime AQI in the next 24 hours: {window['us_aqi']:.0f} at {window['time']:%a, %I:%M %p}. This is not a guarantee of safe air."
    family = (
        "For children, older adults or respiratory-sensitive members, prioritise cleaner indoor air and follow existing clinician advice."
        if profile["household"]
        else "Check whether anyone in your household is particularly sensitive to pollution."
    )
    commute = (
        "Consider public transport or carpooling when practical; reduce unnecessary trips and idling."
        if profile["transport"] in ["Private car", "Motorcycle"]
        else "Continue lower-emission transport where practical, but avoid prolonged outdoor exertion in unhealthy air."
    )
    return f"### Basic clean-air plan (rule-based, not AI-generated)\n\n- **Exposure:** {precaution(aqi)}\n- **Timing:** {line}\n- **Commute:** {commute} This can reduce vehicle emissions.\n- **Home:** Avoid indoor smoking and unnecessary combustion; damp-clean dust; maintain necessary cooking ventilation.\n- **Family:** {family}\n\nThese steps may reduce exposure or emissions; actual effects vary."
