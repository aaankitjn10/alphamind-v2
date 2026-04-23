"""
agents/risk_agent.py
─────────────────────
THE MOST IMPORTANT AGENT.

Fetches REAL current prices from Yahoo Finance (yfinance).
Sizes every position exactly.
Sets stop-loss and target based on real price — no hallucination.
"""

from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from core.llm import get_llm
from core.state import AgentState, AlphaScore
from tools.price_tool import get_batch_prices, get_live_price
import math


SYSTEM = """You are a professional risk manager for an Indian equity trading desk.
You receive stocks with their REAL current market prices (fetched live).
Set precise stop-loss and target levels. Respond with valid JSON only."""


USER_PROMPT = """Portfolio Parameters:
- Capital: ₹{capital}
- Risk per trade: {risk_pct_display}% (max loss = ₹{max_loss})
- Position sizing formula: qty = floor(max_loss / (entry - stop_loss))

REAL LIVE PRICES (fetched right now from Yahoo Finance):
{price_data}

Stocks to size (with alpha scores):
{stocks_text}

Market: {sentiment} | NIFTY at {nifty_level}

For each stock, set:
- entry: use the REAL price provided above (do NOT change it)
- stop_loss: below key technical support (4-8% below entry for BUY)
- target: next resistance / analyst target (10-25% above entry for BUY)
- confidence: 40-95 integer based on alpha score and setup quality
- action: BUY (default) or SELL for short via F&O

CRITICAL RULES:
1. entry = the REAL PRICE provided. Do not invent a price.
2. For BUY: stop_loss MUST be strictly less than entry
3. For BUY: target MUST be strictly greater than entry
4. Minimum R/R = 1.5x (target-entry)/(entry-stop_loss)

Return JSON:
{{
  "trades": [
    {{
      "ticker": "FEDERALBNK",
      "name": "Federal Bank Limited",
      "sector": "Private Banking",
      "action": "BUY",
      "entry": 284.20,
      "target": 325.0,
      "stop_loss": 265.0,
      "confidence": 80,
      "risk_level": "LOW",
      "rationale": "<max 12 words>",
      "catalyst": "<specific near-term catalyst>",
      "news_signal": "<specific news driving this>",
      "holding_period": "2-4 weeks"
    }}
  ]
}}

Return 8-12 best trades. Sector diversity mandatory (max 2 per sector)."""


async def risk_agent(state: AgentState) -> dict:
    """
    Agent 4: Fetches real prices, sizes positions, sets risk levels.
    Reads: alpha_scores, signals, market_context, capital, risk_pct
    Writes: raw_trades
    """
    print("[RISK AGENT] Starting — fetching live prices...")
    llm = get_llm(temperature=0.1)
    mc  = state.get("market_context")
    alpha_scores: list[AlphaScore] = state.get("alpha_scores", [])

    if not alpha_scores:
        return {"errors": ["risk_agent: no alpha scores"], "current_step": "risk_error"}

    capital   = state["capital"]
    risk_pct  = state["risk_pct"]
    max_loss  = capital * risk_pct

    # ── FETCH REAL PRICES ──────────────────────────────────────────────────
    tickers = [a.ticker for a in alpha_scores]
    print(f"[RISK AGENT] Fetching prices for: {', '.join(tickers)}")

    price_data = get_batch_prices(tickers)

    # For any that batch failed, try individually
    failed = [t for t, d in price_data.items() if d["price"] == 0]
    for ticker in failed:
        individual = get_live_price(ticker)
        price_data[ticker] = individual
        if individual["price"] > 0:
            print(f"[RISK AGENT] Individual fetch OK: {ticker} = ₹{individual['price']}")

    # Format price info for prompt
    price_lines = []
    valid_tickers = []
    for ticker, data in price_data.items():
        if data["price"] > 0:
            price_lines.append(f"  {ticker}: ₹{data['price']} (52W: ₹{data.get('52w_low',0)}–₹{data.get('52w_high',0)})")
            valid_tickers.append(ticker)
        else:
            print(f"[RISK AGENT] Could not fetch price for {ticker}, skipping.")

    if len(valid_tickers) < 5:
        return {"errors": ["risk_agent: too few valid prices fetched"], "current_step": "risk_error"}

    # Filter alpha scores to only valid tickers
    valid_alpha = [a for a in alpha_scores if a.ticker in valid_tickers]

    stocks_text = "\n".join([
        f"  {a.ticker} | Alpha: {a.score:.2f} | Risk: {a.risk_level} | Edge: {a.edge}"
        for a in valid_alpha
    ])

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM),
        ("human",  USER_PROMPT),
    ])

    chain = prompt | llm | JsonOutputParser()

    try:
        result = await chain.ainvoke({
            "capital":          f"{capital:,.0f}",
            "risk_pct_display": f"{risk_pct * 100:.0f}",
            "max_loss":         f"{max_loss:,.0f}",
            "price_data":       "\n".join(price_lines),
            "stocks_text":      stocks_text,
            "sentiment":        mc.sentiment if mc else "NEUTRAL",
            "nifty_level":      mc.nifty_level if mc else 0,
        })

        raw_trades = result.get("trades", [])

        # Inject real prices (override any LLM drift)
        for trade in raw_trades:
            ticker = trade.get("ticker", "")
            real_price = price_data.get(ticker, {}).get("price", 0)
            if real_price > 0:
                trade["entry"] = real_price   # FORCE real price

            # Calculate qty from real price
            entry = trade.get("entry", 0)
            sl    = trade.get("stop_loss", 0)
            if entry > 0 and sl > 0 and entry != sl:
                trade["qty"] = max(1, math.floor(max_loss / abs(entry - sl)))
            else:
                trade["qty"] = 1

            trade["investment"] = round(trade.get("qty", 1) * entry, 2)

        print(f"[RISK AGENT] Done. {len(raw_trades)} raw trades with real prices.")
        return {
            "raw_trades":    raw_trades,
            "current_step":  "risk_done",
        }

    except Exception as e:
        print(f"[RISK AGENT] Error: {e}")
        return {
            "errors": [f"risk_agent: {str(e)}"],
            "current_step": "risk_error",
        }
