# AlphaMind v2 — Multi-Agent NSE Trading Intelligence

> **LangGraph · Gemini 1.5 Pro · Real-time NSE prices · FastAPI · React + TypeScript**

A production-grade multi-agent AI system that analyses Indian equity markets and generates validated trade recommendations using real live prices — built to demonstrate end-to-end agentic AI product development.

---

## Architecture

```
User Request (capital, risk, universe, focus)
           │
           ▼
  LangGraph StateGraph (Orchestrator)
           │
     ┌─────┼──────┬──────────┬──────────┐
     ▼     ▼      ▼          ▼          ▼
  Agent1 Agent2 Agent3    Agent4     Agent5
  NEWS   SIGNAL ALPHA     RISK       TRADE
  │      │      │         │          │
  Tavily Tavily LLM only  yfinance   Pydantic
  search search scores    REAL CMP   validate
                edge      live price R/R≥1.5x
     └─────┴──────┴──────────┴──────────┘
                           │
                    Shared TypedDict State
                           │
                    FastAPI + React Dashboard
```

**What makes it genuinely multi-agent vs fake:**

| | Single prompt (v1) | AlphaMind v2 |
|-|-------------------|--------------|
| LLM calls | 1 | 5 separate Gemini calls |
| Real tools | None | Tavily search + yfinance |
| State | One response | TypedDict flows through graph |
| Price accuracy | Hallucinated | Fetched from Yahoo Finance |
| Validation | JS if-check | Pydantic assertions |
| Retries | None | Per-agent via conditional edges |

---

## Quick Start

```bash
git clone https://github.com/aaankitjn10/alphamind-v2
cd alphamind-v2

python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Add keys to .env:
# GOOGLE_API_KEY  → https://aistudio.google.com  (free)
# TAVILY_API_KEY  → https://tavily.com            (1000 free/month)

# Test without frontend
python run.py --capital 500000 --risk moderate

# Start API
uvicorn api.server:app --reload --port 8000

# Start frontend (new terminal)
cd frontend && npm install && npm run dev
# → http://localhost:3000
```

**Or with Make:**
```bash
make install   # all deps
make dev       # backend + frontend together
make test      # pytest
make docker-up # Docker
```

---

## API

```
POST /analyse
{
  "capital": 500000,
  "risk": "moderate",       # conservative | moderate | aggressive
  "universe": "broad",      # broad | nifty50 | nifty200 | midcap
  "focus": "all"            # all | momentum | value | event
}

→ Returns validated trades with real NSE prices, position sizes, R/R ratios

GET /health → { "status": "ok", "version": "2.0" }
GET /docs   → Swagger UI
```

---

## Project Structure

```
alphamind-v2/
├── agents/
│   ├── news_agent.py       # Tavily → NewsItems + MarketContext
│   ├── signal_agent.py     # Sector scan → 12-18 SignalItems
│   ├── alpha_agent.py      # Scores signals, filters weak ones
│   ├── risk_agent.py       # yfinance real prices + position sizing
│   └── trade_agent.py      # Pydantic validation + R/R filter + dedup
├── core/
│   ├── state.py            # TypedDict + Pydantic models (source of truth)
│   ├── llm.py              # Gemini 1.5 Pro + Tavily initialisation
│   └── pipeline.py         # LangGraph StateGraph + retry edges
├── tools/
│   └── price_tool.py       # yfinance NSE price fetcher (TICKER.NS)
├── api/
│   └── server.py           # FastAPI REST + WebSocket
├── frontend/
│   └── src/
│       ├── components/     # Header · ConfigPanel · AgentPipeline
│       │                   # MarketSummary · TradeTable · EmptyState
│       ├── hooks/          # useAnalysis (pipeline state)
│       ├── lib/            # api.ts (typed fetch client)
│       ├── types/          # TypeScript ↔ Pydantic type mirror
│       └── styles/         # Full dark terminal CSS
├── tests/
│   └── test_pipeline.py    # pytest: price logic, position sizing
├── run.py                  # CLI (no frontend needed)
├── Makefile
├── Dockerfile
└── docker-compose.yml
```

---

## Key Engineering Decisions

**Real prices, not hallucinated ones.** Risk Agent fetches live NSE CMP via yfinance *before* calling Gemini. It then hard-overrides the LLM's entry price with the real fetched value — the model cannot substitute a wrong number.

**Pydantic as the final gate.** `TradeRecommendation` has a `@model_validator` that asserts `stop_loss < entry` for BUY and `target > entry` for BUY. Violations raise and the trade is dropped — not silently patched.

**Position sizing is exact.** `qty = floor((capital × risk_pct) / (entry − stop_loss))`. At ₹5L capital, 2% risk (₹10K max loss), with a ₹19 stop gap → 526 shares exactly.

**Retry without restarting.** LangGraph conditional edge: if fewer than 6 trades pass validation, route back to Risk Agent only (not the full pipeline). Max 2 retries.

---

## Tech Stack

| Layer | Library | Why |
|-------|---------|-----|
| LLM | `langchain-google-genai` Gemini 1.5 Pro | Best context window, generous free tier |
| Agent graph | `langgraph` StateGraph | Stateful orchestration + conditional routing |
| Search | `tavily-python` | LLM-optimised, structured results |
| Prices | `yfinance` | Free, reliable, NSE `.NS` supported |
| Validation | `pydantic` v2 | Model-level assertions, not ad hoc checks |
| API | `fastapi` + `uvicorn` | Async, typed, auto Swagger docs |
| Frontend | React 18 + TypeScript + Vite | Typed, fast |
| Charts | Recharts | Sector exposure bar chart |
| Tests | pytest | Unit tests for price logic + position sizing |
| Deploy | Docker + docker-compose | Reproducible |

---

*Built by Ankit Jain — AI Product Manager*
*Demonstrating: LangGraph multi-agent systems · LLM tool use · full-stack AI product · fintech domain depth*
