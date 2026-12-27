import pandas as pd
from .indicators import add_indicators
from .strategy import generate_signals, tm
from .risk import approve

def run_backtest(raw, sc, rc, ec):
    bars=generate_signals(add_indicators(raw,sc),sc)
    trades=[]; pos=None; equity=float(rc["starting_equity"])
    day=None; day_pnl=0.; count=0; halted=False
    for i,(ts,b) in enumerate(bars.iterrows()):
        if ts.date()!=day:
            day=ts.date(); day_pnl=0.; count=0; halted=False
        if pos:
            stop_hit=(b.low<=pos["stop"]) if pos["side"]=="long" else (b.high>=pos["stop"])
            target_hit=(b.high>=pos["target"]) if pos["side"]=="long" else (b.low<=pos["target"])
            exit_px=reason=None
            # Conservative ambiguity: stop wins if stop and target occur in same bar.
            if stop_hit: exit_px,reason=pos["stop"],"stop"
            elif target_hit: exit_px,reason=pos["target"],"target"
            elif ts.time()>=tm(sc["force_flat_time"]): exit_px,reason=float(b.close),"time"
            if reason:
                direction=1 if pos["side"]=="long" else -1
                gross=(exit_px-pos["entry"])*direction*ec["point_value_usd"]
                slip=2*ec["slippage_ticks_per_side"]*ec["tick_value_usd"]
                costs=ec["estimated_round_trip_commission_fees_usd"]+slip
                net=gross-costs; equity+=net; day_pnl+=net
                trades.append({**pos,"exit_time":ts,"exit":exit_px,"reason":reason,
                               "gross":gross,"costs":costs,"net":net,"equity":equity})
                pos=None
                if day_pnl<=-rc["daily_loss_limit_usd"]: halted=True
        if pos or halted or i==len(bars)-1 or count>=rc["max_trades_per_day"]: continue
        if ts.time()<tm(sc["entry_start"]) or ts.time()>=tm(sc["entry_end"]): continue
        if b.signal not in ("long","short"): continue
        nxt=bars.iloc[i+1]; entry=float(nxt.open); stop=float(b.stop)
        decision=approve(entry,stop,1,rc,ec)
        if not decision.allowed: continue
        side=b.signal; dist=abs(entry-stop)
        target=entry+(dist if side=="long" else -dist)*sc["minimum_reward_risk"]
        pos={"entry_time":bars.index[i+1],"side":side,"entry":entry,"stop":stop,
             "target":target,"estimated_risk":decision.estimated_risk}
        count+=1
    t=pd.DataFrame(trades)
    if t.empty: return t,{"trades":0,"net_pnl":0.0,"profit_factor":0.0,"win_rate":0.0,"expectancy":0.0}
    wins=t[t.net>0].net.sum(); losses=abs(t[t.net<0].net.sum())
    return t,{"trades":len(t),"net_pnl":float(t.net.sum()),
              "profit_factor":float(wins/losses) if losses else float("inf"),
              "win_rate":float((t.net>0).mean()),"expectancy":float(t.net.mean())}
