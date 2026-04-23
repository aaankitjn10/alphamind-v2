"""
agents/news_agent.py
─────────────────────
Searches for real NSE market news using Tavily.
Extracts structured NewsItems and MarketContext.
"""

import json
from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from core.llm import get_llm, get_search_tool
from core.state import AgentState, NewsItem, MarketContext
from datetime import date


SYSTEM = """You are a financial news analyst specialising in Indian equity markets (NSE/BSE).
You will receive raw search results and extract structured market intelligence.
Always respond with valid JSON only — no markdown, no explanation."""


USER_PROMPT = """Today: {today}
Universe: {universe}

Search results:
{search_results}

Extract and return JSON:
{{
  "market_context": {{
    "sentiment": "BULLISH|NEUTRAL|BEARISH",
    "nifty_level": <float or 0>,
    "nifty_support": <float>,
    "nifty_resistance": <float>,
    "nifty_view": "<1-2 sentence outlook>",
    "fii_flow": "<e.g. Net buyers ₹500 Cr or Net sellers ₹1200 Cr>",
    "dii_flow": "<similar>",
    "macro_summary": "<3-4 sentences covering RBI, crude, USD/INR, global cues>",
    "key_themes": ["theme1", "theme2", "theme3", "theme4"]
  }},
  "news_items": [
    {{
      "headline": "<concise headline>",
      "source": "<source name>",
      "sentiment": "POSITIVE|NEGATIVE|NEUTRAL",
      "affected_sectors": ["Banking", "IT"],
      "affected_tickers": ["HDFCBANK", "TCS"]
    }}
  ]
}}

Return 5-10 news items. Only include items relevant to NSE equities."""


async def news_agent(state: AgentState) -> dict:
    """
    Agent 1: Fetches real news via Tavily, extracts structured intelligence.
    Writes: news_items, market_context
    """
    print("[NEWS AGENT] Starting...")
    search = get_search_tool(max_results=6)
    llm    = get_llm(temperature=0.1)

    today = date.today().strftime("%d %B %Y")
    universe_map = {
        "broad":   "entire NSE (large, mid, small cap)",
        "nifty50": "NIFTY 50",
        "nifty200": "NIFTY 200",
        "midcap":  "NIFTY Midcap 150",
    }

    # Run parallel searches
    queries = [
        f"NSE India stock market news today {today}",
        f"FII DII activity NSE India {date.today().strftime('%B %Y')}",
        f"RBI monetary policy India crude oil USD INR {date.today().strftime('%B %Y')}",
        f"India Q4 FY26 earnings results NSE sector outlook",
    ]

    all_results = []
    for q in queries:
        try:
            results = search.invoke(q)
            if isinstance(results, list):
                for r in results:
                    all_results.append(f"[{r.get('title','')}]\n{r.get('content','')}\nURL: {r.get('url','')}")
            elif isinstance(results, str):
                all_results.append(results)
        except Exception as e:
            print(f"[NEWS AGENT] Search error: {e}")

    search_text = "\n\n---\n\n".join(all_results[:12])

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM),
        ("human", USER_PROMPT),
    ])

    chain = prompt | llm | JsonOutputParser()

    try:
        result = await chain.ainvoke({
            "today": today,
            "universe": universe_map.get(state["universe"], state["universe"]),
            "search_results": search_text[:8000],  # token limit
        })

        # Parse MarketContext
        mc_raw = result.get("market_context", {})
        market_context = MarketContext(**mc_raw)

        # Parse NewsItems
        news_items = []
        for item in result.get("news_items", []):
            try:
                news_items.append(NewsItem(**item))
            except Exception as e:
                print(f"[NEWS AGENT] Skipping news item: {e}")

        print(f"[NEWS AGENT] Done. {len(news_items)} items | Sentiment: {market_context.sentiment}")
        return {
            "news_items": news_items,
            "market_context": market_context,
            "current_step": "news_done",
        }

    except Exception as e:
        print(f"[NEWS AGENT] Error: {e}")
        return {
            "errors": [f"news_agent: {str(e)}"],
            "current_step": "news_error",
        }
