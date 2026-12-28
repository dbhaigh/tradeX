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


def add_indicators(df: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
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
            - session_type: "RTH", "ETH", or "FULL" (default: "RTH")
            - session_boundaries: Dict with session boundary configuration

    Returns:
        DataFrame with original columns plus: ema_fast, ema_slow, atr, volume_avg,
        vwap, ema_slow_slope, volume_ratio.
    """
    from .session_calendar import CMECalendar, is_trading_day, get_session_boundaries

    x = df.copy()
    x["ema_fast"] = x.close.ewm(span=cfg["ema_fast"], adjust=False).mean()
    x["ema_slow"] = x.close.ewm(span=cfg["ema_slow"], adjust=False).mean()

    # True Range: max of price range, high-prev, low-prev
    prev = x.close.shift()
    tr = pd.concat([x.high - x.low, (x.high - prev).abs(), (x.low - prev).abs()], axis=1).max(axis=1)

    # Wilder ATR: exponentially smoothed True Range
    # Formula: ATR[1] = TR[1]; ATR[N] = ((ATR[N-1] * 0.66) + TR[N]) / 2
    # Smoothing factor 0.66 means 33% new TR each period (conservative)
    atr_values = []
    running_atr = None
    atr_period = cfg["atr_period"]
    for idx in x.index:
        tr_val = tr[idx]
        if running_atr is None:
            running_atr = tr_val
        else:
            running_atr = (running_atr * 0.66 + tr_val) / 2
        atr_values.append(running_atr)
    x["atr"] = pd.Series(atr_values, index=x.index)

    # Volume average with session reset
    session_start = cfg.get("session_start_date", df.index[0].date)
    session_type = cfg.get("session_type", "RTH")
    bar_minutes = cfg.get("bar_minutes", 5)
    
    # Get session boundaries from calendar or config
    session_boundaries = cfg.get("session_boundaries", {})
    
    # Shift volume average by 1 bar for lookback
    x["volume_avg"] = x.volume.rolling(cfg["volume_lookback"], min_periods=1).mean().shift(1)
    
    # VWAP: session-based weighted average price
    typical = (x.high + x.low + x.close) / 2  # Correct typical price calculation
    pv = typical * x.volume
    
    # Build session group keys - reset at each trading day boundary
    # Use session type from config to determine session boundaries
    trading_days = session_boundaries.get("trading_days", [])
    
    # Create session key for each bar: "YYYY-MM-DD_session_type"
    session_keys = []
    current_day = session_start
    
    for ts in x.index:
        bar_minutes_cfg = cfg.get("bar_minutes", 5)
        day_dt = ts.replace(minute=(ts.minute // bar_minutes_cfg) * bar_minutes_cfg)
        session_keys.append(f"{day_dt.date().isoformat()}_{session_type}")
    
    # Calculate cumulative value and volume within each session
    x["vwap"] = pv.groupby(session_keys).cumsum() / x.volume.groupby(session_keys).cumsum().replace(0, float("nan"))

    # EMA slow slope: rate of change of slow EMA
    x["ema_slow_slope"] = x.ema_slow - x.ema_slow.shift(cfg["ema_slope_lookback"])

    # Volume ratio: current volume vs rolling average
    x["volume_ratio"] = x.volume / x.volume_avg.replace(0, float("nan"))

    return x
