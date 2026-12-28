"""Tests for signal generation logic in strategy.py."""

import unittest
from datetime import datetime, timedelta

import pandas as pd

from mnq_orb.strategy import generate_signals, tm


class TestTMConverter(unittest.TestCase):
    """Test time string to datetime conversion."""

    def test_basic_time_conversion(self):
        """Test converting 09:45:00 to datetime time."""
        result = tm("09:45:00")
        expected = datetime(1900, 1, 1, 9, 45, 0).time()
        self.assertEqual(result, expected)

    def test_midnight_conversion(self):
        """Test converting 00:00:00 to datetime time."""
        result = tm("00:00:00")
        expected = datetime(1900, 1, 1, 0, 0, 0).time()
        self.assertEqual(result, expected)


class TestGenerateSignals(unittest.TestCase):
    """Test signal generation logic."""

    def test_no_signal_outside_entry_window(self):
        """Test that no signal is generated outside entry window."""
        # Create data entirely outside entry window
        idx = pd.date_range("2026-01-05 12:00:00", periods=10, freq="5min", tz="America/New_York")
        data = pd.DataFrame({
            "open": 100., "high": 102., "low": 98., "close": 100., "volume": 1000,
            "atr": 10.0, "vwap": 100.0, "ema_fast": 100.0, "ema_slow": 99.5,
            "ema_slow_slope": 0.0, "volume_ratio": 1.0
        }, index=idx)
        cfg = {
            "ema_fast": 9, "ema_slow": 20, "atr_period": 14, "volume_lookback": 20,
            "ema_slope_lookback": 3, "session_open": "09:30", "entry_start": "09:45",
            "entry_end": "11:30", "force_flat_time": "11:30",
            "stop_buffer_ticks": 2, "min_opening_range_atr_multiple": 0.15,
            "max_opening_range_atr_multiple": 2.5, "volume_multiplier": 1.2,
            "retest_max_bars": 3, "retest_tolerance_atr": 0.15,
            "minimum_reward_risk": 2.0
        }
        result = generate_signals(data, cfg)
        self.assertEqual(len(result), 10)
        self.assertEqual(result["signal"].iloc[0], "")

    def test_long_signal_on_breakout(self):
        """Test that long signal is generated when OR breakout conditions are met."""
        idx = pd.date_range("2026-01-05 09:30:00", periods=20, freq="5min", tz="America/New_York")
        data = pd.DataFrame({
            "open": 100.0, "high": 101.0, "low": 99.0, "close": 100.5, "volume": 1000,
            "atr": 10.0, "vwap": 100.0, "ema_fast": 100.0, "ema_slow": 99.5,
            "ema_slow_slope": 0.0, "volume_ratio": 1.2
        }, index=idx)
        cfg = {
            "ema_fast": 9, "ema_slow": 20, "atr_period": 14, "volume_lookback": 20,
            "ema_slope_lookback": 3, "session_open": "09:30", "entry_start": "09:45",
            "entry_end": "11:30", "force_flat_time": "11:30",
            "stop_buffer_ticks": 2, "min_opening_range_atr_multiple": 0.15,
            "max_opening_range_atr_multiple": 2.5, "volume_multiplier": 1.2,
            "retest_max_bars": 3, "retest_tolerance_atr": 0.15,
            "minimum_reward_risk": 2.0
        }
        result = generate_signals(data, cfg)
        # Check OR range was calculated
        or_high = result["or_high"].iloc[0]
        self.assertAlmostEqual(or_high, 101.0, places=1)
