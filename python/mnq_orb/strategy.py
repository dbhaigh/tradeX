"""
Generate trading signals from OHLCV data.

Implements ORB-VWAP breakout strategy with EMA slope confirmation and volume filter.
Signal generation requires valid indicator values (ATR > 0) and sufficient opening bars.

Signals include:
- entry: ["long" or "short"] or "" (no signal)
- stop: stop price or NaN
- or_high: opening range high (session basis)
- or_low: opening range low (session basis)

Args:
    df: pandas DataFrame with columns ['open', 'high', 'low', 'close', 'volume',
                                      'atr', 'vwap', 'ema_fast', 'ema_slow',
                                      'ema_slow_slope', 'volume_ratio']
    cfg: strategy config dict (see config/strategy.yaml)

Returns:
    DataFrame with added 'signal' and 'stop' columns
"""
from dataclasses import dataclass
from datetime import time
from typing import Any, Dict, Optional, Union

import pandas as pd


def tm(s: str) -> time:
    """Convert HH:MM[:SS] string to time object."""
    parts = s.split(":")
    if len(parts) == 2:
        h, m = int(parts[0]), int(parts[1])
    elif len(parts) == 3:
        h, m, sec = int(parts[0]), int(parts[1]), int(parts[2])
        return time(h, m, sec)
    else:
        raise ValueError(f"Invalid time format: {s}")
    return time(h, m)


@dataclass
class Pending:
    """Temporary breakout setup before confirmation."""
    side: str = ""  # "long" or "short"
    level: float = 0.0  # OR breakout level
    extreme: float = 0.0  # Initial extreme (low for longs, high for shorts)
    waited: int = 0  # Bars waited for retest


def generate_signals(df: pd.DataFrame, cfg: Dict[str, Any]) -> pd.DataFrame:
    """
    Generate ORB-VWAP breakout signals.

    Opening range calculated per session (not bar-index based).
    Retest logic: wait for price to return to breakout level, enter on confirmation.

    Args:
        df: Raw OHLCV DataFrame with indicator columns
        cfg: Strategy configuration dict

    Returns:
        DataFrame with signal/stop/target columns
    """
    if "session_start_date" in cfg:
        x = df[df.index.date >= pd.to_datetime(cfg["session_start_date"]).date()].copy()
    else:
        x = df.copy()

    x["signal"] = ""
    x["stop"] = float("nan")
    x["or_high"] = float("nan")
    x["or_low"] = float("nan")

    buffer = cfg.get("stop_buffer_ticks", 2) * 0.25

    for _, ids in x.groupby(x.index.date).groups.items():
        day = x.loc[ids]
        opening = day[(day.index.time >= tm(cfg["session_open"])) &
                      (day.index.time < tm("09:45"))]
        if len(opening) < 3:
            continue

        hi = float(opening.high.max())
        lo = float(opening.low.min())
        pending = None

        x.loc[ids, "or_high"] = hi
        x.loc[ids, "or_low"] = lo

        for ts, r in day.iterrows():
            if not (tm(cfg["entry_start"]) <= ts.time() < tm(cfg["entry_end"])):
                continue
            if pd.isna(r.atr) or pd.isna(r.volume_ratio) or r.atr <= 0:
                continue

            width = hi - lo
            min_or_atr = cfg.get("min_opening_range_atr_multiple", 0.15)
            max_or_atr = cfg.get("max_opening_range_atr_multiple", 2.5)
            if width < min_or_atr * r.atr or width > max_or_atr * r.atr:
                continue

            if pending is None:
                ema_fast = r.get("ema_fast", 0)
                ema_slow = r.get("ema_slow", 0)
                long_cond = (r.close > hi and r.close > r.vwap and r.ema_fast > r.ema_slow
                            and r.ema_slow_slope > 0 and r.volume_ratio >= cfg.get("volume_multiplier", 1.2))
                short_cond = (r.close < lo and r.close < r.vwap and r.ema_fast < r.ema_slow
                     and r.ema_slow_slope < 0 and r.volume_ratio >= cfg.get("volume_multiplier", 1.2))
                if long_cond:
                    pending = Pending("long", hi, float(r.low))
                elif short_cond:
                    pending = Pending("short", lo, float(r.high))
                continue

            pending.waited += 1
            if pending.waited > cfg.get("retest_max_bars", 3):
                pending = None
                continue

            tol = r.atr * cfg.get("retest_tolerance_atr", 0.15)
            if pending.side == "long":
                pending.extreme = min(pending.extreme, float(r.low))
                if r.low <= pending.level + tol and r.close >= pending.level and r.close > r.open:
                    stop = pending.extreme - buffer
                    if stop < r.close:
                        x.loc[ts, ["signal", "stop"]] = ["long", stop]
                        pending = None
            else:  # short
                pending.extreme = max(pending.extreme, float(r.high))
                if r.high >= pending.level - tol and r.close <= pending.level and r.close < r.open:
                    stop = pending.extreme + buffer
                    if stop > r.close:
                        x.loc[ts, ["signal", "stop"]] = ["short", stop]
                        pending = None

    return x
