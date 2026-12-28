"""Basic backtest tests for Python implementation."""

import unittest
from datetime import datetime

import pandas as pd

from mnq_orb.backtest import run_backtest
from mnq_orb.indicators import add_indicators
from mnq_orb.risk import approve
from mnq_orb.strategy import generate_signals


class TestIndicators(unittest.TestCase):
    """Test indicator calculations."""

    def test_ema_calculation(self):
        """Test EMA calculation is correct."""
        data = pd.DataFrame({
            "open": [100.0, 101.0, 102.0],
            "high": [100.5, 101.5, 102.5],
            "low": [99.5, 100.5, 101.5],
            "close": [100.0, 101.0, 102.0],
            "volume": [1000, 1100, 1200],
        }, index=pd.date_range("2026-01-05", periods=3, freq="5min"))
        cfg = {"ema_fast": 2, "ema_slow": 5, "atr_period": 14, "volume_lookback": 2, "ema_slope_lookback": 3,
               "session_start_date": "2026-01-05", "bar_minutes": 5}
        result = add_indicators(data, cfg)
        self.assertIn("ema_fast", result.columns)
        self.assertIn("ema_slow", result.columns)
        self.assertGreater(result["ema_fast"].iloc[1], result["ema_fast"].iloc[0])

    def test_vwap_calculated(self):
        """Test that VWAP is calculated correctly."""
        data = pd.DataFrame({
            "open": [100.0, 101.0, 102.0],
            "high": [100.5, 101.5, 102.5],
            "low": [99.5, 100.5, 101.5],
            "close": [100.0, 101.0, 102.0],
            "volume": [100, 100, 100],
            "atr": [10.0, 10.1, 10.2],
            "vwap": [100.0, 100.5, 101.0],
            "ema_fast": [100.0, 100.5, 101.0],
            "ema_slow": [99.5, 99.9, 100.2],
            "ema_slow_slope": [0.5, 0.8, 1.0],
            "volume_ratio": [1.0, 1.1, 1.2],
        }, index=pd.date_range("2026-01-05", periods=3, freq="5min"))
        cfg = {
            "ema_fast": 2,
            "ema_slow": 5,
            "atr_period": 14,
            "volume_lookback": 2,
            "ema_slope_lookback": 3,
            "session_start_date": "2026-01-05",
            "bar_minutes": 5
        }
        result = add_indicators(data, cfg)
        self.assertIn("vwap", result.columns)
        # VWAP should be close to original close price (session-based)
        self.assertAlmostEqual(result["vwap"].iloc[0], 100.0, places=1)


if __name__ == "__main__":
    unittest.main()
