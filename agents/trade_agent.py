"""
agents/trade_agent.py
──────────────────────
Final agent. Validates every trade through Pydantic.
Any trade with invalid prices is dropped — no bad data reaches the UI.
Also computes final R/R and upside %.
"""

from core.state import AgentState, TradeRecommendation
import math


MIN_RR       = 1.5    # minimum risk/reward ratio
MAX_TRADES   = 12
MIN_TRADES   = 6


async def trade_agent(state: AgentState) -> dict:
    """
    Agent 5: Validates raw_trades through Pydantic. Filters bad data.
    Reads: raw_trades, capital, risk_pct
    Writes: validated_trades
    """
    print("[TRADE AGENT] Validating trades...")
    raw_trades = state.get("raw_trades", [])
    capital    = state["capital"]
    risk_pct   = state["risk_pct"]
    max_loss   = capital * risk_pct

    validated = []
    rejected  = []

    for trade in raw_trades:
        try:
            # Ensure qty is calculated
            entry = float(trade.get("entry", 0))
            sl    = float(trade.get("stop_loss", 0))
            target = float(trade.get("target", 0))

            if entry <= 0:
                rejected.append(f"{trade.get('ticker','?')}: entry=0")
                continue

            # Recalculate qty from real price + risk
            diff = abs(entry - sl)
            if diff > 0:
                trade["qty"] = max(1, math.floor(max_loss / diff))
            else:
                rejected.append(f"{trade.get('ticker','?')}: entry==stop_loss")
                continue

            trade["investment"] = round(trade["qty"] * entry, 2)

            # Pydantic validates price logic (stop_loss < entry for BUY, etc.)
            rec = TradeRecommendation(**trade)

            # Filter by R/R
            if rec.rr_ratio < MIN_RR:
                rejected.append(f"{rec.ticker}: R/R={rec.rr_ratio:.1f} < {MIN_RR}")
                continue

            validated.append(rec)

        except Exception as e:
            rejected.append(f"{trade.get('ticker','?')}: {str(e)[:80]}")

    # Deduplicate by ticker (keep highest confidence)
    seen = {}
    for t in validated:
        if t.ticker not in seen or t.confidence > seen[t.ticker].confidence:
            seen[t.ticker] = t
    validated = list(seen.values())

    # Sort by confidence descending, cap at MAX_TRADES
    validated.sort(key=lambda x: x.confidence, reverse=True)
    validated = validated[:MAX_TRADES]

    if rejected:
        print(f"[TRADE AGENT] Rejected {len(rejected)} trades: {'; '.join(rejected[:5])}")

    if len(validated) < MIN_TRADES:
        return {
            "errors": [f"trade_agent: only {len(validated)} valid trades (need {MIN_TRADES})"],
            "current_step": "trade_error",
        }

    print(f"[TRADE AGENT] Done. {len(validated)} validated trades ready.")
    return {
        "validated_trades": validated,
        "current_step":     "complete",
    }
