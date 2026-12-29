"""Technical indicator calculations for MNQ-ORB-VWAP strategy.

This module provides indicator calculations for use in backtesting and live execution.

Indicators:
- EMA: Exponential Moving Average
- ATR: Wilder ATR (exponentially smoothed True Range)
- VWAP: Session-based Weighted Average Price
- Volume avg: Rolling volume average
- EMA slope: Rate of change of slow EMA
- Volume ratio: Current volume vs rolling average
"""

from typing import Any, Dict

import pandas as pd

from .indicators import add_indicators
from .news_feed import HolidayFilter, NewsFeed
from .economic_calendar import EconomicCalendar


def add_indicators(
    df: pd.DataFrame,
    cfg: Dict[str, Any],
    holiday_filter: Any = None,
    news_feed: Any = None
) -> pd.DataFrame:
    """Add technical indicators to a DataFrame.

    Args:
        df: DataFrame with 'open', 'high', 'low', 'close', 'volume' columns and DatetimeIndex.
        cfg: Dict of indicator configuration parameters including:
            - ema_fast: EMA period for fast EMA (e.g., 9)
            - ema_slow: EMA period for slow EMA (e.g., 20)
            - atr_period: Period for ATR calculation (e.g., 14)
            - volume_lookback: Period for volume average (e.g., 20)
            - ema_slope_lookback: Lookback for EMA slope calculation (e.g., 3)
            - session_start_date: Start date of trading session for VWAP reset
            - bar_minutes: Bar frequency in minutes (e.g., 5)
        holiday_filter: Optional HolidayFilter instance
        news_feed: Optional NewsFeed instance

    Returns:
        DataFrame with original columns plus: ema_fast, ema_slow, atr, volume_avg,
        vwap, ema_slow_slope, volume_ratio.
    """
    x = df.copy()
    x["ema_fast"] = x.close.ewm(span=cfg["ema_fast"], adjust=False).mean()
    x["ema_slow"] = x.close.ewm(span=cfg["ema_slow"], adjust=False).mean()

    # True Range: max of price range, high-prev, low-prev
    prev = x.close.shift()
    tr = pd.concat([x.high - x.low, (x.high - prev).abs(), (x.low - prev).abs()], axis=1).max(axis=1)

    # Wilder ATR: exponentially smoothed True Range
    # Formula: ATR[N] = (ATR[N-1] * (N-1) + TR[N]) / N
    atr_values = []
    running_atr = None
    for idx in x.index:
        tr_val = tr[idx]
        if running_atr is None:
            running_atr = tr_val
        else:
            n = cfg["atr_period"]
            running_atr = (running_atr * (n - 1) + tr_val) / n
        atr_values.append(running_atr)
    x["atr"] = pd.Series(atr_values, index=x.index)

    # Volume average with session reset
    session_start = cfg.get("session_start_date", df.index[0].date)
    bar_minutes = cfg.get("bar_minutes", 5)

    # Shift volume average by 1 bar for lookback
    x["volume_avg"] = x.volume.rolling(cfg["volume_lookback"], min_periods=1).mean().shift(1)

    # VWAP: session-based weighted average price
    typical = (x.high + x.low + x.close) / 3
    pv = typical * x.volume

    # Reset cumulative sums at each session boundary
    day = pd.DatetimeIndex(df.index).tz_localize("America/New_York")
    day = day.floor(f"{bar_minutes}min")

    # Calculate cumulative value and volume within each session
    session_vwap = pv.groupby(day.date).cumsum() / x.volume.groupby(day.date).cumsum().replace(0, float("nan"))
    x["vwap"] = session_vwap

    # EMA slow slope: rate of change of slow EMA
    x["ema_slow_slope"] = x.ema_slow - x.ema_slow.shift(cfg["ema_slope_lookback"])

    # Volume ratio: current volume vs rolling average
    x["volume_ratio"] = x.volume / x.volume_avg.replace(0, float("nan"))

    return x
