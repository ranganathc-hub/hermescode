"""
OHLCV Data Loader for NSE Stocks using yfinance
Loads Open, High, Low, Close, Volume data for any NSE-listed stock.
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta


def load_ohlcv(
    ticker: str,
    period: str = "6mo",
    interval: str = "1d",
    start: str = None,
    end: str = None,
) -> pd.DataFrame:
    """
    Load OHLCV data for a given NSE stock ticker.

    Parameters
    ----------
    ticker : str
        NSE stock ticker (e.g. 'RELIANCE', 'TCS.NS', 'INFY')
        - Plain ticker ('RELIANCE') → auto-appends '.NS' (Yahoo format)
        - Already suffixed ('TCS.NS') → used as-is
    period : str, optional
        Valid yfinance period string: '1d','5d','1mo','3mo','6mo','1y','2y','5y','10y','ytd','max'
        Default: '6mo'
    interval : str, optional
        Data interval: '1m','2m','5m','15m','30m','60m','90m','1h','1d','5d','1wk','1mo','3mo'
        Default: '1d'
    start : str, optional
        Start date in 'YYYY-MM-DD' format. Overrides `period` if set.
    end : str, optional
        End date in 'YYYY-MM-DD' format. Overrides `period` if set.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns: Open, High, Low, Close, Volume, Adj Close
        Index is DatetimeIndex.
    """
    # Normalize ticker to Yahoo format
    symbol = ticker.upper()
    if not symbol.endswith(".NS") and not symbol.endswith(".BO"):
        symbol = f"{symbol}.NS"

    print(f"[OHLCV Loader] Fetching {symbol} — period={period}, interval={interval}")

    df = yf.download(
        tickers=symbol,
        period=period,
        interval=interval,
        start=start,
        end=end,
        progress=True,
        auto_adjust=False,  # Keep Adj Close column
    )

    if df.empty:
        raise ValueError(f"No data returned for ticker '{symbol}'. Check if the symbol is valid on Yahoo Finance.")

    # Flatten multi-level columns if present (yfinance sometimes returns them)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    # Ensure standard OHLCV columns exist
    required = {"Open", "High", "Low", "Close", "Volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns in data: {missing}")

    print(f"[OHLCV Loader] Loaded {len(df)} rows from {df.index[0].date()} to {df.index[-1].date()}")
    return df


def load_multiple_tickers(
    tickers: list[str],
    period: str = "6mo",
    interval: str = "1d",
) -> dict[str, pd.DataFrame]:
    """
    Load OHLCV data for multiple tickers at once.

    Returns
    -------
    dict[str, pd.DataFrame]
        Dictionary mapping ticker symbol -> DataFrame
    """
    results = {}
    for ticker in tickers:
        try:
            results[ticker] = load_ohlcv(ticker, period=period, interval=interval)
        except Exception as e:
            print(f"[OHLCV Loader] ⚠️  Skipping '{ticker}': {e}")
    return results


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Load OHLCV data for NSE stocks via yfinance")
    parser.add_argument("ticker", help="NSE ticker symbol, e.g. RELIANCE or TCS.NS")
    parser.add_argument("--period", default="6mo", help="yfinance period (default: 6mo)")
    parser.add_argument("--interval", default="1d", help="Data interval (default: 1d)")
    parser.add_argument("--start", default=None, help="Start date YYYY-MM-DD")
    parser.add_argument("--end", default=None, help="End date YYYY-MM-DD")
    parser.add_argument("--save", default=None, help="Path to save CSV output")

    args = parser.parse_args()

    df = load_ohlcv(
        ticker=args.ticker,
        period=args.period,
        interval=args.interval,
        start=args.start,
        end=args.end,
    )

    print("\n=== Last 5 Rows ===")
    print(df.tail())

    if args.save:
        df.to_csv(args.save)
        print(f"\n[OHLCV Loader] Saved to {args.save}")
