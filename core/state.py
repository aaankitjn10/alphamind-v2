"""
core/state.py
─────────────
The single source of truth that every agent reads from and writes to.
LangGraph passes this dict through the entire pipeline.
"""

from typing import Optional, TypedDict, Annotated
from pydantic import BaseModel, Field, model_validator
import operator


# ── Pydantic models (strict validation) ────────────────────────────────────

class NewsItem(BaseModel):
    headline: str
    source: str
    sentiment: str          # POSITIVE | NEGATIVE | NEUTRAL
    affected_sectors: list[str]
    affected_tickers: list[str] = []


class SignalItem(BaseModel):
    ticker: str
    name: str
    sector: str
    signal_type: str        # MOMENTUM | VALUE | EVENT | MACRO
    strength: int           # 1-10
    rationale: str


class AlphaScore(BaseModel):
    ticker: str
    score: float            # 0.0-1.0
    edge: str               # why this has alpha
    risk_level: str         # LOW | MEDIUM | HIGH


class TradeRecommendation(BaseModel):
    ticker: str
    name: str
    sector: str
    action: str             # BUY | SELL
    entry: float
    target: float
    stop_loss: float
    qty: int
    investment: float
    confidence: int         # 40-95
    risk_level: str         # LOW | MEDIUM | HIGH
    rationale: str
    catalyst: str
    news_signal: str
    holding_period: str
    rr_ratio: float = 0.0
    upside_pct: float = 0.0

    @model_validator(mode="after")
    def validate_prices(self):
        if self.action == "BUY":
            assert self.stop_loss < self.entry, \
                f"{self.ticker}: stop_loss {self.stop_loss} must be < entry {self.entry}"
            assert self.target > self.entry, \
                f"{self.ticker}: target {self.target} must be > entry {self.entry}"
        elif self.action == "SELL":
            assert self.stop_loss > self.entry, \
                f"{self.ticker}: stop_loss {self.stop_loss} must be > entry {self.entry}"
            assert self.target < self.entry, \
                f"{self.ticker}: target {self.target} must be < entry {self.entry}"

        gain = abs(self.target - self.entry)
        loss = abs(self.entry - self.stop_loss)
        self.rr_ratio = round(gain / loss, 2) if loss > 0 else 0
        self.upside_pct = round(((self.target - self.entry) / self.entry) * 100, 2)
        self.investment = round(self.qty * self.entry, 2)
        return self


class MarketContext(BaseModel):
    sentiment: str          # BULLISH | NEUTRAL | BEARISH
    nifty_level: float = 0.0
    nifty_support: float = 0.0
    nifty_resistance: float = 0.0
    nifty_view: str = ""
    fii_flow: str = ""      # e.g. "Net buyers ₹683 Cr"
    dii_flow: str = ""
    macro_summary: str = ""
    key_themes: list[str] = []


# ── LangGraph State ─────────────────────────────────────────────────────────

class AgentState(TypedDict):
    # Input params (set by user, never mutated)
    capital: float
    risk_pct: float
    universe: str           # broad | nifty50 | nifty200 | midcap
    focus: str              # all | momentum | value | event

    # Agent outputs (accumulated as pipeline runs)
    news_items: Annotated[list[NewsItem], operator.add]
    signals: Annotated[list[SignalItem], operator.add]
    alpha_scores: list[AlphaScore]
    market_context: Optional[MarketContext]
    raw_trades: list[dict]          # before Pydantic validation
    validated_trades: list[TradeRecommendation]

    # Pipeline control
    errors: Annotated[list[str], operator.add]
    retry_count: int
    current_step: str
