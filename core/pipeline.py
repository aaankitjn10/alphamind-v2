"""
core/pipeline.py
─────────────────
LangGraph StateGraph that orchestrates all 5 agents.

Flow:
  news_agent → signal_agent → alpha_agent → risk_agent → trade_agent
                                                    ↑ retry if < MIN_TRADES
"""

from langgraph.graph import StateGraph, END
from core.state import AgentState, MarketContext
from agents.news_agent   import news_agent
from agents.signal_agent import signal_agent
from agents.alpha_agent  import alpha_agent
from agents.risk_agent   import risk_agent
from agents.trade_agent  import trade_agent


MAX_RETRIES = 2


def should_retry(state: AgentState) -> str:
    """Conditional edge: retry risk+trade if not enough valid trades."""
    step         = state.get("current_step", "")
    retry_count  = state.get("retry_count", 0)
    validated    = state.get("validated_trades", [])
    errors       = state.get("errors", [])

    if step == "complete" and len(validated) >= 6:
        return "done"

    if retry_count >= MAX_RETRIES:
        return "done"   # give up, return whatever we have

    trade_errors = [e for e in errors if "trade_agent" in e or "risk_agent" in e]
    if trade_errors and retry_count < MAX_RETRIES:
        return "retry"

    return "done"


def increment_retry(state: AgentState) -> dict:
    return {"retry_count": state.get("retry_count", 0) + 1}


def build_pipeline() -> StateGraph:
    graph = StateGraph(AgentState)

    # Add all agent nodes
    graph.add_node("news_agent",   news_agent)
    graph.add_node("signal_agent", signal_agent)
    graph.add_node("alpha_agent",  alpha_agent)
    graph.add_node("risk_agent",   risk_agent)
    graph.add_node("trade_agent",  trade_agent)
    graph.add_node("retry_bump",   increment_retry)

    # Linear flow
    graph.set_entry_point("news_agent")
    graph.add_edge("news_agent",   "signal_agent")
    graph.add_edge("signal_agent", "alpha_agent")
    graph.add_edge("alpha_agent",  "risk_agent")
    graph.add_edge("risk_agent",   "trade_agent")

    # Conditional: retry risk+trade or finish
    graph.add_conditional_edges(
        "trade_agent",
        should_retry,
        {
            "done":  END,
            "retry": "retry_bump",
        },
    )
    graph.add_edge("retry_bump", "risk_agent")

    return graph.compile()


# Default initial state
def make_initial_state(
    capital: float   = 500_000,
    risk_pct: float  = 0.02,
    universe: str    = "broad",
    focus: str       = "all",
) -> AgentState:
    return AgentState(
        capital=capital,
        risk_pct=risk_pct,
        universe=universe,
        focus=focus,
        news_items=[],
        signals=[],
        alpha_scores=[],
        market_context=None,
        raw_trades=[],
        validated_trades=[],
        errors=[],
        retry_count=0,
        current_step="init",
    )


async def run_pipeline(
    capital: float   = 500_000,
    risk_pct: float  = 0.02,
    universe: str    = "broad",
    focus: str       = "all",
) -> AgentState:
    """Run the full 5-agent pipeline and return final state."""
    pipeline = build_pipeline()
    initial  = make_initial_state(capital, risk_pct, universe, focus)
    final    = await pipeline.ainvoke(initial)
    return final
