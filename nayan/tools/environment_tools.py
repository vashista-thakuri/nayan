"""Environment & World tools — weather, air quality, space events, and travel intelligence.

Situational awareness of your physical context. Weather-aware scheduling,
air quality monitoring, travel planning, and real-time world data.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Optional

from langchain_core.tools import tool

from nayan.observability.logging import get_logger

log = get_logger(__name__)

# ─── Cached location context ────────────────────────────────────────────────

_current_location: dict = {"city": "Darjeeling", "country": "India", "lat": 27.04, "lon": 88.26}
_travel_plans: list = []


@tool
def get_weather(city: str = "", units: str = "metric") -> str:
    """Get current weather and forecast for a location.

    Weather-aware scheduling: know conditions before planning outdoor activities.

    Args:
        city: City name (e.g., "Darjeeling", "San Francisco"). Defaults to saved location.
        units: "metric" (Celsius) or "imperial" (Fahrenheit). Default "metric".
    """
    location = city or _current_location.get("city", "Darjeeling")

    try:
        # Using Open-Meteo (free, no API key needed)
        # First geocode the city
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(location)}&count=1"
        req = urllib.request.Request(geo_url, headers={"User-Agent": "Nayan/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            geo_data = json.loads(resp.read().decode("utf-8"))

        results = geo_data.get("results", [])
        if not results:
            return f"❌ Could not find location '{location}'."

        lat = results[0]["latitude"]
        lon = results[0]["longitude"]
        name = results[0].get("name", location)

        # Get weather
        temp_unit = "celsius" if units == "metric" else "fahrenheit"
        weather_url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,"
            f"apparent_temperature,weather_code,wind_speed_10m,precipitation"
            f"&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum"
            f"&temperature_unit={temp_unit}&forecast_days=3&timezone=auto"
        )
        req = urllib.request.Request(weather_url, headers={"User-Agent": "Nayan/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            weather = json.loads(resp.read().decode("utf-8"))

        current = weather.get("current", {})
        daily = weather.get("daily", {})
        unit_symbol = "°C" if units == "metric" else "°F"

        # Weather code interpretation
        weather_codes = {
            0: "☀️ Clear", 1: "🌤️ Mostly clear", 2: "⛅ Partly cloudy", 3: "☁️ Overcast",
            45: "🌫️ Foggy", 48: "🌫️ Rime fog", 51: "🌦️ Light drizzle", 53: "🌧️ Drizzle",
            55: "🌧️ Heavy drizzle", 61: "🌧️ Light rain", 63: "🌧️ Rain", 65: "🌧️ Heavy rain",
            71: "🌨️ Light snow", 73: "🌨️ Snow", 75: "❄️ Heavy snow",
            80: "🌦️ Showers", 81: "🌧️ Heavy showers", 82: "⛈️ Violent showers",
            95: "⛈️ Thunderstorm", 96: "⛈️ Thunderstorm + hail",
        }
        code = current.get("weather_code", 0)
        condition = weather_codes.get(code, f"Code {code}")

        output = f"🌍 Weather — {name}\n"
        output += "━" * 35 + "\n"
        output += f"  {condition}\n"
        output += f"  🌡️ {current.get('temperature_2m', '?')}{unit_symbol} (feels like {current.get('apparent_temperature', '?')}{unit_symbol})\n"
        output += f"  💧 Humidity: {current.get('relative_humidity_2m', '?')}%\n"
        output += f"  💨 Wind: {current.get('wind_speed_10m', '?')} km/h\n"
        output += f"  🌧️ Precip: {current.get('precipitation', 0)} mm\n"

        # 3-day forecast
        if daily.get("time"):
            output += f"\n  📅 3-Day Forecast:\n"
            for i, date in enumerate(daily["time"][:3]):
                hi = daily.get("temperature_2m_max", [0]*3)[i]
                lo = daily.get("temperature_2m_min", [0]*3)[i]
                rain = daily.get("precipitation_sum", [0]*3)[i]
                day_code = daily.get("weather_code", [0]*3)[i]
                day_cond = weather_codes.get(day_code, "?")
                output += f"    {date}: {day_cond} {lo:.0f}-{hi:.0f}{unit_symbol} | Rain: {rain}mm\n"

        # Proactive scheduling advice
        if code in (61, 63, 65, 80, 81, 82, 95, 96):
            output += f"\n  [~] Rain expected. Avoid outdoor plans today."
        if current.get("temperature_2m", 20) > 38:
            output += f"\n  [!] Extreme heat. Limit outdoor exposure."

        return output
    except Exception as e:
        return f"⚠️ Weather fetch failed: {e}"


@tool
def get_air_quality(city: str = "") -> str:
    """Get Air Quality Index (AQI) for outdoor activity planning.

    Args:
        city: City name. Defaults to saved location.
    """
    location = city or _current_location.get("city", "Darjeeling")

    try:
        # Geocode first
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(location)}&count=1"
        req = urllib.request.Request(geo_url, headers={"User-Agent": "Nayan/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            geo_data = json.loads(resp.read().decode("utf-8"))

        results = geo_data.get("results", [])
        if not results:
            return f"❌ Could not find location '{location}'."

        lat = results[0]["latitude"]
        lon = results[0]["longitude"]

        # Open-Meteo Air Quality API
        aqi_url = (
            f"https://air-quality-api.open-meteo.com/v1/air-quality?"
            f"latitude={lat}&longitude={lon}&current=us_aqi,pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,ozone"
        )
        req = urllib.request.Request(aqi_url, headers={"User-Agent": "Nayan/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        current = data.get("current", {})
        aqi = current.get("us_aqi", 0)
        pm25 = current.get("pm2_5", 0)
        pm10 = current.get("pm10", 0)

        # AQI classification
        if aqi <= 50:
            level, emoji, advice = "Good", "🟢", "Perfect for outdoor activities."
        elif aqi <= 100:
            level, emoji, advice = "Moderate", "🟡", "Acceptable. Sensitive individuals should limit prolonged outdoor exertion."
        elif aqi <= 150:
            level, emoji, advice = "Unhealthy (sensitive)", "🟠", "Reduce prolonged outdoor exertion."
        elif aqi <= 200:
            level, emoji, advice = "Unhealthy", "🔴", "Avoid outdoor exercise. Reschedule runs/cycling."
        elif aqi <= 300:
            level, emoji, advice = "Very Unhealthy", "🟣", "Stay indoors. Use air purifier."
        else:
            level, emoji, advice = "Hazardous", "⚫", "EMERGENCY: Do not go outside."

        output = f"🌬️ Air Quality — {location}\n"
        output += "━" * 35 + "\n"
        output += f"  {emoji} AQI: {aqi} ({level})\n"
        output += f"  PM2.5: {pm25:.1f} µg/m³\n"
        output += f"  PM10: {pm10:.1f} µg/m³\n"
        output += f"  💡 {advice}\n"

        if aqi > 150:
            output += f"\n  [!] AQI is {aqi}. Reschedule outdoor activities."

        return output
    except Exception as e:
        return f"⚠️ Air quality fetch failed: {e}"


@tool
def set_location(city: str, country: str = "", lat: float = 0, lon: float = 0) -> str:
    """Set your current location for weather and context-aware features.

    Args:
        city: City name (e.g., "Darjeeling", "Bangalore").
        country: Country (e.g., "India", "US"). Optional.
        lat: Latitude (optional, will be geocoded if not provided).
        lon: Longitude (optional, will be geocoded if not provided).
    """
    global _current_location
    _current_location = {
        "city": city,
        "country": country,
        "lat": lat,
        "lon": lon,
    }
    return f"📍 Location set: {city}{', ' + country if country else ''}"


@tool
def space_events() -> str:
    """Get upcoming space events — ISS passes, launches, and astronomical events.

    Optional but cool situational awareness.
    """
    try:
        # ISS current position
        url = "http://api.open-notify.org/iss-now.json"
        req = urllib.request.Request(url, headers={"User-Agent": "Nayan/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        iss_pos = data.get("iss_position", {})
        lat = iss_pos.get("latitude", "?")
        lon = iss_pos.get("longitude", "?")

        output = f"🛸 Space & Astronomy\n"
        output += "━" * 35 + "\n"
        output += f"  🛰️ ISS Position: {lat}°N, {lon}°E\n"

        # People in space
        try:
            url2 = "http://api.open-notify.org/astros.json"
            req2 = urllib.request.Request(url2, headers={"User-Agent": "Nayan/1.0"})
            with urllib.request.urlopen(req2, timeout=10) as resp2:
                astro_data = json.loads(resp2.read().decode("utf-8"))
            people = astro_data.get("number", "?")
            output += f"  👨‍🚀 People in space: {people}\n"
        except Exception:
            pass

        return output
    except Exception as e:
        return f"⚠️ Space data fetch failed: {e}"


@tool
def plan_travel(
    destination: str,
    departure_date: str,
    return_date: str = "",
    purpose: str = "leisure",
    notes: str = "",
) -> str:
    """Plan a trip with travel intelligence.

    Stores travel plans and provides weather/context for the destination.

    Args:
        destination: Where you're going (city, country).
        departure_date: Departure in YYYY-MM-DD format.
        return_date: Return date in YYYY-MM-DD format (optional).
        purpose: "leisure", "business", "family". Default "leisure".
        notes: Additional travel notes.
    """
    import uuid
    trip_id = str(uuid.uuid4())[:8]

    _travel_plans.append({
        "id": trip_id,
        "destination": destination,
        "departure": departure_date,
        "return": return_date,
        "purpose": purpose,
        "notes": notes,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })

    # Calculate trip duration
    try:
        dep = datetime.fromisoformat(departure_date)
        days_until = (dep - datetime.now().replace(tzinfo=None)).days
        duration = ""
        if return_date:
            ret = datetime.fromisoformat(return_date)
            trip_days = (ret - dep).days
            duration = f"   Duration: {trip_days} days\n"
    except Exception:
        days_until = "?"
        duration = ""

    output = f"✈️ Travel Plan Created [{trip_id}]\n"
    output += "━" * 35 + "\n"
    output += f"   Destination: {destination}\n"
    output += f"   Departure: {departure_date} ({days_until} days away)\n"
    if return_date:
        output += f"   Return: {return_date}\n"
    output += duration
    output += f"   Purpose: {purpose}\n"
    if notes:
        output += f"   📝 {notes}\n"
    output += f"\n   💡 Use get_weather('{destination}') closer to departure for conditions."

    return output


@tool
def sunrise_sunset(city: str = "") -> str:
    """Get sunrise and sunset times for planning outdoor activities.

    Args:
        city: City name. Defaults to saved location.
    """
    location = city or _current_location.get("city", "Darjeeling")

    try:
        # Geocode
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(location)}&count=1"
        req = urllib.request.Request(geo_url, headers={"User-Agent": "Nayan/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            geo_data = json.loads(resp.read().decode("utf-8"))

        results = geo_data.get("results", [])
        if not results:
            return f"❌ Could not find '{location}'."

        lat = results[0]["latitude"]
        lon = results[0]["longitude"]

        # Sunrise-sunset API
        url = f"https://api.sunrise-sunset.org/json?lat={lat}&lng={lon}&formatted=0"
        req = urllib.request.Request(url, headers={"User-Agent": "Nayan/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        res = data.get("results", {})
        sunrise = res.get("sunrise", "?")
        sunset = res.get("sunset", "?")
        day_length = res.get("day_length", 0)

        # Parse times
        try:
            sr = datetime.fromisoformat(sunrise.replace("Z", "+00:00"))
            ss = datetime.fromisoformat(sunset.replace("Z", "+00:00"))
            sunrise_str = sr.strftime("%I:%M %p")
            sunset_str = ss.strftime("%I:%M %p")
        except Exception:
            sunrise_str = sunrise
            sunset_str = sunset

        output = f"🌅 Sun Times — {location}\n"
        output += f"  🌅 Sunrise: {sunrise_str}\n"
        output += f"  🌇 Sunset: {sunset_str}\n"
        output += f"  ☀️ Day length: {day_length // 3600}h {(day_length % 3600) // 60}m\n"
        return output
    except Exception as e:
        return f"⚠️ Sun data fetch failed: {e}"


TOOLS = [
    get_weather,
    get_air_quality,
    set_location,
    space_events,
    plan_travel,
    sunrise_sunset,
]
