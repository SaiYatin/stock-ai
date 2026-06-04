"""
Multi-source Indian stock data provider.

Primary: jugaad-data (NSELive) — fetches directly from NSE India, works for all stocks.
Fallback: yfinance — when NSE source fails.

Usage:
    provider = StockDataProvider()
    price = provider.get_live_price("RELIANCE")
    history = provider.get_history("RELIANCE", days=365)
    info = provider.get_stock_info("RELIANCE")
"""

import logging
from datetime import date, timedelta
from typing import Any

logger = logging.getLogger(__name__)


def _try_jugaad_live(symbol: str) -> dict | None:
    """Fetch live quote from NSE via jugaad-data."""
    try:
        from jugaad_data.nse import NSELive
        n = NSELive()
        q = n.stock_quote(symbol)
        if not q or "priceInfo" not in q:
            return None
        pi = q["priceInfo"]
        info = q.get("info", {}) or {}
        industry_info = q.get("industryInfo", {}) or {}
        return {
            "current_price": pi.get("lastPrice"),
            "open": pi.get("open"),
            "high": pi.get("intraDayHighLow", {}).get("max"),
            "low": pi.get("intraDayHighLow", {}).get("min"),
            "close": pi.get("close") or pi.get("previousClose"),
            "previous_close": pi.get("previousClose"),
            "change": pi.get("change"),
            "change_pct": pi.get("pctChange"),
            "volume": q.get("preOpenMarket", {}).get("totalTradedVolume"),
            "name": info.get("companyName"),
            "sector": industry_info.get("sector"),
            "industry": industry_info.get("industry"),
            "source": "nse_jugaad",
        }
    except Exception as e:
        logger.debug("jugaad-data live failed for %s: %s", symbol, e)
        return None


def _try_yfinance_live(ticker: str) -> dict | None:
    """Fetch live quote from yfinance."""
    try:
        import yfinance as yf
        t = yf.Ticker(ticker)
        info = t.info or {}
        price = (
            info.get("currentPrice")
            or info.get("regularMarketPrice")
            or info.get("previousClose")
        )
        if not price:
            return None
        return {
            "current_price": price,
            "open": info.get("regularMarketOpen"),
            "high": info.get("dayHigh"),
            "low": info.get("dayLow"),
            "close": info.get("previousClose"),
            "previous_close": info.get("previousClose"),
            "change": None,
            "change_pct": None,
            "volume": info.get("volume"),
            "name": info.get("shortName") or info.get("longName"),
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "pe_ratio": info.get("trailingPE"),
            "pb_ratio": info.get("priceToBook"),
            "market_cap": info.get("marketCap"),
            "dividend_yield": info.get("dividendYield"),
            "source": "yfinance",
        }
    except Exception as e:
        logger.debug("yfinance live failed for %s: %s", ticker, e)
        return None


def _try_jugaad_history(symbol: str, start: date, end: date) -> list[dict] | None:
    """Fetch historical OHLCV from NSE via jugaad-data."""
    try:
        from jugaad_data.nse import stock_df
        import pandas as pd
        df = stock_df(symbol=symbol, from_date=start, to_date=end, series="EQ")
        if df is None or df.empty:
            return None
        records = []
        for _, row in df.iterrows():
            # Normalize date to a proper date object
            raw_date = row.get("DATE") or row.get("CH_TIMESTAMP")
            if raw_date is None:
                continue
            if isinstance(raw_date, str):
                try:
                    raw_date = pd.to_datetime(raw_date).date()
                except Exception:
                    continue
            elif hasattr(raw_date, "date"):
                raw_date = raw_date.date()

            records.append({
                "date": raw_date,
                "open": float(row.get("OPEN") or row.get("CH_OPENING_PRICE") or 0),
                "high": float(row.get("HIGH") or row.get("CH_TRADE_HIGH_PRICE") or 0),
                "low": float(row.get("LOW") or row.get("CH_TRADE_LOW_PRICE") or 0),
                "close": float(row.get("CLOSE") or row.get("CH_CLOSING_PRICE") or 0),
                "volume": int(row.get("VOLUME") or row.get("CH_TOT_TRADED_QTY") or 0),
            })
        return records
    except Exception as e:
        logger.debug("jugaad-data history failed for %s: %s", symbol, e)
        return None


def _try_yfinance_history(ticker: str, start: date, end: date) -> list[dict] | None:
    """Fetch historical OHLCV from yfinance."""
    try:
        import yfinance as yf
        t = yf.Ticker(ticker)
        df = t.history(start=start.isoformat(), end=end.isoformat())
        if df is None or df.empty:
            return None
        records = []
        for idx, row in df.iterrows():
            records.append({
                "date": idx.date() if hasattr(idx, "date") else idx,
                "open": float(row["Open"]),
                "high": float(row["High"]),
                "low": float(row["Low"]),
                "close": float(row["Close"]),
                "volume": int(row.get("Volume", 0)),
            })
        return records
    except Exception as e:
        logger.debug("yfinance history failed for %s: %s", ticker, e)
        return None


def _nse_symbol(ticker: str) -> str:
    """Extract clean NSE symbol from ticker like 'RELIANCE.NS'."""
    return ticker.replace(".NS", "").replace(".BO", "").upper()


class StockDataProvider:
    """Multi-source data provider for Indian stocks.

    Uses jugaad-data (NSE direct) as primary source,
    falls back to yfinance when NSE fails.
    """

    def get_live_price(self, ticker: str) -> dict | None:
        """Get live price data. Returns dict with current_price, previous_close, etc."""
        symbol = _nse_symbol(ticker)

        # Try jugaad-data first (NSE direct)
        result = _try_jugaad_live(symbol)
        if result and result.get("current_price"):
            logger.info("Live price for %s via NSE (jugaad-data): ₹%s", symbol, result["current_price"])
            return result

        # Fallback to yfinance
        yf_ticker = f"{symbol}.NS" if "." not in ticker else ticker
        result = _try_yfinance_live(yf_ticker)
        if result and result.get("current_price"):
            logger.info("Live price for %s via yfinance: ₹%s", symbol, result["current_price"])
            return result

        # Try BSE as last resort
        bse_ticker = f"{symbol}.BO"
        result = _try_yfinance_live(bse_ticker)
        if result and result.get("current_price"):
            logger.info("Live price for %s via BSE/yfinance: ₹%s", symbol, result["current_price"])
            return result

        logger.warning("All sources failed for live price: %s", ticker)
        return None

    def get_history(
        self, ticker: str, days: int = 365
    ) -> list[dict]:
        """Get historical OHLCV data. Returns list of dicts."""
        symbol = _nse_symbol(ticker)
        end = date.today()
        start = end - timedelta(days=days)

        # Try jugaad-data first
        records = _try_jugaad_history(symbol, start, end)
        if records:
            logger.info("History for %s via NSE (jugaad-data): %d records", symbol, len(records))
            return records

        # Fallback to yfinance
        yf_ticker = f"{symbol}.NS" if "." not in ticker else ticker
        records = _try_yfinance_history(yf_ticker, start, end)
        if records:
            logger.info("History for %s via yfinance: %d records", symbol, len(records))
            return records

        logger.warning("All sources failed for history: %s", ticker)
        return []

    def get_stock_info(self, ticker: str) -> dict:
        """Get stock metadata (name, sector, fundamentals)."""
        # Live quote includes most info we need
        data = self.get_live_price(ticker)
        if data:
            return data

        # Bare minimum fallback
        return {
            "name": _nse_symbol(ticker),
            "sector": None,
            "source": "none",
        }


# Singleton instance
data_provider = StockDataProvider()
