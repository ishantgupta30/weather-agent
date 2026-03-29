import json
import httpx
from mcp.server.fastmcp import FastMCP

app = FastMCP("weather-mcp-server")

WMO_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 48: "Icy fog", 51: "Light drizzle", 53: "Moderate drizzle",
    55: "Dense drizzle", 61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow", 77: "Snow grains",
    80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with heavy hail",
}

async def geocode_city(city):
    url = "https://geocoding-api.open-meteo.com/v1/search"
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(url, params={"name": city, "count": 1, "language": "en", "format": "json"})
        resp.raise_for_status()
        data = resp.json()
    if not data.get("results"):
        raise ValueError(f"City '{city}' not found.")
    r = data["results"][0]
    return {"lat": r["latitude"], "lon": r["longitude"], "name": r["name"], "country": r.get("country", ""), "timezone": r.get("timezone", "UTC")}

@app.tool()
async def get_current_weather(city: str, units: str = "celsius") -> str:
    """Fetch current weather for a city. Args: city: city name, units: celsius or fahrenheit"""
    geo = await geocode_city(city)
    temp_symbol = "°C" if units == "celsius" else "°F"
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": geo["lat"], "longitude": geo["lon"],
            "current": ["temperature_2m", "relative_humidity_2m", "apparent_temperature", "wind_speed_10m", "weather_code", "precipitation", "surface_pressure"],
            "temperature_unit": units, "wind_speed_unit": "kmh", "timezone": geo["timezone"],
        })
        resp.raise_for_status()
        cur = resp.json()["current"]
    return json.dumps({
        "location": f"{geo['name']}, {geo['country']}",
        "temperature": f"{cur['temperature_2m']}{temp_symbol}",
        "feels_like": f"{cur['apparent_temperature']}{temp_symbol}",
        "humidity": f"{cur['relative_humidity_2m']}%",
        "wind_speed": f"{cur['wind_speed_10m']} km/h",
        "weather": WMO_CODES.get(cur.get("weather_code", 0), "Unknown"),
        "precipitation": f"{cur['precipitation']} mm",
        "time": cur["time"],
    }, indent=2)

@app.tool()
async def get_weather_forecast(city: str, days: int = 3) -> str:
    """Fetch weather forecast for a city. Args: city: city name, days: 1-7"""
    days = min(int(days), 7)
    geo = await geocode_city(city)
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": geo["lat"], "longitude": geo["lon"],
            "daily": ["temperature_2m_max", "temperature_2m_min", "precipitation_sum", "weather_code", "wind_speed_10m_max"],
            "timezone": geo["timezone"], "forecast_days": days,
        })
        resp.raise_for_status()
        daily = resp.json()["daily"]
    return json.dumps({
        "location": f"{geo['name']}, {geo['country']}",
        "forecast": [{"date": daily["time"][i], "max_temp": f"{daily['temperature_2m_max'][i]}°C", "min_temp": f"{daily['temperature_2m_min'][i]}°C", "weather": WMO_CODES.get(daily["weather_code"][i], "Unknown")} for i in range(days)]
    }, indent=2)

if __name__ == "__main__":
    app.run(transport="stdio")
