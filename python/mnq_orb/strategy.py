from datetime import time
from dataclasses import dataclass
import pandas as pd

def tm(s):
    h,m=map(int,s.split(":")); return time(h,m)

@dataclass
class Pending:
    side: str
    level: float
    extreme: float
    waited: int = 0

def generate_signals(df, cfg):
    x=df.copy()
    x["signal"]=""; x["stop"]=float("nan"); x["or_high"]=float("nan"); x["or_low"]=float("nan")
    buffer=cfg["stop_buffer_ticks"]*0.25
    for _, ids in x.groupby(x.index.date).groups.items():
        day=x.loc[ids]
        opening=day[(day.index.time>=tm(cfg["session_open"])) &
                    (day.index.time<tm("09:45"))]
        if len(opening)<3: continue
        hi=float(opening.high.max()); lo=float(opening.low.min()); pending=None
        x.loc[ids,"or_high"]=hi; x.loc[ids,"or_low"]=lo
        for ts,r in day.iterrows():
            if not (tm(cfg["entry_start"])<=ts.time()<tm(cfg["entry_end"])): continue
            if pd.isna(r.atr) or pd.isna(r.volume_ratio) or r.atr<=0: continue
            width=hi-lo
            if width<cfg["min_opening_range_atr_multiple"]*r.atr or width>cfg["max_opening_range_atr_multiple"]*r.atr: continue
            if pending is None:
                long=(r.close>hi and r.close>r.vwap and r.ema_fast>r.ema_slow
                      and r.ema_slow_slope>0 and r.volume_ratio>=cfg["volume_multiplier"])
                short=(r.close<lo and r.close<r.vwap and r.ema_fast<r.ema_slow
                       and r.ema_slow_slope<0 and r.volume_ratio>=cfg["volume_multiplier"])
                if long: pending=Pending("long",hi,float(r.low))
                elif short: pending=Pending("short",lo,float(r.high))
                continue
            pending.waited+=1
            if pending.waited>cfg["retest_max_bars"]:
                pending=None; continue
            tol=r.atr*cfg["retest_tolerance_atr"]
            if pending.side=="long":
                pending.extreme=min(pending.extreme,float(r.low))
                if r.low<=pending.level+tol and r.close>=pending.level and r.close>r.open:
                    stop=pending.extreme-buffer
                    if stop<r.close: x.loc[ts,["signal","stop"]]=["long",stop]
                    pending=None
            else:
                pending.extreme=max(pending.extreme,float(r.high))
                if r.high>=pending.level-tol and r.close<=pending.level and r.close<r.open:
                    stop=pending.extreme+buffer
                    if stop>r.close: x.loc[ts,["signal","stop"]]=["short",stop]
                    pending=None
    return x
