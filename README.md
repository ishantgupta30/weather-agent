
## 🚀 Live Demo
 
**[https://weather-intelligence-agent-991087170901.us-central1.run.app](https://weather-intelligence-agent-991087170901.us-central1.run.app)**
 
---
 
## 📌 What It Does
 
This project is an AI agent that:
- Uses **Google ADK** (Agent Development Kit) to power the LLM agent
- Connects to a custom **MCP (Model Context Protocol) server** via stdio
- Retrieves **real-time weather data** from the [Open-Meteo API](https://open-meteo.com/) (free, no key needed)
- Uses the retrieved data to generate friendly, natural language weather responses
 
---
 
## 🏗 Architecture
 
```
User → FastAPI → ADK Runner → LlmAgent (Groq/Llama)
                                    ↓ MCP (stdio)
                              Weather MCP Server
                                    ↓ HTTPS
                              Open-Meteo API
                           (geocoding + weather data)
```
 
---
 
## 🛠 Tech Stack
 
| Component | Technology |
|-----------|-----------|
| AI Framework | Google ADK |
| LLM | Groq (llama-3.1-8b-instant) |
| MCP Server | FastMCP |
| Weather API | Open-Meteo (free, no key) |
| Web Framework | FastAPI |
| Deployment | Google Cloud Run |
| Containerization | Docker |
 
---
 
## 🔧 MCP Tools
 
The MCP server exposes two tools:
 
### `get_current_weather(city, units)`
Fetches live weather conditions for any city:
- Temperature & feels-like
- Humidity & wind speed
- Weather description
- Precipitation & pressure
 
### `get_weather_forecast(city, days)`
Fetches up to 7-day weather forecast:
- Daily max/min temperatures
- Precipitation
- Weather conditions
 
---
 
## 📁 Project Structure
 
```
weather-agent/
├── main.py                          # FastAPI server + chat UI
├── agent/
│   └── weather_agent.py             # ADK LlmAgent wired to MCP
├── mcp_server/
│   └── weather_mcp_server.py        # MCP server with weather tools
├── tests/
│   └── test_weather_agent.py        # Unit tests
├── Dockerfile                       # Cloud Run ready
├── deploy.sh                        # One-command GCP deploy
└── requirements.txt
```
 
---
 
## 🚀 Run Locally
 
### Prerequisites
- Python 3.11+
- Groq API key (free at [console.groq.com](https://console.groq.com))
 
### Steps
 
```bash
# Clone the repo
git clone https://github.com/ishantgupta30/weather-agent.git
cd weather-agent
 
# Install dependencies
pip install -r requirements.txt
 
# Set your API key
export GROQ_API_KEY="your-groq-api-key"
 
# Run the server
python main.py
```
 
Open [http://localhost:8080](http://localhost:8080) in your browser and ask:
> "What's the weather in Delhi?"
 
---
 
## ☁️ Deploy to Cloud Run
 
```bash
# Set your GCP project
export GCP_PROJECT_ID="your-project-id"
export GROQ_API_KEY="your-groq-api-key"
 
# Deploy
chmod +x deploy.sh
./deploy.sh
```
 
---
 
## 💬 Example Queries
 
- "What's the weather in Tokyo right now?"
- "5-day forecast for Mumbai"
- "Is it raining in London?"
- "Weather in New York in Fahrenheit"
 
---
 
## 📋 API Endpoints
 
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Chat UI |
| `/chat` | POST | Send message to agent |
| `/health` | GET | Health check |
 
---
 
## 🎯 Project Submission
 
This project was built as part of an AI agent mini-project focused on **data-to-agent integration** using MCP.
 
**Requirements fulfilled:**
- ✅ Built with Google ADK
- ✅ Uses MCP to connect to external data source
- ✅ Retrieves structured weather data
- ✅ LLM uses retrieved data to generate final response
- ✅ Deployed on Cloud Run
 
---
 
## 📄 License
 
MIT License
 
