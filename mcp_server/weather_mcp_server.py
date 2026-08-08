"""Weather Intelligence MCP Server.

Exposes weather intelligence tools over MCP (Model Context Protocol) for
Databricks Agent Bricks agents:
    - get_current_weather(location)
    - get_forecast(location, days)
    - predict_umbrella_needed(location, date)
    - compare_weather(locations, date)  [stretch feature]

Backed by Open-Meteo's free weather API (no API key required).

Deploy as Databricks App via app.yaml. Run locally: python weather_mcp_server.py
"""

import logging
from datetime import datetime, timedelta

from fastmcp import FastMCP

import weather_adapter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP("weather-intelligence")


@mcp.tool
def get_current_weather(location: str) -> dict:
    """Get current weather conditions for a location.
    
    Args:
        location: City name ("Chicago") or "City, State" ("Austin, TX") or "City, Country" ("London, UK")
    
    Returns:
        Dict with success, location, temperature_c, apparent_temperature_c, humidity,
        wind_speed_kmh, conditions, precipitation_mm, observed_at.
        On error: success=False with error message.
    """
    return weather_adapter.get_current_weather(location)


@mcp.tool
def get_forecast(location: str, days: int = 5) -> dict:
    """Get weather forecast for 1-7 days.
    
    Args:
        location: City name or "City, State/Country"
        days: Number of forecast days (1-7, default 5)
    
    Returns:
        Dict with success, location, days array (each day has date, high_c, low_c,
        precipitation_probability, precipitation_mm, wind_speed_kmh, conditions).
        On error: success=False with error message.
    """
    if not isinstance(days, int) or days < 1 or days > 7:
        return {"success": False, "error": "Days must be 1-7"}
    return weather_adapter.get_forecast(location, days)


@mcp.tool
def predict_umbrella_needed(location: str, date: str) -> dict:
    """Predict if umbrella needed for a date (rule: precip prob >= 40% OR precip >= 2mm).
    
    Args:
        location: City name or "City, State/Country"
        date: Date in YYYY-MM-DD format (today through next 7 days)
    
    Returns:
        Dict with success, location, date, umbrella_needed, precipitation_probability,
        precipitation_mm, conditions, reason.
        On error: success=False with error message.
    """
    try:
        target_date = datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        return {"success": False, "error": f"Invalid date: '{date}'. Use YYYY-MM-DD."}
    
    days_ahead = (target_date - datetime.now().date()).days
    if days_ahead < 0:
        return {"success": False, "error": "Date is in the past."}
    if days_ahead > 6:
        return {"success": False, "error": "Date too far (7-day limit)."}
    
    return weather_adapter.predict_umbrella_needed(location, date)


@mcp.tool
def compare_weather(locations: list, date: str = None) -> dict:
    """Compare weather across locations (stretch feature).
    
    Args:
        locations: List of 2+ location names
        date: Date in YYYY-MM-DD (defaults to tomorrow, within next 7 days)
    
    Returns:
        Dict with success, date, comparisons (each has location, high_c, low_c,
        precipitation_probability, precipitation_mm, wind_speed_kmh, conditions,
        suitability_score 0-100), recommendation.
        Score: 100 - (precip_prob*0.5) - (precip_mm*2) - (wind_kmh*0.3)
    """
    if not isinstance(locations, list) or len(locations) < 2:
        return {"success": False, "error": "Need 2+ locations."}
    
    if date is None:
        date = (datetime.now().date() + timedelta(days=1)).strftime("%Y-%m-%d")
    else:
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d").date()
            days_ahead = (target_date - datetime.now().date()).days
            if days_ahead < 0 or days_ahead > 6:
                return {"success": False, "error": "Date out of range (7-day limit)."}
        except ValueError:
            return {"success": False, "error": f"Invalid date: '{date}'. Use YYYY-MM-DD."}
    
    return weather_adapter.compare_weather(locations, date)


if __name__ == "__main__":
    logger.info("Starting Weather Intelligence MCP Server...")
    mcp.run(transport="streamable-http")
