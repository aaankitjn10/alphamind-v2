"""
run.py
───────
CLI runner. Test the pipeline without starting the server.
Usage: python run.py --capital 500000 --risk moderate --universe broad
"""

import asyncio
import argparse
from core.pipeline import run_pipeline


async def main(capital, risk, universe, focus):
    risk_map = {"conservative": 0.01, "moderate": 0.02, "aggressive": 0.03}
    risk_pct = risk_map.get(risk, 0.02)

    print(f"\n{'='*60}")
    print(f"  AlphaMind v2 — LangChain + Gemini Pro")
    print(f"  Capital: ₹{capital:,.0f} | Risk: {risk} ({risk_pct*100:.0f}%)")
    print(f"  Universe: {universe} | Focus: {focus}")
    print(f"{'='*60}\n")

    state = await run_pipeline(capital=capital, risk_pct=risk_pct, universe=universe, focus=focus)

    mc = state.get("market_context")
    trades = state.get("validated_trades", [])
    errors = state.get("errors", [])

    if mc:
        print(f"\n📊 MARKET: {mc.sentiment} | NIFTY: {mc.nifty_level}")
        print(f"   FII: {mc.fii_flow} | DII: {mc.dii_flow}")
        print(f"   View: {mc.nifty_view}")
        print(f"   Themes: {', '.join(mc.key_themes)}")

    print(f"\n{'─'*60}")
    print(f"  {len(trades)} TRADE RECOMMENDATIONS")
    print(f"{'─'*60}")

    for t in trades:
        print(
            f"  {t.action:4} {t.ticker:15} ₹{t.entry:>8.2f} → ₹{t.target:>8.2f}"
            f"  SL:₹{t.stop_loss:>8.2f}  Qty:{t.qty:>4}  R/R:{t.rr_ratio:.1f}x"
            f"  Conf:{t.confidence}%  [{t.risk_level}]"
        )
        print(f"       {t.rationale}")

    if errors:
        print(f"\n⚠ Errors: {'; '.join(errors)}")

    print(f"\n{'='*60}")
    print(f"  Total exposure: ₹{sum(t.investment for t in trades):,.0f}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AlphaMind v2 CLI")
    parser.add_argument("--capital",  type=float, default=500_000)
    parser.add_argument("--risk",     type=str,   default="moderate",
                        choices=["conservative", "moderate", "aggressive"])
    parser.add_argument("--universe", type=str,   default="broad",
                        choices=["broad", "nifty50", "nifty200", "midcap"])
    parser.add_argument("--focus",    type=str,   default="all",
                        choices=["all", "momentum", "value", "event"])
    args = parser.parse_args()

    asyncio.run(main(args.capital, args.risk, args.universe, args.focus))
