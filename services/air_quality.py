
import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def get_coordinates(city):
    response = requests.get(
        GEOCODING_URL,
        params={
            "name": city.strip(),
            "count": 5,
            "language": "en",
            "format": "json"
        },
        timeout=15
    )

    response.raise_for_status()
    return response.json().get("results", [])


def get_air_quality(latitude, longitude):
    response = requests.get(
        AIR_QUALITY_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": (
                "us_aqi,pm2_5,pm10,carbon_monoxide,"
                "nitrogen_dioxide,ozone,sulphur_dioxide"
            ),
            "hourly": "us_aqi,pm2_5,pm10",
            "forecast_days": 3,
            "timezone": "auto"
        },
        timeout=20
    )

    response.raise_for_status()
    return response.json()


def classify_aqi(aqi):
    if aqi is None:
        return "Unavailable", "#94A3B8"

    elif aqi <= 50:
        return "Good", "#22C55E"

    elif aqi <= 100:
        return "Moderate", "#EAB308"

    elif aqi <= 150:
        return "Unhealthy for Sensitive Groups", "#F97316"

    elif aqi <= 200:
        return "Unhealthy", "#EF4444"

    elif aqi <= 300:
        return "Very Unhealthy", "#9333EA"

    else:
        return "Hazardous", "#881337"
