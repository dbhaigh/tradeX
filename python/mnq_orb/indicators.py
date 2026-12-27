import pandas as pd

def add_indicators(df, cfg):
    x = df.copy()
    x["ema_fast"] = x.close.ewm(span=cfg["ema_fast"], adjust=False).mean()
    x["ema_slow"] = x.close.ewm(span=cfg["ema_slow"], adjust=False).mean()
    prev = x.close.shift()
    tr = pd.concat([x.high-x.low, (x.high-prev).abs(), (x.low-prev).abs()], axis=1).max(axis=1)
    # Baseline ATR is rolling mean TR. Replace with Wilder smoothing before parity sign-off.
    x["atr"] = tr.rolling(cfg["atr_period"], min_periods=cfg["atr_period"]).mean()
    # Shift baseline to avoid including the current bar in its own volume comparison.
    x["volume_avg"] = x.volume.rolling(cfg["volume_lookback"],
                                      min_periods=cfg["volume_lookback"]).mean().shift(1)
    typical = (x.high+x.low+x.close)/3
    day = pd.Series(x.index.date, index=x.index)
    pv = typical*x.volume
    x["vwap"] = pv.groupby(day).cumsum()/x.volume.groupby(day).cumsum().replace(0, float("nan"))
    x["ema_slow_slope"] = x.ema_slow-x.ema_slow.shift(cfg["ema_slope_lookback"])
    x["volume_ratio"] = x.volume/x.volume_avg.replace(0, float("nan"))
    return x
