"""
agents/alpha_agent.py
──────────────────────
Scores each signal for real edge. Filters weak ones.
Only top-scoring signals proceed to Risk Agent.
"""

from langchain.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from core.llm import get_llm
from core.state import AgentState, AlphaScore


SYSTEM = """You are a hedge fund alpha analyst. Your job is to ruthlessly filter stock signals.
Most signals have NO edge — the news is already priced in. Identify the ones that don't.
Respond with valid JSON only."""


USER_PROMPT = """Market Sentiment: {sentiment}
FII Flow: {fii_flow}
DII Flow: {dii_flow}

Stock Signals to Evaluate:
{signals_text}

For each signal, score its ALPHA (genuine tradable edge) from 0.0 to 1.0.

Alpha is HIGH when:
- News is recent and NOT yet fully priced in
- Institutional flow supports the direction
- Technical setup supports entry (above key MAs, RSI not overbought)
- Catalyst is near-term and specific

Alpha is LOW when:
- News is old / widely known
- Stock already moved 10%+ on the news
- Sector is crowded / consensus trade
- No clear near-term catalyst

Return JSON:
{{
  "alpha_scores": [
    {{
      "ticker": "FEDERALBNK",
      "score": 0.78,
      "edge": "<specific reason this has alpha>",
      "risk_level": "LOW|MEDIUM|HIGH"
    }}
  ]
}}

Include ALL signals but score honestly. Scores below 0.45 will be filtered automatically."""


async def alpha_agent(state: AgentState) -> dict:
    """
    Agent 3: Scores each signal for genuine alpha.
    Reads: signals, market_context
    Writes: alpha_scores (only score >= 0.45 pass to risk agent)
    """
    print("[ALPHA AGENT] Starting...")
    llm = get_llm(temperature=0.1)
    mc  = state.get("market_context")
    signals = state.get("signals", [])

    if not signals:
        return {"errors": ["alpha_agent: no signals to score"], "current_step": "alpha_error"}

    signals_text = "\n".join([
        f"{i+1}. {s.ticker} ({s.sector}) | {s.signal_type} | Strength: {s.strength}/10\n"
        f"   Rationale: {s.rationale}"
        for i, s in enumerate(signals)
    ])

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM),
        ("human",  USER_PROMPT),
    ])

    chain = prompt | llm | JsonOutputParser()

    try:
        result = await chain.ainvoke({
            "sentiment": mc.sentiment if mc else "NEUTRAL",
            "fii_flow":  mc.fii_flow  if mc else "Unknown",
            "dii_flow":  mc.dii_flow  if mc else "Unknown",
            "signals_text": signals_text[:6000],
        })

        alpha_scores = []
        for item in result.get("alpha_scores", []):
            try:
                score = AlphaScore(**item)
                if score.score >= 0.45:      # filter weak signals
                    alpha_scores.append(score)
            except Exception as e:
                print(f"[ALPHA AGENT] Skipping score: {e}")

        # Sort by score descending, keep top 15
        alpha_scores.sort(key=lambda x: x.score, reverse=True)
        alpha_scores = alpha_scores[:15]

        print(f"[ALPHA AGENT] Done. {len(alpha_scores)} signals passed alpha filter.")
        return {
            "alpha_scores":  alpha_scores,
            "current_step":  "alpha_done",
        }

    except Exception as e:
        print(f"[ALPHA AGENT] Error: {e}")
        return {
            "errors": [f"alpha_agent: {str(e)}"],
            "current_step": "alpha_error",
        }
