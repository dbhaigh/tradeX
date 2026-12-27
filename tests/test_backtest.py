import pandas as pd
from mnq_orb.backtest import run_backtest

def test_empty_signal_path_returns_stats():
    idx=pd.date_range("2026-01-05 09:30",periods=40,freq="5min",tz="America/New_York")
    df=pd.DataFrame({"open":100.,"high":101.,"low":99.,"close":100.,"volume":1000},index=idx)
    sc={"ema_fast":2,"ema_slow":3,"atr_period":2,"volume_lookback":2,"ema_slope_lookback":1,
        "session_open":"09:30","entry_start":"09:45","entry_end":"11:30","force_flat_time":"11:30",
        "stop_buffer_ticks":2,"min_opening_range_atr_multiple":.15,"max_opening_range_atr_multiple":2.5,
        "volume_multiplier":1.2,"retest_max_bars":3,"retest_tolerance_atr":.15,"minimum_reward_risk":2}
    rc={"starting_equity":5000,"risk_per_trade_usd":20,"daily_loss_limit_usd":40,
        "max_trades_per_day":2,"max_contracts":1}
    ec={"point_value_usd":2,"tick_value_usd":.5,"slippage_ticks_per_side":2,
        "estimated_round_trip_commission_fees_usd":1.5}
    _,s=run_backtest(df,sc,rc,ec)
    assert s["trades"]==0 and s["net_pnl"]==0
