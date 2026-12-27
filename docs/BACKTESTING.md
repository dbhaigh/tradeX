# Backtesting protocol

Use licensed MNQ expiry-specific data. Prefer tick or one-minute source data, but this starter CLI expects pre-aggregated 5-minute bars. Preserve vendor, download time, contract, timezone, roll policy and missing-data report. Do not silently forward-fill gaps.

Starter fill model: signal on completed bar; enter next bar open; evaluate stop/target on later bars; if both touched in one bar, assume stop first; subtract round-trip fees and adverse slippage. This is not an exchange-grade simulator and omits queue position, bid/ask, partial fills, market impact, latency and rejects.

Research procedure:
1. Freeze baseline before holdout.
2. Chronological split 50% development / 25% validation / 25% untouched out-of-sample.
3. Walk-forward tests; no random shuffling.
4. Stress costs at 1x, 1.5x and 2x.
5. Test by year, quarter, weekday, volatility regime and news proximity.
6. Parameter sensitivity across neighbouring settings.
7. Monte Carlo trade-sequence and session-cluster resampling.
8. At least 30-60 SIM sessions and signal parity testing.

Suggested research gates (not guarantees): >=300 trades; positive net OOS expectancy; OOS profit factor >1.30; max drawdown <=5%; stable nearby parameters; no dependence on a small number of days; positive under adverse cost stress. Insufficient sample size means unvalidated, not a pass.

Before sign-off, implement Wilder ATR, verify VWAP anchoring, tick-level execution, news/calendar filter, contract roll handling, complete open-equity drawdown and walk-forward/Monte Carlo reports.
