import argparse
import json
from pathlib import Path

import pandas as pd

from .backtest import run_backtest
from .config import load_config


def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("backtest"); b.add_argument("--csv",required=True)
    b.add_argument("--timezone",default="America/New_York"); b.add_argument("--config",default="config")
    b.add_argument("--output",default="reports/baseline")
    a=p.parse_args()
    df=pd.read_csv(a.csv,parse_dates=["timestamp"])
    idx=pd.DatetimeIndex(df.pop("timestamp"))
    idx=idx.tz_localize(a.timezone) if idx.tz is None else idx.tz_convert(a.timezone)
    df.index=idx; df=df.sort_index()
    if df.index.has_duplicates or not df.index.is_monotonic_increasing: raise SystemExit("timestamps must be unique/increasing")
    if not {"open","high","low","close","volume"}.issubset(df.columns): raise SystemExit("CSV requires OHLCV columns")
    sc,rc,ec=load_config(a.config); trades,stats=run_backtest(df,sc,rc,ec)
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    trades.to_csv(out/"trades.csv",index=False); (out/"summary.json").write_text(json.dumps(stats,indent=2))
    print(stats)
if __name__=="__main__": main()
