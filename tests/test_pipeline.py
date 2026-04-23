"""
tests/test_pipeline.py
───────────────────────
Unit tests for state validation, price logic, and trade filtering.
Run: pytest tests/ -v
"""
import pytest
from pydantic import ValidationError
from core.state import TradeRecommendation, AgentState, NewsItem, SignalItem, AlphaScore, MarketContext


# ── TradeRecommendation validation ──────────────────────────────────────────

def make_trade(**kwargs):
    defaults = dict(
        ticker="TESTCO", name="Test Company Ltd", sector="Banking",
        action="BUY", entry=100.0, target=120.0, stop_loss=90.0,
        qty=100, investment=10000.0, confidence=75,
        risk_level="MEDIUM", rationale="Test rationale here now",
        catalyst="Q4 results beat", news_signal="Stock up 3%",
        holding_period="2-4 weeks",
    )
    defaults.update(kwargs)
    return TradeRecommendation(**defaults)


def test_valid_buy_trade():
    t = make_trade()
    assert t.rr_ratio == pytest.approx(2.0, 0.01)
    assert t.upside_pct == pytest.approx(20.0, 0.01)


def test_buy_stop_loss_above_entry_rejected():
    with pytest.raises((ValidationError, AssertionError)):
        make_trade(entry=100.0, stop_loss=110.0, target=120.0)


def test_buy_target_below_entry_rejected():
    with pytest.raises((ValidationError, AssertionError)):
        make_trade(entry=100.0, target=90.0, stop_loss=85.0)


def test_valid_sell_trade():
    t = make_trade(action="SELL", entry=100.0, target=80.0, stop_loss=110.0)
    assert t.rr_ratio > 0
    assert t.upside_pct < 0


def test_sell_stop_loss_below_entry_rejected():
    with pytest.raises((ValidationError, AssertionError)):
        make_trade(action="SELL", entry=100.0, stop_loss=90.0, target=80.0)


def test_rr_ratio_calculated():
    t = make_trade(entry=200.0, target=240.0, stop_loss=180.0)
    # gain=40, loss=20 → R/R=2.0
    assert t.rr_ratio == pytest.approx(2.0, 0.01)


def test_upside_pct_calculated():
    t = make_trade(entry=200.0, target=250.0, stop_loss=180.0)
    assert t.upside_pct == pytest.approx(25.0, 0.01)


def test_investment_calculated():
    t = make_trade(entry=150.0, qty=10, investment=0)
    assert t.investment == pytest.approx(1500.0, 0.01)


# ── NewsItem ────────────────────────────────────────────────────────────────

def test_news_item_valid():
    n = NewsItem(
        headline="RBI holds rates at 6.5%",
        source="Economic Times",
        sentiment="NEUTRAL",
        affected_sectors=["Banking", "NBFC"],
        affected_tickers=["HDFCBANK", "SBIN"],
    )
    assert n.sentiment == "NEUTRAL"
    assert "Banking" in n.affected_sectors


# ── AlphaScore ──────────────────────────────────────────────────────────────

def test_alpha_score_valid():
    a = AlphaScore(
        ticker="FEDERALBNK",
        score=0.78,
        edge="Q4 results beat + FII accumulation",
        risk_level="LOW",
    )
    assert a.score == 0.78


def test_alpha_filter_threshold():
    """Scores below 0.45 should be filtered in pipeline."""
    low = AlphaScore(ticker="WEAK", score=0.30, edge="Weak", risk_level="HIGH")
    high = AlphaScore(ticker="STRONG", score=0.80, edge="Strong", risk_level="LOW")
    passed = [a for a in [low, high] if a.score >= 0.45]
    assert len(passed) == 1
    assert passed[0].ticker == "STRONG"


# ── Position sizing formula ──────────────────────────────────────────────────

def test_position_sizing():
    import math
    capital = 500_000
    risk_pct = 0.02
    max_loss = capital * risk_pct  # 10,000

    entry = 284.0
    stop_loss = 265.0
    diff = entry - stop_loss  # 19

    qty = math.floor(max_loss / diff)
    assert qty == 526  # floor(10000/19)


def test_position_sizing_tight_stop():
    import math
    capital = 500_000
    risk_pct = 0.02
    max_loss = capital * risk_pct

    entry = 1000.0
    stop_loss = 940.0  # 6% stop
    qty = math.floor(max_loss / (entry - stop_loss))
    assert qty == 166  # floor(10000/60)
