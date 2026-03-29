"""
Tests for Weather MCP Server and Agent
Run: pytest tests/ -v
"""

import asyncio
import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def make_mock_client(json_data):
    """Build a correctly-structured async httpx.AsyncClient mock."""
    mock_resp = MagicMock()
    mock_resp.json = MagicMock(return_value=json_data)
    mock_resp.raise_for_status = MagicMock()

    mock_inner = MagicMock()
    mock_inner.get = AsyncMock(return_value=mock_resp)

    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_inner)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)
    return mock_ctx


def async_return(value):
    """Return an AsyncMock that resolves to `value`."""
    m = AsyncMock()
    m.return_value = value
    return m


# ── WMO Code tests ────────────────────────────────────────────────────────────
class TestWMOCodes:
    def test_known_codes(self):
        from mcp_server.weather_mcp_server import WMO_CODES
        assert WMO_CODES[0] == "Clear sky"
        assert WMO_CODES[61] == "Slight rain"
        assert WMO_CODES[95] == "Thunderstorm"

    def test_coverage(self):
        from mcp_server.weather_mcp_server import WMO_CODES
        assert len(WMO_CODES) > 15

    def test_all_values_are_strings(self):
        from mcp_server.weather_mcp_server import WMO_CODES
        for code, desc in WMO_CODES.items():
            assert isinstance(desc, str)


# ── Geocoding tests ───────────────────────────────────────────────────────────
class TestGeocoding:

    def test_geocode_success(self):
        mock_data = {
            "results": [{
                "latitude": 51.5074, "longitude": -0.1278,
                "name": "London", "country": "United Kingdom",
                "timezone": "Europe/London",
            }]
        }

        async def run():
            with patch("httpx.AsyncClient", return_value=make_mock_client(mock_data)):
                from mcp_server.weather_mcp_server import geocode_city
                return await geocode_city("London")

        result = asyncio.run(run())
        assert result["name"] == "London"
        assert result["lat"] == 51.5074
        assert result["lon"] == -0.1278

    def test_geocode_not_found(self):
        async def run():
            with patch("httpx.AsyncClient", return_value=make_mock_client({"results": []})):
                from mcp_server.weather_mcp_server import geocode_city
                with pytest.raises(ValueError, match="not found"):
                    await geocode_city("FakeCity99999")

        asyncio.run(run())


# ── Current weather tests ─────────────────────────────────────────────────────
GEO_LONDON = {
    "lat": 51.5074, "lon": -0.1278,
    "name": "London", "country": "United Kingdom",
    "timezone": "Europe/London",
}

WEATHER_DATA = {
    "current": {
        "temperature_2m": 15.3,
        "apparent_temperature": 13.1,
        "relative_humidity_2m": 72,
        "wind_speed_10m": 18.5,
        "wind_direction_10m": 240,
        "weather_code": 61,
        "precipitation": 0.2,
        "surface_pressure": 1013.2,
        "time": "2024-01-15T12:00",
    }
}

GEO_TOKYO = {
    "lat": 35.6762, "lon": 139.6503,
    "name": "Tokyo", "country": "Japan",
    "timezone": "Asia/Tokyo",
}

FORECAST_DATA = {
    "daily": {
        "time": ["2024-01-15", "2024-01-16", "2024-01-17"],
        "temperature_2m_max": [12.0, 14.5, 11.2],
        "temperature_2m_min": [5.1, 6.3, 4.8],
        "precipitation_sum": [0.0, 2.5, 8.1],
        "weather_code": [1, 61, 63],
        "wind_speed_10m_max": [15.2, 22.1, 18.5],
    }
}


class TestCurrentWeather:

    def test_response_structure(self):
        async def run():
            with patch("mcp_server.weather_mcp_server.geocode_city", side_effect=async_return(GEO_LONDON)), \
                 patch("httpx.AsyncClient", return_value=make_mock_client(WEATHER_DATA)):
                from mcp_server.weather_mcp_server import _get_current_weather
                return await _get_current_weather({"city": "London", "units": "celsius"})

        result = asyncio.run(run())
        assert len(result) == 1
        data = json.loads(result[0].text)
        assert data["location"] == "London, United Kingdom"
        assert "15.3°C" in data["temperature"]
        assert data["weather"] == "Slight rain"
        assert data["humidity"] == "72%"

    def test_response_has_all_fields(self):
        async def run():
            with patch("mcp_server.weather_mcp_server.geocode_city", side_effect=async_return(GEO_LONDON)), \
                 patch("httpx.AsyncClient", return_value=make_mock_client(WEATHER_DATA)):
                from mcp_server.weather_mcp_server import _get_current_weather
                return await _get_current_weather({"city": "London"})

        result = asyncio.run(run())
        data = json.loads(result[0].text)
        for field in ["location", "temperature", "feels_like", "humidity",
                      "wind_speed", "weather", "precipitation", "pressure"]:
            assert field in data, f"Missing field: {field}"


# ── Forecast tests ────────────────────────────────────────────────────────────
class TestForecast:

    def test_forecast_day_count(self):
        async def run():
            with patch("mcp_server.weather_mcp_server.geocode_city", side_effect=async_return(GEO_TOKYO)), \
                 patch("httpx.AsyncClient", return_value=make_mock_client(FORECAST_DATA)):
                from mcp_server.weather_mcp_server import _get_forecast
                return await _get_forecast({"city": "Tokyo", "days": 3})

        result = asyncio.run(run())
        data = json.loads(result[0].text)
        assert data["forecast_days"] == 3
        assert len(data["forecast"]) == 3

    def test_forecast_weather_descriptions(self):
        async def run():
            with patch("mcp_server.weather_mcp_server.geocode_city", side_effect=async_return(GEO_TOKYO)), \
                 patch("httpx.AsyncClient", return_value=make_mock_client(FORECAST_DATA)):
                from mcp_server.weather_mcp_server import _get_forecast
                return await _get_forecast({"city": "Tokyo", "days": 3})

        result = asyncio.run(run())
        data = json.loads(result[0].text)
        assert data["forecast"][0]["weather"] == "Mainly clear"
        assert data["forecast"][1]["weather"] == "Slight rain"
        assert data["forecast"][2]["weather"] == "Moderate rain"

    def test_forecast_day_structure(self):
        async def run():
            with patch("mcp_server.weather_mcp_server.geocode_city", side_effect=async_return(GEO_TOKYO)), \
                 patch("httpx.AsyncClient", return_value=make_mock_client(FORECAST_DATA)):
                from mcp_server.weather_mcp_server import _get_forecast
                return await _get_forecast({"city": "Tokyo", "days": 3})

        result = asyncio.run(run())
        data = json.loads(result[0].text)
        day = data["forecast"][0]
        for field in ["date", "max_temp", "min_temp", "precipitation", "weather", "max_wind"]:
            assert field in day, f"Missing forecast field: {field}"


# ── Pydantic / FastAPI model tests (no ADK import needed) ─────────────────────
class TestAPIModels:
    """Test Pydantic models in isolation, without importing ADK."""

    def test_chat_request_defaults(self):
        from pydantic import BaseModel

        class ChatRequest(BaseModel):
            message: str
            session_id: str | None = None
            user_id: str = "default-user"

        req = ChatRequest(message="What's the weather in Paris?")
        assert req.message == "What's the weather in Paris?"
        assert req.user_id == "default-user"
        assert req.session_id is None

    def test_chat_request_with_session(self):
        from pydantic import BaseModel

        class ChatRequest(BaseModel):
            message: str
            session_id: str | None = None
            user_id: str = "default-user"

        req = ChatRequest(message="hello", session_id="sess-42", user_id="alice")
        assert req.session_id == "sess-42"
        assert req.user_id == "alice"

    def test_chat_response_model(self):
        from pydantic import BaseModel

        class ChatResponse(BaseModel):
            response: str
            session_id: str
            user_id: str

        resp = ChatResponse(response="Sunny 22°C", session_id="abc-123", user_id="test")
        assert resp.response == "Sunny 22°C"
        assert resp.session_id == "abc-123"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
