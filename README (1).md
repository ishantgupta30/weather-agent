# 🌤 Weather Intelligence Agent

> **ADK + MCP Project Submission**  
> An AI agent built with **Google Agent Development Kit (ADK)** that uses the **Model Context Protocol (MCP)** to connect to a live weather data source, retrieve structured weather information, and generate intelligent responses.

---

## 📐 Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                      Cloud Run Container                         │
│                                                                  │
│  ┌─────────────┐   HTTP    ┌──────────────────────────────────┐  │
│  │  FastAPI    │ ◄──────── │         User / Client            │  │
│  │  Web Server │           └──────────────────────────────────┘  │
│  └──────┬──────┘                                                 │
│         │ ADK Runner                                             │
│  ┌──────▼──────────────┐                                        │
│  │  LlmAgent (ADK)     │  ← gemini-2.0-flash                   │
│  │  WeatherIntelligence│                                        │
│  │  Agent              │                                        │
│  └──────┬──────────────┘                                        │
│         │ MCP (stdio transport)                                  │
│  ┌──────▼──────────────┐     HTTPS      ┌────────────────────┐ │
│  │  Weather MCP Server │ ──────────────► │  Open-Meteo API    │ │
│  │  (local subprocess) │                │  (free, no key)    │ │
│  │                     │ ◄────────────── │  geocoding +       │ │
│  │  Tools:             │                │  weather data      │ │
│  │  • get_current_     │                └────────────────────┘ │
│  │    weather          │                                        │
│  │  • get_weather_     │                                        │
│  │    forecast         │                                        │
│  └─────────────────────┘                                        │
└──────────────────────────────────────────────────────────────────┘
```

### How it satisfies all requirements

| Requirement | Implementation |
|---|---|
| ✅ Built with ADK | `google.adk.agents.LlmAgent` + `MCPToolset` |
| ✅ Uses MCP | `StdioServerParameters` connecting to `weather_mcp_server.py` |
| ✅ Retrieves structured data | JSON weather data from Open-Meteo via MCP tools |
| ✅ Uses data in response | LLM synthesizes retrieved JSON into natural language |

---

## 🗂 Project Structure

```
weather-agent/
├── main.py                          # FastAPI web server (Cloud Run entrypoint)
├── agent/
│   ├── __init__.py
│   └── weather_agent.py             # ADK LlmAgent + MCPToolset configuration
├── mcp_server/
│   ├── __init__.py
│   └── weather_mcp_server.py        # MCP server exposing weather tools
├── tests/
│   └── test_weather_agent.py        # Pytest unit tests
├── Dockerfile                       # Multi-stage Docker build
├── docker-compose.yml               # Local development
├── deploy.sh                        # Cloud Run deployment script
├── requirements.txt
└── README.md
```

---

## ⚙️ Local Setup

### Prerequisites
- Python 3.12+
- A Google Cloud project with Gemini API enabled
- `GOOGLE_API_KEY` or Application Default Credentials

### 1. Install dependencies

```bash
cd weather-agent
pip install -r requirements.txt
```

### 2. Set credentials

```bash
export GOOGLE_API_KEY="your-gemini-api-key"
# OR use ADC:
gcloud auth application-default login
```

### 3. Run the server

```bash
python main.py
# → http://localhost:8080
```

### 4. Run the CLI agent directly

```bash
python agent/weather_agent.py
```

### 5. Run with Docker Compose

```bash
GOOGLE_API_KEY=your-key docker-compose up
```

---

## 🚀 Deploy to Cloud Run

### One-command deploy

```bash
export GCP_PROJECT_ID="your-project-id"
export GOOGLE_API_KEY="your-gemini-api-key"
chmod +x deploy.sh
./deploy.sh
```

The script will:
1. Enable required GCP APIs
2. Create an Artifact Registry repository
3. Build & push the Docker image
4. Deploy to Cloud Run (unauthenticated, auto-scaling)

### Manual deploy

```bash
PROJECT_ID="your-project-id"
REGION="us-central1"
IMAGE="gcr.io/${PROJECT_ID}/weather-agent:latest"

docker build -t $IMAGE .
docker push $IMAGE

gcloud run deploy weather-intelligence-agent \
  --image=$IMAGE \
  --region=$REGION \
  --allow-unauthenticated \
  --memory=512Mi \
  --set-env-vars="GOOGLE_API_KEY=your-key,AGENT_MODEL=gemini-2.0-flash"
```

---

## 🔌 API Reference

### `GET /`
Interactive chat UI (browser).

### `GET /health`
```json
{"status": "ok", "agent": "WeatherIntelligenceAgent"}
```

### `GET /info`
Agent metadata and tool list.

### `POST /chat`
```bash
curl -X POST https://your-service.run.app/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is the weather in Tokyo?"}'
```

**Response:**
```json
{
  "response": "☀️ Tokyo is currently sunny with a temperature of 18°C...",
  "session_id": "abc-123",
  "user_id": "default-user"
}
```

### `POST /chat/stream`
Server-Sent Events streaming endpoint — same request body as `/chat`.

---

## 🛠 MCP Tools

### `get_current_weather`
| Parameter | Type | Required | Description |
|---|---|---|---|
| `city` | string | ✅ | City name (e.g. "London") |
| `units` | enum | ❌ | `"celsius"` (default) or `"fahrenheit"` |

**Returns:** temperature, feels-like, humidity, wind, weather description, precipitation, pressure.

### `get_weather_forecast`
| Parameter | Type | Required | Description |
|---|---|---|---|
| `city` | string | ✅ | City name |
| `days` | integer | ❌ | 1–7 days (default: 3) |

**Returns:** daily max/min temp, precipitation, weather description, max wind.

---

## 🧪 Running Tests

```bash
pip install pytest pytest-asyncio
pytest tests/ -v
```

---

## 📦 Environment Variables

| Variable | Default | Description |
|---|---|---|
| `PORT` | `8080` | Server port |
| `GOOGLE_API_KEY` | — | Gemini API key |
| `AGENT_MODEL` | `gemini-2.0-flash` | Gemini model to use |

---

## 🌐 Data Source

Weather data is provided by **[Open-Meteo](https://open-meteo.com/)** — a free, open-source weather API with no API key required. Data is sourced from national weather services (ECMWF, NOAA, DWD, etc.).

---

## 📋 Submission Checklist

- [x] Agent implemented using Google ADK (`LlmAgent`)
- [x] Uses MCP (`MCPToolset` with `StdioServerParameters`)
- [x] Retrieves structured data from external source (Open-Meteo JSON)
- [x] Uses retrieved data to generate final response
- [x] Deployable to Cloud Run via `deploy.sh`
- [x] Includes health check, REST API, and browser UI
- [x] Unit tests included
