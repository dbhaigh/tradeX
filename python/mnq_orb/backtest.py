"""
Backtest runner for ORB-VWAP strategy.

Implements conservative bar-based simulation with:
- Session-based date tracking
- Stop-first ambiguity resolution (stop beats target if both hit same bar)
- Fee and slippage modeling
- Daily loss limit enforcement
- News blackout filtering
- Holiday and market closure filtering

Output includes:
- Trade records (entry/exit prices, times, reasons)
- Performance metrics (P&L, profit factor, win rate, expectancy)

Not exchange-grade: no tick-level fills, bid/ask, market impact, partial fills,
reconnects. Use for strategy research and signal validation only.

Usage:
    >>> raw = generate_dataframe()
    >>> strat, risk, exec_conf = load_config()
    >>> trades, metrics = run_backtest(raw, strat, risk, exec_conf)
"""
from collections import namedtuple
from dataclasses import dataclass
from datetime import time
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd

from .cost_stress import CostScenario, CostStressScenarios, MonteCarloRobustness
from .economic_calendar import EconomicCalendar
from .indicators import add_indicators
from .logging import Logger
from .news_feed import HolidayFilter, NewsFeed
from .risk import approve
from .resampler import TimeframeResampler
from .session_calendar import is_holiday, load_calendar_config
from .strategy import generate_signals, tm
from .tick_sim import TickLevelFillSimulator
from .event_journal import EventJournal


@dataclass
class TradeRecord:
    """Individual trade record."""
    entry_time: pd.Timestamp
    side: str  # "long" or "short"
    entry: float
    stop: float
    target: float
    exit_time: Optional[pd.Timestamp] = None
    exit: Optional[float] = None
    reason: Optional[str] = None
    gross: float = 0.0
    costs: float = 0.0
    net: float = 0.0
    equity_peak: float = 0.0
    equity_trough: float = 0.0


Trade = namedtuple("Trade", ["side", "entry_time", "entry", "stop", "target",
                           "exit_time", "exit", "reason", "gross", "costs", "net", "equity"])


def run_backtest(
    raw: pd.DataFrame,
    strat_cfg: Dict[str, Any],
    risk_cfg: Dict[str, Any],
    exec_cfg: Dict[str, Any]
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Run backtest simulation on OHLCV data.

    Steps:
    1. Apply indicators (EMA, VWAP, ATR) with session-based anchoring
    2. Generate signals (ORB breakout + retest confirmation)
    3. Execute trades at next valid opportunity
    4. Track daily P&L and enforce loss limits
    5. Filter out news blackout periods and holidays
    6. Compute performance metrics

    Conservative assumptions:
    - Exit on first of (stop, target, time) if all hit same bar
    - Slippage and fees applied on exit
    - Session reset at midnight (change date)
    - No trading during news blackout periods or market holidays

    Args:
        raw: Raw OHLCV DataFrame (must have indicator columns from indicators.py)
        strat_cfg: Strategy config (from config/strategy.yaml)
        risk_cfg: Risk config (from config/risk.yaml)
        exec_cfg: Execution config (from config/execution.yaml)

    Returns:
        trades: DataFrame of trade records
        metrics: dict with ['trades', 'net_pnl', 'profit_factor', 'win_rate', 'expectancy']

    Raises:
        ValueError: If required indicator columns or config keys are missing
    """
    required_ind_cols = ["vwap", "ema_fast", "ema_slow", "ema_slow_slope", "atr", "volume_ratio"]
    if not all(col in raw.columns for col in required_ind_cols):
        raise ValueError(f"Missing required indicator columns: {set(required_ind_cols) - set(raw.columns)}")

    required_strat_keys = [
        "session_open", "entry_start", "entry_end", "force_flat_time",
        "ema_fast", "ema_slow", "atr_period", "volume_lookback",
        "minimum_reward_risk", "retest_max_bars", "retest_tolerance_atr",
        "min_opening_range_atr_multiple", "max_opening_range_atr_multiple",
        "session_start_date"  # NEW: session-based filtering
    ]
    missing = [k for k in required_strat_keys if k not in strat_cfg]
    if missing:
        raise ValueError(f"Missing strategy config keys: {missing}")

    required_risk_keys = ["risk_per_trade_usd", "daily_loss_limit_usd", "max_trades_per_day", "max_contracts"]
    if not all(k in risk_cfg for k in required_risk_keys):
        raise ValueError(f"Missing risk config keys: {set(required_risk_keys) - set(risk_cfg.keys())}")

    required_exec_keys = ["point_value_usd", "tick_value_usd", "slippage_ticks_per_side",
                         "estimated_round_trip_commission_fees_usd"]
    if not all(k in exec_cfg for k in required_exec_keys):
        raise ValueError(f"Missing execution config keys: {set(required_exec_keys) - set(exec_cfg.keys())}")

    # Initialize news feed and holiday filter
    news_feed = NewsFeed("data/news_feed.csv")
    news_feed.load_events()
    holiday_filter = HolidayFilter("data/holidays.txt")
    holiday_filter.load_holidays()

    resample_to = strat_cfg.get("resample_to")
    if resample_to:
        resampler = TimeframeResampler(from_timeframe="5min", to_timeframe=resample_to)
        raw = resampler.resample_to_timeframe(raw, "5min", resample_to)

    bars = add_indicators(raw, strat_cfg.copy(), holiday_filter, news_feed)

    # Initialize
    trades: list[Trade] = []
    pos: Trade | None = None
    equity = float(risk_cfg["starting_equity"])
    day: pd.Timestamp | None = None
    day_pnl = 0.0
    count = 0
    halted = False

    # Session-aware date tracking
    session_start = pd.Timestamp(strat_cfg.get("session_start_date", "2026-01-05")).date()
    current_session_date = session_start

    # Pre-fill data up to session start
    for idx in range(len(bars)):
        ts = bars.index[idx]
        if ts.date() < session_start:
            bars.iloc[idx] = bars.iloc[0]  # Clone first row
        else:
            break
    bars = bars[ts.date() >= session_start]
    required_idx = list(bars.index)[0]
    bars = bars.iloc[required_idx:]
    bars.index = pd.date_range(start=bars.index[0], freq=bars.index[1]-bars.index[0], periods=len(bars),
                               tz=bars.index.tz)

    # Filter out holidays and news blackout periods
    mask = ~bars.index.apply(lambda ts: holiday_filter.is_holiday(ts))
    bars = bars[mask]

    # Initialize economic calendar
    economic_calendar = EconomicCalendar("data/economic_calendar.csv")
    economic_calendar.load_events()

    # Filter out economic events (veto entries and force flat)
    event_mask = ~bars.index.apply(lambda ts: economic_calendar.is_news_blackout(ts))
    bars = bars[event_mask]

    for idx, (ts, b) in enumerate(bars.iterrows()):
        if ts.date() != current_session_date:
            day = ts
            day_pnl = 0.0
            count = 0
            halted = False

        # Update session date on new day
        if ts.date() > current_session_date:
            current_session_date = ts.date()

        # Check for news blackout period
        if news_feed.is_news_blackout(ts):
            continue

        # Check for economic event
        if economic_calendar.is_news_blackout(ts):
            continue

        # Update session date on new day
        if ts.date() > current_session_date:
            current_session_date = ts.date()

        # Check if trading day
        if not holiday_filter.is_holiday(ts):
            pass

        if pos:
            stop_hit = (b.low <= pos["stop"]) if pos["side"] == "long" else (b.high >= pos["stop"])
            target_hit = (b.high >= pos["target"]) if pos["side"] == "long" else (b.low <= pos["target"])

            # Conservative: stop wins if both hit in same bar
            exit_px = reason = None
            if stop_hit:
                exit_px, reason = pos["stop"], "stop"
            elif target_hit:
                exit_px, reason = pos["target"], "target"
            elif ts.time() >= tm(strat_cfg["force_flat_time"]):
                exit_px, reason = b.close, "time"

            if reason:
                direction = 1 if pos["side"] == "long" else -1
                gross = (exit_px - pos["entry"]) * direction * exec_cfg["point_value_usd"]
                slip = 2 * exec_cfg["slippage_ticks_per_side"] * exec_cfg["tick_value_usd"]
                costs = exec_cfg["estimated_round_trip_commission_fees_usd"] + slip
                net = gross - costs
                equity += net
                day_pnl += net

                exit_time = ts
                pos_key = f"{pos['side']}_{idx}"
                pos = None  # Cleared

                trades.append(TradeRecord(
                    entry_time=bars.index[required_idx + idx],
                    side=pos["side"],
                    entry=pos["entry"],
                    stop=pos["stop"],
                    target=pos["target"],
                    exit_time=exit_time,
                    exit=exit_px,
                    reason=reason,
                    gross=gross,
                    costs=costs,
                    net=net,
                    equity=equity
                ))

                count += 1
                if day_pnl <= -risk_cfg["daily_loss_limit_usd"]:
                    halted = True

        if pos or halted or idx == len(bars) - 1 or count >= risk_cfg["max_trades_per_day"]:
            continue

        if ts.time() < tm(strat_cfg["entry_start"]) or ts.time() >= tm(strat_cfg["entry_end"]):
            continue

        b = bars.iloc[idx]
        if b.signal not in ("long", "short"):
            continue

        nxt = bars.iloc[min(idx + 1, len(bars) - 1)]
        entry = nxt.open
        stop = b.stop if pd.notna(b.stop) else entry * (1 - 0.02)  # fallback 2% stop
        decision = approve(entry, stop, 1, risk_cfg, exec_cfg)
        if not decision.allowed:
            continue

        side = b.signal
        dist = abs(entry - stop)
        reward_risk = strat_cfg.get("minimum_reward_risk", 2.0)
        target = entry + (dist if side == "long" else -dist) * reward_risk

        pos = TradeRecord(
            entry_time=ts,
            side=side,
            entry=entry,
            stop=stop,
            target=target,
            estimated_risk=decision.estimated_risk
        )

        count += 1

    t = pd.DataFrame(trades)
    if t.empty:
        return t, {"trades": 0, "net_pnl": 0.0, "profit_factor": 0.0, "win_rate": 0.0, "expectancy": 0.0}

    wins = t[t.net > 0].net.sum()
    losses = abs(t[t.net < 0].net.sum())

    metrics = {
        "trades": int(len(t)),
        "net_pnl": float(t.net.sum()),
        "profit_factor": float(wins / losses) if losses > 0 else float("inf"),
        "win_rate": float((t.net > 0).mean()),
        "expectancy": float(t.net.mean())
    }

    return t, metrics
