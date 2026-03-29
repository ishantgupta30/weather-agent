import asyncio
import json
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

sys.path.insert(0, str(Path(__file__).parent))
from agent.weather_agent import create_weather_agent

session_service = None
runner = None
APP_NAME = "weather-agent"

@asynccontextmanager
async def lifespan(app: FastAPI):
    global session_service, runner
    print("🚀 Starting Weather Intelligence Agent …")
    agent = create_weather_agent()
    session_service = InMemorySessionService()
    runner = Runner(agent=agent, app_name=APP_NAME, session_service=session_service)
    print("✅ Agent ready.")
    yield
    print("🛑 Shutting down …")

app = FastAPI(title="Weather Intelligence Agent", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = "default-user"

class ChatResponse(BaseModel):
    response: str
    session_id: str
    user_id: str

async def get_or_create_session(user_id, session_id):
    if session_id:
        try:
            s = await session_service.get_session(app_name=APP_NAME, user_id=user_id, session_id=session_id)
            if s:
                return session_id
        except:
            pass
    session = await session_service.create_session(app_name=APP_NAME, user_id=user_id)
    return session.id

async def run_agent(user_id, session_id, message):
    content = genai_types.Content(role="user", parts=[genai_types.Part(text=message)])
    parts = []
    async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
        if event.is_final_response() and event.content:
            for part in event.content.parts:
                if hasattr(part, 'text') and part.text:
                    parts.append(part.text)
    return "\n".join(parts) or "Sorry, could not get a response."

@app.get("/", response_class=HTMLResponse)
async def root():
    return HTMLResponse(content="""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Weather Intelligence Agent</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: 'Segoe UI', sans-serif; background: #0f172a; color: #e2e8f0; min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; }
    .container { width: 100%; max-width: 700px; padding: 2rem; }
    h1 { text-align: center; font-size: 1.8rem; color: #38bdf8; margin-bottom: 0.5rem; }
    .subtitle { text-align: center; color: #94a3b8; margin-bottom: 2rem; font-size: 0.95rem; }
    .chat-box { background: #1e293b; border-radius: 12px; padding: 1.5rem; min-height: 300px; max-height: 500px; overflow-y: auto; margin-bottom: 1rem; display: flex; flex-direction: column; gap: 1rem; }
    .msg { padding: 0.75rem 1rem; border-radius: 8px; max-width: 85%; line-height: 1.5; white-space: pre-wrap; }
    .msg.user { background: #0369a1; align-self: flex-end; }
    .msg.agent { background: #1e3a5f; align-self: flex-start; border-left: 3px solid #38bdf8; }
    .input-row { display: flex; gap: 0.75rem; }
    input { flex: 1; padding: 0.75rem 1rem; border-radius: 8px; border: 1px solid #334155; background: #1e293b; color: #e2e8f0; font-size: 1rem; outline: none; }
    input:focus { border-color: #38bdf8; }
    button { padding: 0.75rem 1.5rem; border-radius: 8px; border: none; background: #0369a1; color: white; font-size: 1rem; cursor: pointer; }
    button:hover { background: #0284c7; }
    button:disabled { background: #334155; cursor: not-allowed; }
    .examples { margin-top: 1rem; display: flex; flex-wrap: wrap; gap: 0.5rem; justify-content: center; }
    .chip { padding: 0.4rem 0.9rem; border-radius: 20px; background: #1e293b; border: 1px solid #334155; cursor: pointer; font-size: 0.85rem; color: #94a3b8; }
    .chip:hover { border-color: #38bdf8; color: #38bdf8; }
  </style>
</head>
<body>
  <div class="container">
    <h1>🌤 Weather Intelligence Agent</h1>
    <p class="subtitle">Powered by Google ADK & MCP</p>
    <div class="chat-box" id="chatBox">
      <div class="msg agent">Hello! Ask me about weather in any city! 🌍</div>
    </div>
    <div class="input-row">
      <input id="msgInput" placeholder="e.g. What's the weather in Tokyo?" onkeydown="if(event.key==='Enter')send()" />
      <button id="sendBtn" onclick="send()">Send</button>
    </div>
    <div class="examples">
      <span class="chip" onclick="ask('Current weather in London')">London</span>
      <span class="chip" onclick="ask('5-day forecast for New York')">NYC forecast</span>
      <span class="chip" onclick="ask('Weather in Delhi today')">Delhi</span>
      <span class="chip" onclick="ask('Is it raining in Mumbai?')">Mumbai</span>
    </div>
  </div>
  <script>
    let sessionId = null;
    const chatBox = document.getElementById('chatBox');
    const input = document.getElementById('msgInput');
    const btn = document.getElementById('sendBtn');
    function ask(text) { input.value = text; send(); }
    function addMsg(text, role) {
      const el = document.createElement('div');
      el.className = 'msg ' + role;
      el.textContent = text;
      chatBox.appendChild(el);
      chatBox.scrollTop = chatBox.scrollHeight;
      return el;
    }
    async function send() {
      const msg = input.value.trim();
      if (!msg) return;
      input.value = '';
      btn.disabled = true;
      addMsg(msg, 'user');
      const loading = addMsg('Fetching weather data…', 'agent');
      try {
        const res = await fetch('/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: msg, session_id: sessionId, user_id: 'default-user' })
        });
        const data = await res.json();
        if (data.session_id) sessionId = data.session_id;
        loading.remove();
        addMsg(data.response || data.detail || 'Error getting response', 'agent');
      } catch (e) {
        loading.textContent = 'Error: ' + e.message;
      }
      btn.disabled = false;
      input.focus();
    }
  </script>
</body>
</html>
""")

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/chat")
async def chat(req: ChatRequest):
    if not runner:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    try:
        sid = await get_or_create_session(req.user_id, req.session_id)
        response = await run_agent(req.user_id, sid, req.message)
        return {"response": response, "session_id": sid, "user_id": req.user_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=False)
