"""Live weather service using genuine Open-Meteo API with farmer-friendly advisories."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

WMO_WEATHER_MAP = {
    0: ("Clear Sky", "sunny"),
    1: ("Mainly Clear", "sunny"),
    2: ("Partly Cloudy", "cloudy"),
    3: ("Overcast", "cloudy"),
    45: ("Foggy", "fog"),
    48: ("Depositing Rime Fog", "fog"),
    51: ("Light Drizzle", "rain"),
    53: ("Moderate Drizzle", "rain"),
    55: ("Dense Drizzle", "rain"),
    61: ("Slight Rain", "rain"),
    63: ("Moderate Rain", "rain"),
    65: ("Heavy Rain", "storm"),
    80: ("Rain Showers", "rain"),
    81: ("Moderate Rain Showers", "rain"),
    82: ("Violent Rain Showers", "storm"),
    95: ("Thunderstorm", "storm"),
    96: ("Thunderstorm with Hail", "storm"),
    99: ("Severe Hailstorm", "storm"),
}


def _http_get_json(url: str, timeout: int = 8) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "KrishiMitra/1.0 (Smart Farmer Assistant)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _build_advisories(current: dict[str, Any], daily: list[dict[str, Any]]) -> dict[str, Any]:
    alerts: list[dict[str, str]] = []
    activities: list[str] = []

    temp = float(current.get("temperature_c", 28))
    humidity = float(current.get("humidity_pct", 60))
    wind = float(current.get("wind_kmh", 10))
    rain_today = float(daily[0]["rain_mm"]) if daily else 0.0
    next_3_rain = sum(float(d["rain_mm"]) for d in daily[:3])
    max_temp_3d = max((float(d["temp_max_c"]) for d in daily[:3]), default=temp)
    min_temp_3d = min((float(d["temp_min_c"]) for d in daily[:3]), default=temp)

    if next_3_rain >= 35 or rain_today >= 20:
        alerts.append({
            "level": "warning",
            "title": "Heavy Rain Alert",
            "detail": f"Expected {next_3_rain:.1f} mm rain over next 3 days. Clear field drainage channels and postpone fertilizer/pesticide spraying.",
        })
    elif next_3_rain >= 5:
        alerts.append({
            "level": "info",
            "title": "Useful Rain Ahead",
            "detail": f"Around {next_3_rain:.1f} mm rain expected in 3 days. You can skip scheduled irrigation and save water/electricity.",
        })

    if max_temp_3d >= 38:
        alerts.append({
            "level": "danger",
            "title": "Heatwave & Crop Stress Alert",
            "detail": f"Peak temperature may reach {max_temp_3d:.1f}°C. Irrigate in early morning/evening and apply straw mulch to protect roots.",
        })

    if min_temp_3d <= 8:
        alerts.append({
            "level": "warning",
            "title": "Cold / Frost Risk Alert",
            "detail": f"Night temperature may drop to {min_temp_3d:.1f}°C. Give light evening irrigation to protect sensitive vegetables/potatoes.",
        })

    if humidity >= 82:
        alerts.append({
            "level": "warning",
            "title": "High Fungal Disease Risk",
            "detail": f"Humidity is {humidity:.0f}%. Watch closely for Late Blight in tomato/potato and Blast in paddy.",
        })

    if wind >= 20:
        alerts.append({
            "level": "warning",
            "title": "High Wind — Avoid Spraying",
            "detail": f"Wind speed {wind:.0f} km/h causes spray drift and wastes chemicals. Wait for calm morning hours.",
        })

    if not alerts:
        alerts.append({
            "level": "good",
            "title": "Favorable Farming Weather",
            "detail": "No extreme rain, frost, or heatwave warnings in the next 72 hours.",
        })

    # Recommended farming activities
    if rain_today < 2 and wind < 15:
        activities.append("Good Spraying Window: Low wind and dry weather—ideal for neem oil or foliar spray before 9 AM.")
    else:
        activities.append("Hold Spraying: Wait until rain stops and wind drops below 15 km/h.")

    if next_3_rain >= 10:
        activities.append("Pause Irrigation: Natural rainfall will cover moisture needs; save pump cost.")
    else:
        activities.append("Normal Irrigation: Check soil moisture 5 cm deep before watering; irrigate at dawn/dusk.")

    if next_3_rain < 5 and humidity < 75:
        activities.append("Good Harvest & Sun-Drying Window: Suitable for harvesting mature grains, chillies, or tubers.")
    else:
        activities.append("Protect Harvested Produce: Cover threshed grain/produce under waterproof tarpaulin.")

    return {"alerts": alerts, "recommended_activities": activities}


def get_weather_for_location(location_name: str = "Mandya, Karnataka") -> dict[str, Any]:
    """Fetch genuine live weather from Open-Meteo; clearly mark offline fallback if unreachable."""
    clean_loc = (location_name or "Mandya").strip()
    city_part = clean_loc.split(",")[0].strip()

    try:
        geo_url = (
            "https://geocoding-api.open-meteo.com/v1/search?"
            + urllib.parse.urlencode({"name": city_part, "count": 3, "language": "en", "format": "json"})
        )
        geo_data = _http_get_json(geo_url, timeout=6)
        results = geo_data.get("results") or []
        if not results:
            raise ValueError(f"Location '{clean_loc}' not found in geocoder.")

        # Prefer Indian location if multiple matches exist
        chosen = next((r for r in results if r.get("country_code") == "IN"), results[0])
        lat = chosen["latitude"]
        lon = chosen["longitude"]
        resolved_name = ", ".join(
            p for p in [chosen.get("name"), chosen.get("admin1"), chosen.get("country")] if p
        )

        wx_url = (
            "https://api.open-meteo.com/v1/forecast?"
            + urllib.parse.urlencode(
                {
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m",
                    "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
                    "timezone": "auto",
                    "forecast_days": 7,
                }
            )
        )
        wx = _http_get_json(wx_url, timeout=8)
        cur_raw = wx["current"]
        daily_raw = wx["daily"]

        wmo_code = int(cur_raw.get("weather_code", 0))
        cond_label, cond_icon = WMO_WEATHER_MAP.get(wmo_code, ("Clear / Variable", "sunny"))

        current = {
            "temperature_c": cur_raw["temperature_2m"],
            "humidity_pct": cur_raw["relative_humidity_2m"],
            "rain_mm": cur_raw.get("precipitation", 0.0),
            "wind_kmh": cur_raw["wind_speed_10m"],
            "condition": cond_label,
            "icon": cond_icon,
        }

        daily: list[dict[str, Any]] = []
        for i, date_str in enumerate(daily_raw["time"]):
            d_code = int(daily_raw["weather_code"][i])
            d_label, d_icon = WMO_WEATHER_MAP.get(d_code, ("Variable", "cloudy"))
            daily.append(
                {
                    "date": date_str,
                    "temp_max_c": daily_raw["temperature_2m_max"][i],
                    "temp_min_c": daily_raw["temperature_2m_min"][i],
                    "rain_mm": daily_raw["precipitation_sum"][i],
                    "rain_prob_pct": daily_raw["precipitation_probability_max"][i],
                    "condition": d_label,
                    "icon": d_icon,
                }
            )

        advisories = _build_advisories(current, daily)
        return {
            "is_live": True,
            "source": "Open-Meteo Live Weather API",
            "last_updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "location_query": clean_loc,
            "resolved_location": resolved_name,
            "latitude": lat,
            "longitude": lon,
            "current": current,
            "daily": daily,
            **advisories,
        }
    except Exception as exc:
        # Honest clearly-labelled offline/sample fallback — NEVER pretended as live!
        sample_current = {
            "temperature_c": 29.5,
            "humidity_pct": 64,
            "rain_mm": 0.0,
            "wind_kmh": 11.2,
            "condition": "Partly Cloudy (Offline Sample)",
            "icon": "cloudy",
        }
        sample_daily = [
            {"date": "Day 1", "temp_max_c": 31, "temp_min_c": 21, "rain_mm": 2.0, "rain_prob_pct": 25, "condition": "Partly Cloudy", "icon": "cloudy"},
            {"date": "Day 2", "temp_max_c": 30, "temp_min_c": 20, "rain_mm": 12.5, "rain_prob_pct": 65, "condition": "Light Rain", "icon": "rain"},
            {"date": "Day 3", "temp_max_c": 29, "temp_min_c": 20, "rain_mm": 4.0, "rain_prob_pct": 40, "condition": "Cloudy", "icon": "cloudy"},
            {"date": "Day 4", "temp_max_c": 32, "temp_min_c": 21, "rain_mm": 0.0, "rain_prob_pct": 10, "condition": "Sunny", "icon": "sunny"},
            {"date": "Day 5", "temp_max_c": 33, "temp_min_c": 22, "rain_mm": 0.0, "rain_prob_pct": 10, "condition": "Sunny", "icon": "sunny"},
        ]
        advisories = _build_advisories(sample_current, sample_daily)
        return {
            "is_live": False,
            "source": "Offline Sample Weather (Open-Meteo unreachable in current network environment)",
            "error_detail": str(exc),
            "last_updated": "Sample Data (Not Live)",
            "location_query": clean_loc,
            "resolved_location": f"{clean_loc} (Sample Reference)",
            "current": sample_current,
            "daily": sample_daily,
            **advisories,
        }
