"""Weather adapter for Open-Meteo API.

Handles all interactions with Open-Meteo's geocoding and weather APIs.
Returns clean, normalized Python dictionaries.

Open-Meteo APIs:
- Geocoding: https://geocoding-api.open-meteo.com/v1/search
- Weather Forecast: https://api.open-meteo.com/v1/forecast

No API key required.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

import requests

logger = logging.getLogger(__name__)

# Open-Meteo API endpoints
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

# Weather code mapping (WMO Weather interpretation codes)
# https://open-meteo.com/en/docs
WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def _get_weather_condition(code: int) -> str:
    """Convert WMO weather code to human-readable condition."""
    return WEATHER_CODES.get(code, f"Unknown (code {code})")


def resolve_location(location: str) -> dict:
    """
    Resolve a location name to coordinates using Open-Meteo Geocoding API.

    Args:
        location: City name, "City, State", "City, Country", etc.

    Returns:
        Dict with:
        {
            "success": bool,
            "location": str,  # Formatted name
            "latitude": float,
            "longitude": float,
            "country": str,
            "admin1": str,  # State/region
            "error": str  # Only present if success=False
        }
    """
    if not location or not location.strip():
        return {
            "success": False,
            "error": "Location name is required"
        }

    try:
        response = requests.get(
            GEOCODING_URL,
            params={"name": location.strip(), "count": 1, "language": "en", "format": "json"},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()

        if not data.get("results"):
            return {
                "success": False,
                "error": f"Location '{location}' could not be resolved. Please try a different spelling or provide more detail (e.g., 'Chicago, IL')."
            }

        result = data["results"][0]
        return {
            "success": True,
            "location": result.get("name", location),
            "latitude": result["latitude"],
            "longitude": result["longitude"]
        }

    except requests.Timeout:
        return {
            "success": False,
            "error": "Location lookup timed out. Please try again."
        }
    except requests.RequestException as e:
        logger.exception(f"Failed to resolve location: {location}")
        return {
            "success": False,
            "error": f"Failed to resolve location: {str(e)}"
        }


def get_current_weather(location: str) -> dict:
    """
    Get current weather conditions for a location.

    Args:
        location: City name or "City, State/Country"

    Returns:
        Dict with success, location, temperature_c, apparent_temperature_c,
        humidity, wind_speed_kmh, conditions, precipitation_mm, observed_at.
        On error: success=False, error=<message>
    """
    # First resolve location to coordinates
    loc_result = resolve_location(location)
    if not loc_result["success"]:
        return loc_result

    try:
        response = requests.get(
            WEATHER_URL,
            params={
                "latitude": loc_result["latitude"],
                "longitude": loc_result["longitude"],
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
                "temperature_unit": "celsius",
                "wind_speed_unit": "kmh",
                "precipitation_unit": "mm",
            },
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()

        current = data.get("current", {})
        if not current:
            return {"success": False, "error": "No current weather data available."}

        return {
            "success": True,
            "location": loc_result["location"],
            "temperature_c": current.get("temperature_2m", 0),
            "apparent_temperature_c": current.get("apparent_temperature", 0),
            "humidity": current.get("relative_humidity_2m", 0),
            "wind_speed_kmh": current.get("wind_speed_10m", 0),
            "conditions": _get_weather_condition(current.get("weather_code", 0)),
            "precipitation_mm": current.get("precipitation", 0),
            "observed_at": current.get("time", datetime.utcnow().isoformat()),
        }

    except requests.Timeout:
        return {
            "success": False,
            "error": "Weather API request timed out. Please try again."
        }
    except requests.RequestException as e:
        logger.exception(f"Failed to get current weather for {location}")
        return {
            "success": False,
            "error": f"Failed to retrieve current weather: {str(e)}"
        }


def get_forecast(location: str, days: int = 5) -> dict:
    """
    Get weather forecast for a location.

    Args:
        location: City name or "City, State/Country"
        days: Number of forecast days (1-7)

    Returns:
        Dict with success, location, days (each day has date, high_c, low_c,
        precipitation_probability, precipitation_mm, wind_speed_kmh, conditions).
        On error: success=False, error=<message>
    """
    # Resolve location to coordinates (days validation happens in MCP server)
    loc_result = resolve_location(location)
    if not loc_result["success"]:
        return loc_result

    try:
        response = requests.get(
            WEATHER_URL,
            params={
                "latitude": loc_result["latitude"],
                "longitude": loc_result["longitude"],
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,weather_code,wind_speed_10m_max",
                "temperature_unit": "celsius",
                "wind_speed_unit": "kmh",
                "precipitation_unit": "mm",
                "forecast_days": days,
            },
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()

        daily = data.get("daily", {})
        if not daily or not daily.get("time"):
            return {
                "success": False,
                "error": "No forecast data available for this location."
            }

        forecast_days = []
        for i in range(len(daily["time"])):
            forecast_days.append({
                "date": daily["time"][i],
                "high_c": daily["temperature_2m_max"][i],
                "low_c": daily["temperature_2m_min"][i],
                "precipitation_probability": daily["precipitation_probability_max"][i],
                "precipitation_mm": daily["precipitation_sum"][i],
                "wind_speed_kmh": daily["wind_speed_10m_max"][i],
                "conditions": _get_weather_condition(daily["weather_code"][i]),
            })

        return {
            "success": True,
            "location": loc_result["location"],
            "days": forecast_days,
        }

    except requests.Timeout:
        return {
            "success": False,
            "error": "Weather API request timed out. Please try again."
        }
    except requests.RequestException as e:
        logger.exception(f"Failed to get forecast for {location}")
        return {
            "success": False,
            "error": f"Failed to retrieve forecast: {str(e)}"
        }


def predict_umbrella_needed(location: str, date: str) -> dict:
    """
    Predict whether an umbrella is needed for a specific date.

    Uses a simple rule-based recommendation:
    - Umbrella recommended if precipitation probability >= 40% OR expected precipitation >= 2mm

    Args:
        location: City name or "City, State/Country"
        date: Date in YYYY-MM-DD format

    Returns:
        Dict with success, location, date, umbrella_needed, precipitation_probability,
        precipitation_mm, conditions, reason. On error: success=False, error=<message>
    """
    # Date validation happens in MCP server
    target_date = datetime.strptime(date, "%Y-%m-%d").date()
    today = datetime.now().date()
    days_ahead = (target_date - today).days
    
    # Get forecast
    forecast_result = get_forecast(location, days=days_ahead + 1)
    if not forecast_result["success"]:
        return forecast_result

    # Find the matching day
    target_day = None
    for day in forecast_result["days"]:
        if day["date"] == date:
            target_day = day
            break

    if not target_day:
        return {
            "success": False,
            "error": f"No forecast data available for {date}."
        }

    # Apply recommendation logic
    precip_prob = target_day["precipitation_probability"]
    precip_mm = target_day["precipitation_mm"]
    
    # Thresholds documented in docstring
    PROB_THRESHOLD = 40  # %
    PRECIP_THRESHOLD = 2.0  # mm
    
    umbrella_needed = precip_prob >= PROB_THRESHOLD or precip_mm >= PRECIP_THRESHOLD

    if umbrella_needed:
        reasons = []
        if precip_prob >= PROB_THRESHOLD:
            reasons.append(f"precipitation probability is {precip_prob}%, above the {PROB_THRESHOLD}% threshold")
        if precip_mm >= PRECIP_THRESHOLD:
            reasons.append(f"expected precipitation is {precip_mm}mm, above the {PRECIP_THRESHOLD}mm threshold")
        reason = f"Umbrella recommended because {' and '.join(reasons)}."
    else:
        reason = f"Umbrella probably not needed. Precipitation probability is {precip_prob}% (threshold: {PROB_THRESHOLD}%) and expected precipitation is {precip_mm}mm (threshold: {PRECIP_THRESHOLD}mm)."

    return {
        "success": True,
        "location": forecast_result["location"],
        "date": date,
        "umbrella_needed": umbrella_needed,
        "precipitation_probability": precip_prob,
        "precipitation_mm": precip_mm,
        "conditions": target_day["conditions"],
        "reason": reason,
    }


def compare_weather(locations: list[str], date: Optional[str] = None) -> dict:
    """
    Compare weather across multiple locations for travel planning.
    
    This is a stretch feature - provides a simple comparison for trip planning.

    Args:
        locations: List of location names (2-4 locations recommended)
        date: Optional date in YYYY-MM-DD format. If None, uses tomorrow.

    Returns:
        Dict with success, date, comparisons (location, high_c, low_c,
        precipitation_probability, precipitation_mm, conditions, suitability_score),
        recommendation. On error: success=False, error=<message>
    """
    if not locations or len(locations) < 2:
        return {
            "success": False,
            "error": "At least 2 locations are required for comparison."
        }

    # Date defaulting and validation happens in MCP server
    target_date = datetime.strptime(date, "%Y-%m-%d").date()
    today = datetime.now().date()
    days_ahead = (target_date - today).days

    # Get forecast for each location
    comparisons = []
    for location in locations:
        forecast_result = get_forecast(location, days=days_ahead + 1)
        if not forecast_result["success"]:
            # Skip locations that fail to resolve
            continue

        # Find the matching day
        target_day = None
        for day in forecast_result["days"]:
            if day["date"] == date:
                target_day = day
                break

        if not target_day:
            continue

        # Calculate simple suitability score (0-100)
        # Lower is better for: precipitation probability, precipitation amount, wind
        # Score formula: 100 - (precip_prob * 0.5) - (precip_mm * 2) - (wind_kmh * 0.3)
        # Capped at 0-100 range
        score = 100 - (target_day["precipitation_probability"] * 0.5) - \
                (target_day["precipitation_mm"] * 2) - (target_day["wind_speed_kmh"] * 0.3)
        score = max(0, min(100, score))

        comparisons.append({
            "location": forecast_result["location"],
            "high_c": target_day["high_c"],
            "low_c": target_day["low_c"],
            "precipitation_probability": target_day["precipitation_probability"],
            "precipitation_mm": target_day["precipitation_mm"],
            "conditions": target_day["conditions"],
            "wind_speed_kmh": target_day["wind_speed_kmh"],
            "suitability_score": round(score, 1),
        })

    if not comparisons:
        return {
            "success": False,
            "error": "Could not retrieve weather data for any of the specified locations."
        }

    # Sort by suitability score (highest first)
    comparisons.sort(key=lambda x: x["suitability_score"], reverse=True)

    # Generate recommendation
    best = comparisons[0]
    recommendation = f"{best['location']} appears to have the best weather for {date} with a suitability score of {best['suitability_score']}/100. " \
                    f"Expected conditions: {best['conditions']}, high of {best['high_c']}°C, {best['precipitation_probability']}% chance of precipitation."

    return {
        "success": True,
        "date": date,
        "comparisons": comparisons,
        "recommendation": recommendation,
    }