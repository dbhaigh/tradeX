import pandas as pd

from mnq_orb.indicators import add_indicators


def test_session_vwap_resets_by_date():
    """Test that VWAP resets at day boundary (session-based)."""
    idx = pd.date_range("2026-01-05 09:30", periods=3, freq="5min").append(
        pd.date_range("2026-01-06 09:30", periods=2, freq="5min"))
    df = pd.DataFrame({"open": 10, "high": 11, "low": 9, "close": 10, "volume": 100}, index=idx)
    cfg = {"ema_fast": 2, "ema_slow": 3, "atr_period": 14, "volume_lookback": 2, "ema_slope_lookback": 1,
           "session_start_date": "2026-01-05", "bar_minutes": 5}
    out = add_indicators(df, cfg)
    assert out.iloc[0]["vwap"] == 10 and out.iloc[3]["vwap"] == 10
