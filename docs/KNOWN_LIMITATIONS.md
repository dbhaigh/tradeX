# Known limitations

This is a starter implementation, not production-certified:
- Python expects 5-minute CSV bars; no built-in 1-minute resampler yet.
- ATR is rolling mean true range, not Wilder ATR.
- Python VWAP resets by local date; cash-session anchoring must be validated.
- News blackout, exchange holidays, contract rolls and expiry rules are not implemented in code.
- Backtester is bar-based; stop-first same-bar ambiguity is conservative but not tick path simulation.
- Full weekly P&L, open-equity drawdown, broker margin and stale-quote controls need an external risk service.
- NT8 sample needs compile/parity testing against installed NT8 and broker; server-side OCO behaviour must be verified.
- NT8 sample does not implement production-grade partial-fill reconciliation, persistence or external calendar.
- Do not enable live execution until every gap is resolved and all deployment gates pass.
