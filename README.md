# Weather Intelligence System

MCP server + agent + dashboard for weather queries on Databricks.

**Weather API:** Open-Meteo (free, no API key, global coverage)  
**Auth:** None required

## Architecture

```
User Question
     ↓
Agent Bricks Agent (decides which tool to call)
     ↓
MCP Server (Databricks App)
     ↓
Weather Adapter (calls Open-Meteo API)
     ↓
Open-Meteo API
     ↓
Structured Weather Data
     ↓
Agent Reasoning
     ↓
Natural Language Answer
```

**Flow:**
1. User asks weather question
2. Agent calls appropriate MCP tool
3. MCP server delegates to weather adapter
4. Adapter fetches real data from Open-Meteo
5. Data flows back through stack
6. Agent reasons over data and responds

**Key principle:** Agent never invents weather data. All facts come from MCP tool calls.

## Why Open-Meteo?

* Free, no API key, no authentication
* Current weather + 7-day forecast
* Global coverage via geocoding
* Reliable, well-documented

## Project Structure

```
weather-intelligence-system/
├── mcp_server/
│   ├── weather_mcp_server.py    # FastMCP server
│   ├── weather_adapter.py       # Open-Meteo API client
│   ├── requirements.txt
│   └── app.yaml
├── dashboard/
│   ├── app.py                   # Flask dashboard app
│   ├── query_logger.py          # Simple query logging
│   ├── templates/
│   │   └── index.html           # Dashboard UI
│   ├── requirements.txt
│   └── app.yaml
├── agent/
│   ├── agent_server/
│   │   └── agent.py             # OpenAI Agents SDK agent
│   ├── app.yaml
│   ├── manifest.yaml
│   └── pyproject.toml
└── README.md
```

## MCP Tools

### 1. `get_current_weather(location: str)`

Returns current weather (temperature_c, apparent_temperature_c, humidity, wind_speed_kmh, conditions, precipitation_mm, observed_at).

### 2. `get_forecast(location: str, days: int = 5)`

Returns 1-7 day forecast. Each day has: date, high_c, low_c, precipitation_probability, precipitation_mm, wind_speed_kmh, conditions.

### 3. `predict_umbrella_needed(location: str, date: str)`

Rule-based umbrella recommendation (YYYY-MM-DD date, within next 7 days).

**Rule:** Umbrella recommended if precipitation_probability ≥ 40% OR precipitation_mm ≥ 2mm.

Returns umbrella_needed (bool) with reason explaining which threshold(s) triggered.

### 4. `compare_weather(locations: list, date: str = None)`

Compare 2+ locations. Returns suitability_score (0-100): `100 - (precip_prob × 0.5) - (precip_mm × 2) - (wind_kmh × 0.3)`

## Setup

### Local Development

```bash
cd mcp_server
pip install -r requirements.txt
python weather_mcp_server.py
```

Server: `http://localhost:8000`

**Verify:**
```python
# Test each tool returns real data
get_current_weather("Chicago, IL")  # success=True, temp reasonable
get_forecast("Austin, TX", 5)       # 5 days returned
predict_umbrella_needed("Chicago", "2026-08-10")  # reasoning present
```

### Databricks Apps Deployment

Deploy 3 apps:

**1. MCP Server**
```bash
# Apps → Create app → Custom
Name: mcp-server-weather
Source: /Users/<your-email>/weather-intelligence-system/mcp_server/
# Copy app URL after deploy
```

**2. Agent** (OpenAI Agents SDK included in `/agent`)
```bash
Name: agent-weather
Source: /Users/<your-email>/weather-intelligence-system/agent/
# Update agent.py line 21 with MCP server URL
# System prompt already set (lines 32-47)
```

**3. Dashboard**
```bash
Name: weather-dashboard
Source: /Users/<your-email>/weather-intelligence-system/dashboard/
```

### Agent Bricks (Alternative)

1. AI Gateway → MCPs → Add MCP (paste MCP server URL)
2. Verify 4 tools appear
3. Create agent, add MCP under Tools, set system prompt (see below)

### Agent System Prompt

```
You are a weather assistant. Use weather MCP tools to answer questions.

RULES:
- NEVER invent weather data
- Always call a weather tool before stating weather facts
- Use get_current_weather for "now" questions
- Use get_forecast for future questions
- Use predict_umbrella_needed for umbrella questions (include specific date)
- If location fails, ask for clarification
- If API fails, say so - don't guess
- Distinguish observed vs forecast weather
- Explain reasoning for recommendations
- Be explicit about units (°C/°F)
- For comparisons, get data for all locations first
- Dates beyond 7 days: explain limitation
```

## Verification

Test these questions through your agent:

1. "What is the weather in Chicago right now?" → tool called, real data
2. "Austin forecast for 5 days" → 5 days returned
3. "Need umbrella in Chicago tomorrow?" → date calculated, reasoning given
4. "Weather in Narnia" → error handled, no hallucination
5. "Weather in Chicago in 2 weeks" → limitation explained (7-day max)

## Limitations

* 7-day forecast max
* No historical data
* City-level only (no hyperlocal)
* No severe alerts
* Rule-based umbrella logic (precip_prob ≥ 40% OR precip_mm ≥ 2mm)
* No caching

## Dashboard

Live demo UI in `dashboard/`. Test tools, view query history.

**Local run:**
```bash
cd dashboard
pip install -r requirements.txt
python app.py  # http://localhost:8002
```

## API Details

**Open-Meteo Endpoints:**
* Geocoding: `https://geocoding-api.open-meteo.com/v1/search`
* Weather: `https://api.open-meteo.com/v1/forecast`

**No API key needed.** Free tier: current weather + 7-day forecast.
