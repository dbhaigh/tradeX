# Implementation specification

## Strategy contract
Instrument MNQ; 5-minute completed bars; 15-minute opening range from 09:30-09:45 ET; entry window 09:45-11:30 ET; force flat at 11:30 ET. Long breakout requires close above OR high and session VWAP, EMA9>EMA20, positive EMA20 slope, and volume ratio >=1.20. Short is inverse. Wait up to three bars for retest within 0.15 ATR; confirmation candle closes back on breakout side and in breakout direction. Entry is next executable opportunity. Stop is retest extreme +/- two ticks; target 2R.

## Architecture
1. Data adapter: contract expiry, timestamp/timezone, OHLCV, quotes, feed health.
2. Indicator service: EMA, Wilder ATR, session VWAP, volume baseline.
3. Signal state machine: breakout, retest, confirmation, expiry.
4. Independent risk service: veto authority and hard limits.
5. Execution adapter: orders, cancel/replace, OCO, partial fills and reconciliation.
6. Persistence: append-only event journal, config/data hashes and trade records.
7. Monitoring: P&L, risk, latency, order states, alerts and kill switch.

## Account and instrument arithmetic
MNQ multiplier is $2 per index point; tick is 0.25 points or $0.50. One contract is the minimum. A 10-point stop is $20 market risk before fees/slippage. With the sample cost model ($1.50 fees + four ticks round-trip slippage = $2.00), the 10-point stop totals $23.50 and is rejected by the $20 cap. Thus many setups will be skipped. Never tighten a structural stop merely to force a trade.

## Broker due diligence
Broker undecided. Confirm Alberta/Canadian-resident eligibility, legal entity and regulatory status, MNQ intraday/overnight margin, forced-liquidation rules, complete fees, NT8 connection support, automation permissions, server-held OCO/protective order behaviour, data licensing and withdrawal/funding conditions. Obtain current written details; margin offers change.

## Production requirements
Add robust news blackout feed, exchange calendar/holiday handling, expiry/roll logic, tick-level fills, bid/ask spread, partial fills, reconnect reconciliation, stale quote detection, persistent state, idempotent order IDs, broker margin checks and account-level risk controller. Python and NT8 must pass signal parity tests on identical data before SIM deployment.
