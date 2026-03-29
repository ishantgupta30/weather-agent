import os
import sys
from pathlib import Path
from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, StdioServerParameters

def create_weather_agent() -> LlmAgent:
    mcp_server_script = str(
        Path(__file__).parent.parent / "mcp_server" / "weather_mcp_server.py"
    )
    mcp_toolset = MCPToolset(
        connection_params=StdioServerParameters(
            command=sys.executable,
            args=[mcp_server_script],
            env=None,
        )
    )
    agent = LlmAgent(
        name="WeatherIntelligenceAgent",
        model="groq/llama-3.1-8b-instant",
        description="Weather assistant using MCP.",
        instruction="""You are WeatherBot, a friendly weather assistant.
When asked about weather, use get_current_weather tool for current conditions.
Use get_weather_forecast for forecasts. Always use the tools, never make up data.
Present results clearly with temperature, humidity, wind and practical advice.""",
        tools=[mcp_toolset],
    )
    return agent
