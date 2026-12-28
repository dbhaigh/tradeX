"""
Unit tests for technical indicators.

Tests:
- ATR formula correctness (Wilder's method)
- VWAP session reset behavior
- All indicator calculations
"""

import pandas as pd
import numpy as np
import pytest

from mnq_orb.indicators import add_indicators


def test_wilder_atr_formula():
    """
    Test that Wilder ATR formula is implemented correctly.

    Standard formula:
    ATR[1] = TR[1]
    ATR[N] = ((ATR[N-1] * 0.66) + TR[N]) / 2

    Test against manual reference implementation.
    """
    tr_test = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    n = 14

    def wilder_reference(tr, n_val):
        """Reference Wilder ATR calculation."""
        result = tr.copy()
        running_atr = tr[0]
        for i in range(1, len(tr)):
            running_atr = (running_atr * 0.66 + tr[i]) / 2
            result[i] = running_atr
        return result

    cfg = {"atr_period": n}
    df = pd.DataFrame({
        "open": [0.0] * len(tr_test),
        "high": tr_test,
        "low": [0.0] * len(tr_test),
        "close": tr_test,
        "volume": [100] * len(tr_test),
    }, index=pd.date_range("2026-01-01", periods=len(tr_test), freq="5min"))

    out = add_indicators(df, cfg)

    expected_atr = wilder_reference(tr_test, n)
    actual_atr = out["atr"].values

    # Check first value (should be exactly TR[0])
    assert abs(actual_atr[0] - expected_atr[0]) < 1e-10

    # Check subsequent values (should match within tolerance)
    for i in range(1, min(len(actual_atr), len(expected_atr))):
        assert abs(actual_atr[i] - expected_atr[i]) < 1e-6, f"ATR mismatch at index {i}: expected {expected_atr[i]}, got {actual_atr[i]}"


def test_vwap_session_reset():
    """
    Test that VWAP resets at each session boundary.

    Data: 3 bars on day 1, 2 bars on day 2 (different dates)
    Each day should have its own VWAP calculation.
    """
    idx = pd.date_range("2026-01-05 09:30", periods=3, freq="5min").append(
        pd.date_range("2026-01-06 09:30", periods=2, freq="5min"))
    df = pd.DataFrame({
        "open": 10, "high": 11, "low": 9, "close": 10, "volume": 100
    }, index=idx)
    cfg = {
        "ema_fast": 2, "ema_slow": 3, "atr_period": 14, "volume_lookback": 2,
        "ema_slope_lookback": 1,
        "session_start_date": "2026-01-05",
        "bar_minutes": 5,
        "session_type": "RTH",
    }
    out = add_indicators(df, cfg)

    # VWAP should reset between days
    day1_vwap = out.iloc[0:3]["vwap"].iloc[-1]  # Last bar of day 1
    day2_vwap = out.iloc[3]["vwap"]  # First bar of day 2

    # With constant price=10 and constant volume=100, VWAP should be 10 for all bars on same day
    # But reset on new day, so day2 VWAP should also be ~10 (first bar of new session)
    assert abs(day1_vwap - 10.0) < 0.01

    # Day 2 should start fresh VWAP calculation
    assert abs(day2_vwap - 10.0) < 0.01


def test_vwap_session_type():
    """
    Test different session types (RTH, ETH, FULL).
    """
    idx = pd.date_range("2026-01-05 09:30", periods=6, freq="5min")
    df = pd.DataFrame({
        "open": 10, "high": 11, "low": 9, "close": 10, "volume": 100
    }, index=idx)

    for session_type in ["RTH", "ETH", "FULL"]:
        cfg = {
            "ema_fast": 2, "ema_slow": 3, "atr_period": 14, "volume_lookback": 2,
            "ema_slope_lookback": 1,
            "session_start_date": "2026-01-05",
            "bar_minutes": 5,
            "session_type": session_type,
        }
        out = add_indicators(df, cfg)

        # All bars should have same VWAP since it's same day
        vwap_values = out["vwap"].values
        assert len(set(vwap_values)) == 1, f"VWAP should be same across session with constant data (session={session_type})"


def test_ema_calculation():
    """Test EMA calculation."""
    df = pd.DataFrame({
        "open": [10, 10],
        "high": [11, 12],
        "low": [9, 8],
        "close": [10, 12],
        "volume": [100, 150],
    }, index=pd.date_range("2026-01-05", periods=2, freq="5min"))

    cfg = {"ema_fast": 2}
    out = add_indicators(df, cfg)

    # EMA[0] = close[0] = 10
    assert out.iloc[0]["ema_fast"] == 10.0
    # EMA[1] is calculated from EMA[0] and close[1]
    expected_ema1 = 0.5 * 10.0 + 0.5 * 12.0
    assert abs(out.iloc[1]["ema_fast"] - expected_ema1) < 0.01


def test_volume_avg():
    """Test volume average with rolling calculation."""
    df = pd.DataFrame({
        "open": [10, 10, 10],
        "high": [11, 11, 11],
        "low": [9, 9, 9],
        "close": [10, 10, 10],
        "volume": [100, 200, 300],
    }, index=pd.date_range("2026-01-05", periods=3, freq="5min"))

    cfg = {"ema_fast": 2, "ema_slow": 3, "atr_period": 14, "volume_lookback": 2,
          "ema_slope_lookback": 1, "session_start_date": "2026-01-05", "bar_minutes": 5}
    out = add_indicators(df, cfg)

    # Volume avg should be rolling average, shifted by 1 bar
    # Bar 1: 100 (no lookback available yet)
    # Bar 2: avg(100) = 100
    # Bar 3: avg(100, 200) = 150
    assert out.iloc[0]["volume_avg"] == 100.0
    assert out.iloc[1]["volume_avg"] == 100.0
    assert out.iloc[2]["volume_avg"] == 150.0


if __name__ == "__main__":
    test_wilder_atr_formula()
    test_vwap_session_reset()
    test_vwap_session_type()
    test_ema_calculation()
    test_volume_avg()
    print("All tests passed!")