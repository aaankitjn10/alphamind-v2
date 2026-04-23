"""
api/server.py
──────────────
FastAPI backend. Runs the LangGraph pipeline on POST /analyse.
Streams progress via WebSocket /ws/{run_id}.
"""

import asyncio
import json
import uuid
from datetime import date
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from core.pipeline import run_pipeline
from core.state    import AgentState, TradeRecommendation, MarketContext

app = FastAPI(title="AlphaMind v2 API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── In-memory run store (replace with Redis for prod) ──────────────────────
runs: dict[str, dict] = {}


# ── Request / Response models ───────────────────────────────────────────────

class AnalyseRequest(BaseModel):
    capital:  float = 500_000
    risk:     str   = "moderate"   # conservative | moderate | aggressive
    universe: str   = "broad"
    focus:    str   = "all"


class TradeOut(BaseModel):
    ticker:         str
    name:           str
    sector:         str
    action:         str
    entry:          float
    target:         float
    stop_loss:      float
    qty:            int
    investment:     float
    confidence:     int
    risk_level:     str
    rationale:      str
    catalyst:       str
    news_signal:    str
    holding_period: str
    rr_ratio:       float
    upside_pct:     float


class AnalyseResponse(BaseModel):
    run_id:         str
    analysis_date:  str
    sentiment:      str
    nifty_view:     str
    macro_summary:  str
    key_themes:     list[str]
    trades:         list[TradeOut]
    errors:         list[str]


# ── Helpers ─────────────────────────────────────────────────────────────────

RISK_MAP = {"conservative": 0.01, "moderate": 0.02, "aggressive": 0.03}


def trade_to_dict(t: TradeRecommendation) -> dict:
    return {
        "ticker":         t.ticker,
        "name":           t.name,
        "sector":         t.sector,
        "action":         t.action,
        "entry":          t.entry,
        "target":         t.target,
        "stop_loss":      t.stop_loss,
        "qty":            t.qty,
        "investment":     t.investment,
        "confidence":     t.confidence,
        "risk_level":     t.risk_level,
        "rationale":      t.rationale,
        "catalyst":       t.catalyst,
        "news_signal":    t.news_signal,
        "holding_period": t.holding_period,
        "rr_ratio":       t.rr_ratio,
        "upside_pct":     t.upside_pct,
    }


def state_to_response(run_id: str, state: AgentState) -> dict:
    mc: MarketContext | None = state.get("market_context")
    trades = [trade_to_dict(t) for t in state.get("validated_trades", [])]

    return {
        "run_id":        run_id,
        "analysis_date": date.today().isoformat(),
        "sentiment":     mc.sentiment     if mc else "NEUTRAL",
        "nifty_view":    mc.nifty_view    if mc else "",
        "macro_summary": mc.macro_summary if mc else "",
        "key_themes":    mc.key_themes    if mc else [],
        "trades":        trades,
        "errors":        state.get("errors", []),
    }


# ── Routes ───────────────────────────────────────────────────────────────────

@app.post("/analyse", response_model=AnalyseResponse)
async def analyse(req: AnalyseRequest):
    """Run the full 5-agent pipeline synchronously. Returns when complete."""
    run_id   = str(uuid.uuid4())[:8]
    risk_pct = RISK_MAP.get(req.risk, 0.02)

    runs[run_id] = {"status": "running", "step": "init"}

    state = await run_pipeline(
        capital  = req.capital,
        risk_pct = risk_pct,
        universe = req.universe,
        focus    = req.focus,
    )

    runs[run_id] = {"status": "done", "state": state}
    return state_to_response(run_id, state)


@app.websocket("/ws/{run_id}")
async def ws_progress(websocket: WebSocket, run_id: str):
    """
    Stream pipeline progress to the frontend.
    Usage: connect before calling POST /analyse, poll for step updates.
    """
    await websocket.accept()
    try:
        last_step = None
        for _ in range(300):   # 5 min timeout
            run = runs.get(run_id, {})
            step = run.get("step", "init")

            if step != last_step:
                await websocket.send_json({"step": step, "status": run.get("status", "running")})
                last_step = step

            if run.get("status") == "done":
                state = run.get("state")
                if state:
                    await websocket.send_json({
                        "step":   "complete",
                        "status": "done",
                        "result": state_to_response(run_id, state),
                    })
                break

            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass


@app.get("/health")
def health():
    return {"status": "ok", "version": "2.0"}


# ── Serve frontend in production ─────────────────────────────────────────────
try:
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="static")
except Exception:
    @app.get("/")
    def root():
        return {"message": "AlphaMind v2 API — run frontend separately in dev"}
