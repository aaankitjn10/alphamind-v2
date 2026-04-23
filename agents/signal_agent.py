"""
agents/signal_agent.py
───────────────────────
Reads news context → identifies tradable stock signals across NSE.
Does its own sector-specific searches.
"""

import json
from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from core.llm import get_llm, get_search_tool
from core.state import AgentState, SignalItem
from datetime import date


SYSTEM = """You are a quantitative equity analyst for Indian markets.
Given market news and sector intelligence, identify specific stocks with tradable signals.
Focus only on NSE-listed stocks. Respond with valid JSON only."""


USER_PROMPT = """Market Context:
Sentiment: {sentiment}
Macro: {macro_summary}
Key Themes: {key_themes}

News Items:
{news_summary}

Recent Sector Searches:
{sector_results}

Capital: ₹{capital} | Focus: {focus} | Universe: {universe}

Identify 12-18 stocks with clear signals. Return JSON:
{{
  "signals": [
    {{
      "ticker": "FEDERALBNK",
      "name": "Federal Bank Limited",
      "sector": "Private Banking",
      "signal_type": "MOMENTUM|VALUE|EVENT|MACRO",
      "strength": <1-10>,
      "rationale": "<specific reason — what news/event is driving this>"
    }}
  ]
}}

Rules:
- Max 3 signals per sector
- Must cite specific news or catalyst
- Include mix: 4+ large cap, 4+ mid cap, 2+ small cap
- Focus: {focus}"""


async def signal_agent(state: AgentState) -> dict:
    """
    Agent 2: Identifies specific stock signals from news context.
    Reads: news_items, market_context
    Writes: signals
    """
    print("[SIGNAL AGENT] Starting...")
    search = get_search_tool(max_results=5)
    llm    = get_llm(temperature=0.2)

    mc = state.get("market_context")
    news = state.get("news_items", [])
    focus = state.get("focus", "all")

    # Build sector queries based on focus + themes
    themes = mc.key_themes if mc else []
    sector_queries = [
        f"NSE stocks buy momentum breakout {date.today().strftime('%B %Y')}",
        f"India Q4 FY26 earnings beat stocks NSE",
    ]

    if "banking" in " ".join(themes).lower():
        sector_queries.append("NSE banking stocks outlook April 2026")
    if "infra" in " ".join(themes).lower() or "capital" in " ".join(themes).lower():
        sector_queries.append("NSE infrastructure capital goods stocks 2026")

    focus_map = {
        "momentum": "NSE momentum breakout stocks technical analysis",
        "value":    "NSE undervalued stocks earnings growth 2026",
        "event":    "NSE event driven stocks results M&A news 2026",
    }
    if focus in focus_map:
        sector_queries.append(focus_map[focus])

    sector_results = []
    for q in sector_queries[:3]:
        try:
            res = search.invoke(q)
            if isinstance(res, list):
                sector_results.extend([r.get("content", "") for r in res[:2]])
            elif isinstance(res, str):
                sector_results.append(res)
        except Exception as e:
            print(f"[SIGNAL AGENT] Search error: {e}")

    news_summary = "\n".join([
        f"• {n.headline} ({n.sentiment}) — sectors: {', '.join(n.affected_sectors)}"
        for n in news[:10]
    ])

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM),
        ("human", USER_PROMPT),
    ])

    chain = prompt | llm | JsonOutputParser()

    try:
        result = await chain.ainvoke({
            "sentiment":      mc.sentiment if mc else "NEUTRAL",
            "macro_summary":  mc.macro_summary if mc else "",
            "key_themes":     ", ".join(mc.key_themes) if mc else "",
            "news_summary":   news_summary,
            "sector_results": "\n\n".join(sector_results)[:5000],
            "capital":        f"{state['capital']:,.0f}",
            "focus":          focus,
            "universe":       state.get("universe", "broad"),
        })

        signals = []
        for item in result.get("signals", []):
            try:
                signals.append(SignalItem(**item))
            except Exception as e:
                print(f"[SIGNAL AGENT] Skipping signal: {e}")

        print(f"[SIGNAL AGENT] Done. {len(signals)} signals identified.")
        return {
            "signals": signals,
            "current_step": "signal_done",
        }

    except Exception as e:
        print(f"[SIGNAL AGENT] Error: {e}")
        return {
            "errors": [f"signal_agent: {str(e)}"],
            "current_step": "signal_error",
        }
