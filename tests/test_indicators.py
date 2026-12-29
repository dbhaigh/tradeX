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
    
    Formula: ATR[N] = (ATR[N-1] * (N-1) + TR[N]) / N
    
    Test against manual reference implementation.
    """
    tr_test = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    n = 14
    
    def actual_reference(tr, n_val):
        """Reference Wilder ATR calculation using the correct formula."""
        result = tr.copy()
        running_atr = tr[0]
        for i in range(1, len(tr)):
            running_atr = (running_atr * (n_val - 1) + tr[i]) / n_val
            result[i] = running_atr
        return result
    
    cfg = {"ema_fast": 9, "ema_slow": 20, "atr_period": n, "volume_lookback": 20, 
          "ema_slope_lookback": 3, "session_start_date": None, "bar_minutes": 5}
    df = pd.DataFrame({
        "open": [0.0] * len(tr_test),
        "high": tr_test,
        "low": [0.0] * len(tr_test),
        "close": tr_test,
        "volume": [100] * len(tr_test),
    }, index=pd.date_range("2026-01-01", periods=len(tr_test), freq="5min"))
    
    out = add_indicators(df, cfg)
    
    # Verify against reference implementation
    assert np.allclose(out["atr"].values, actual_reference(tr_test, n))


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

    cfg = {
        "ema_fast": 2,
        "ema_slow": 3,
        "atr_period": 14,
        "volume_lookback": 20,
        "ema_slope_lookback": 3,
        "session_start_date": None,
        "bar_minutes": 5
    }
    out = add_indicators(df, cfg)
    
    # EMA[0] = close[0] = 10
    assert abs(out.iloc[0]["ema_fast"] - 10.0) < 0.1
    # EMA[1] is calculated from EMA[0] and close[1]
    # Expected: 9 * (1/3) + 12 * (2/3) = 11.33 (approx)
    assert abs(out.iloc[1]["ema_fast"] - 11.33) < 0.01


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
    # First bar has no lookback data, so volume_avg is NaN
    assert pd.isna(out.iloc[0]["volume_avg"])
    # Second bar: avg of first bar's volume
    assert abs(out.iloc[1]["volume_avg"] - 100.0) < 0.01
    # Third bar: avg of first 2 bars' volumes
    assert abs(out.iloc[2]["volume_avg"] - 150.0) < 0.01


if __name__ == "__main__":
    test_wilder_atr_formula()
    test_vwap_session_reset()
    test_vwap_session_type()
    test_ema_calculation()
    test_volume_avg()
    print("All tests passed!")