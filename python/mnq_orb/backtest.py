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
reconnects, or calendar filters. Use for strategy research and signal validation only.

Usage:
    >>> raw = pd.read_csv(...)  # OHLCV with DatetimeIndex
    >>> strat, risk, exec_conf = load_config()
    >>> trades, metrics = run_backtest(raw, strat, risk, exec_conf)
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from .economic_calendar import EconomicCalendar
from .indicators import add_indicators
from .news_feed import HolidayFilter, NewsFeed
from .risk import approve
from .strategy import generate_signals, tm


@dataclass
class TradeRecord:
    """Individual trade record."""

    side: str  # "long" or "short"
    entry_time: pd.Timestamp
    entry: float
    stop: float
    target: float
    estimated_risk: float = 0.0
    exit_time: Optional[pd.Timestamp] = None
    exit: Optional[float] = None
    reason: Optional[str] = None
    gross: float = 0.0
    costs: float = 0.0
    net: float = 0.0


@dataclass
class _Position:
    """Live position state during the simulation loop."""

    side: str
    entry_time: pd.Timestamp
    entry: float
    stop: float
    target: float
    estimated_risk: float = 0.0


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
    - Exit on stop if both stop and target hit in the same bar
    - Slippage and fees applied on exit
    - No new entries during news blackout periods or market holidays
    - Force-flat at force_flat_time

    Args:
        raw: Raw OHLCV DataFrame (open, high, low, close, volume) with DatetimeIndex
        strat_cfg: Strategy config (from config/strategy.yaml)
        risk_cfg: Risk config (from config/risk.yaml)
        exec_cfg: Execution config (from config/execution.yaml)

    Returns:
        trades: DataFrame of trade records
        metrics: dict with ['trades', 'net_pnl', 'profit_factor', 'win_rate', 'expectancy']

    Raises:
        ValueError: If required config keys are missing
    """
    required_strat_keys = [
        "session_open", "entry_start", "entry_end", "force_flat_time",
        "ema_fast", "ema_slow", "atr_period", "volume_lookback",
        "minimum_reward_risk", "retest_max_bars", "retest_tolerance_atr",
        "min_opening_range_atr_multiple", "max_opening_range_atr_multiple",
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

    # Indicators
    bars = add_indicators(raw, strat_cfg.copy())

    # Session filtering: drop bars before the configured session start
    session_start = pd.Timestamp(strat_cfg["session_start_date"]).date() if "session_start_date" in strat_cfg else None
    if session_start is not None:
        bars = bars[bars.index.date >= session_start]
    if bars.empty:
        return pd.DataFrame(), {"trades": 0, "net_pnl": 0.0, "profit_factor": 0.0, "win_rate": 0.0, "expectancy": 0.0}

    # Signals (ORB breakout + retest confirmation)
    bars = generate_signals(bars, strat_cfg)

    # Calendar/news filters (best-effort: missing files mean no filtering)
    try:
        news_feed: Optional[NewsFeed] = NewsFeed("data/news_feed.csv")
        news_feed.load_events()
    except (OSError, KeyError, ValueError):
        news_feed = None
    try:
        holiday_filter: Optional[HolidayFilter] = HolidayFilter("data/holidays.txt")
        holiday_filter.load_holidays()
    except (OSError, KeyError, ValueError):
        holiday_filter = None
    try:
        economic_calendar: Optional[EconomicCalendar] = EconomicCalendar("data/economic_calendar.csv")
        economic_calendar.load_events()
    except (OSError, KeyError, ValueError):
        economic_calendar = None

    # Drop holiday bars
    if holiday_filter is not None and holiday_filter.holidays:
        bars = bars[~bars.index.map(holiday_filter.is_holiday)]
    # Drop high-impact economic-event days (conservative: veto the whole day)
    if economic_calendar is not None:
        bars = bars[~bars.index.map(economic_calendar.is_news_blackout)]
    if bars.empty:
        return pd.DataFrame(), {"trades": 0, "net_pnl": 0.0, "profit_factor": 0.0, "win_rate": 0.0, "expectancy": 0.0}

    # Simulation state
    trades: List[TradeRecord] = []
    pos: Optional[_Position] = None
    equity = float(risk_cfg.get("starting_equity", 0.0))
    day_pnl = 0.0
    day_trades = 0
    current_day: Optional[Any] = None
    halted = False

    point_value = exec_cfg["point_value_usd"]
    slip = 2 * exec_cfg["slippage_ticks_per_side"] * exec_cfg["tick_value_usd"]
    fees = exec_cfg["estimated_round_trip_commission_fees_usd"]
    reward_risk = strat_cfg.get("minimum_reward_risk", 2.0)
    qty = 1

    for idx, (ts, b) in enumerate(bars.iterrows()):
        # New session day: reset daily counters
        if current_day is None or ts.date() != current_day:
            current_day = ts.date()
            day_pnl = 0.0
            day_trades = 0
            halted = False

        # News blackout on this bar: veto new entries (open positions still managed)
        in_blackout = bool(news_feed and news_feed.is_news_blackout(ts))

        # --- Manage open position ---
        if pos is not None:
            stop_hit = (b.low <= pos.stop) if pos.side == "long" else (b.high >= pos.stop)
            target_hit = (b.high >= pos.target) if pos.side == "long" else (b.low <= pos.target)
            force_flat = ts.time() >= tm(strat_cfg["force_flat_time"])

            exit_px: Optional[float] = None
            reason: Optional[str] = None
            if stop_hit:
                # Conservative: stop wins if both hit in same bar
                exit_px, reason = pos.stop, "stop"
            elif target_hit:
                exit_px, reason = pos.target, "target"
            elif force_flat:
                exit_px, reason = float(b.close), "time"

            if exit_px is not None and reason is not None:
                direction = 1 if pos.side == "long" else -1
                gross = (exit_px - pos.entry) * direction * point_value * qty
                costs = fees + slip
                net = gross - costs
                equity += net
                day_pnl += net

                trades.append(TradeRecord(
                    side=pos.side,
                    entry_time=pos.entry_time,
                    entry=pos.entry,
                    stop=pos.stop,
                    target=pos.target,
                    estimated_risk=pos.estimated_risk,
                    exit_time=ts,
                    exit=exit_px,
                    reason=reason,
                    gross=gross,
                    costs=costs,
                    net=net,
                ))
                pos = None
                day_trades += 1

                if day_pnl <= -risk_cfg["daily_loss_limit_usd"]:
                    halted = True

        # --- Look for new entries ---
        if pos is not None or halted or in_blackout:
            continue
        if day_trades >= risk_cfg["max_trades_per_day"]:
            continue
        if ts.time() < tm(strat_cfg["entry_start"]) or ts.time() >= tm(strat_cfg["entry_end"]):
            continue
        if b.signal not in ("long", "short"):
            continue

        # Enter at next bar open (conservative: no same-bar fills)
        if idx + 1 >= len(bars):
            break
        entry = float(bars.iloc[idx + 1].open)
        stop = float(b.stop) if pd.notna(b.stop) else entry * (1 - 0.02)
        # Longs stop below entry, shorts above
        if b.signal == "long" and stop >= entry:
            continue
        if b.signal == "short" and stop <= entry:
            continue

        decision = approve(entry, stop, qty, risk_cfg, exec_cfg)
        if not decision.allowed:
            continue

        dist = abs(entry - stop)
        target = entry + dist * reward_risk if b.signal == "long" else entry - dist * reward_risk

        pos = _Position(
            side=str(b.signal),
            entry_time=bars.index[idx + 1],
            entry=entry,
            stop=stop,
            target=target,
            estimated_risk=decision.estimated_risk,
        )

    t = pd.DataFrame([tr.__dict__ for tr in trades])
    if t.empty:
        return t, {"trades": 0, "net_pnl": 0.0, "profit_factor": 0.0, "win_rate": 0.0, "expectancy": 0.0}

    wins = t[t.net > 0].net.sum()
    losses = abs(t[t.net < 0].net.sum())

    metrics = {
        "trades": int(len(t)),
        "net_pnl": float(t.net.sum()),
        "profit_factor": float(wins / losses) if losses > 0 else float("inf"),
        "win_rate": float((t.net > 0).mean()),
        "expectancy": float(t.net.mean()),
        "final_equity": float(equity),
    }

    return t, metrics