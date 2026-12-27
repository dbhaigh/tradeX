# MNQ-ORB-VWAP v1.0

Research-first automated MNQ strategy: Python research/backtesting plus NinjaTrader 8 execution source.

**Safety defaults:** NT8 `EnableOrderSubmission=false`; `AllowLiveAccount=false`; exact live account allow-list blank. Live trading is not enabled. This starter is not production-certified and makes no profitability claim.

## Quick start
Python 3.11+:
```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```
CSV input schema: `timestamp,open,high,low,close,volume`. Supply timezone-aware 5-minute MNQ bars. Run:
```powershell
python -m mnq_orb.cli backtest --csv data/mnq_5m.csv --timezone America/New_York --output reports/baseline
```

## NT8 installation
Create a Strategy named `MNQ_ORB_VWAP` in NinjaScript Editor, paste `ninjatrader/MNQ_ORB_VWAP.cs`, compile, attach to MNQ 5-minute chart. Verify chart timezone and session template. Leave order submission disabled for signal validation. Simulation requires deliberately enabling order submission on a SIM account. The strategy refuses a non-SIM account unless a separate exact-name live allow-list is deliberately configured.

Read all docs before use. The Python harness is a simplified bar simulator, not tick-level execution simulation.
