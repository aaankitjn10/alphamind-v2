"""
tools/price_tool.py
────────────────────
Fetches real current prices from Yahoo Finance for NSE tickers.
NSE tickers on Yahoo Finance = TICKER.NS  (e.g. FEDERALBNK.NS)
"""

import yfinance as yf
from langchain.tools import tool
from typing import Optional
import pandas as pd


def _nse_symbol(ticker: str) -> str:
    """Convert NSE ticker to Yahoo Finance format."""
    ticker = ticker.strip().upper()
    if not ticker.endswith(".NS") and not ticker.endswith(".BO"):
        return ticker + ".NS"
    return ticker


def get_live_price(ticker: str) -> dict:
    """
    Fetch live price data for a single NSE ticker.
    Returns dict with: ticker, price, prev_close, change_pct, 52w_high, 52w_low, volume
    """
    sym = _nse_symbol(ticker)
    try:
        data = yf.Ticker(sym)
        info = data.fast_info

        price = round(float(info.last_price), 2)
        prev_close = round(float(info.previous_close), 2)
        change_pct = round(((price - prev_close) / prev_close) * 100, 2)

        hist = data.history(period="52wk")
        high_52w = round(float(hist["High"].max()), 2) if not hist.empty else 0
        low_52w  = round(float(hist["Low"].min()), 2)  if not hist.empty else 0

        return {
            "ticker": ticker,
            "symbol": sym,
            "price": price,
            "prev_close": prev_close,
            "change_pct": change_pct,
            "52w_high": high_52w,
            "52w_low": low_52w,
            "volume": int(info.three_month_average_volume or 0),
            "error": None,
        }
    except Exception as e:
        return {
            "ticker": ticker,
            "symbol": sym,
            "price": 0,
            "error": str(e),
        }


def get_batch_prices(tickers: list[str]) -> dict[str, dict]:
    """Fetch prices for multiple tickers in one shot."""
    syms = [_nse_symbol(t) for t in tickers]
    results = {}

    try:
        data = yf.download(syms, period="2d", auto_adjust=True, progress=False)
        closes = data["Close"].iloc[-1] if len(data) > 0 else pd.Series()

        for ticker, sym in zip(tickers, syms):
            col = sym if sym in closes.index else ticker
            price = round(float(closes.get(col, 0)), 2)
            results[ticker] = {"ticker": ticker, "price": price, "error": None if price > 0 else "not found"}
    except Exception as e:
        for ticker in tickers:
            results[ticker] = {"ticker": ticker, "price": 0, "error": str(e)}

    return results


@tool
def fetch_nse_price(ticker: str) -> str:
    """
    Fetch the current market price of an NSE-listed stock.
    Input: NSE ticker symbol (e.g. FEDERALBNK, RELIANCE, JSWSTEEL)
    Returns: current price, change%, 52-week range as a string.
    """
    result = get_live_price(ticker)
    if result["error"]:
        return f"Error fetching {ticker}: {result['error']}"
    return (
        f"{ticker}: CMP ₹{result['price']} "
        f"({'+' if result['change_pct'] >= 0 else ''}{result['change_pct']}%) | "
        f"52W: ₹{result['52w_low']} – ₹{result['52w_high']}"
    )
