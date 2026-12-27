# Deployment runbook

## Stage 0 — broker selection
Do not select by advertised day margin alone. Verify Canadian-resident eligibility, legal entity, MNQ margin/liquidation policy, complete fee schedule, NT8 connectivity, algo permissions, protective/OCO order handling and data costs.

## Stage 1 — Python research
Install Python 3.11+, `pip install -e ".[dev]"`, run `pytest`. Obtain licensed expiry-specific data, validate timestamps and contract roll, run baseline, walk-forward, holdout and cost stress. Preserve data/config hashes.

## Stage 2 — NT8 signal-only
Import `ninjatrader/MNQ_ORB_VWAP.cs` through NinjaScript Editor and compile against installed NT8. Attach to MNQ 5-minute chart. Verify chart timezone is Eastern and Trading Hours template includes the intended session. Leave EnableOrderSubmission false. Compare OR levels, VWAP, EMA and signals with Python.

## Stage 3 — SIM execution
Connect SIM only. Explicitly enable order submission in strategy parameters; keep AllowLiveAccount false. Test Playback and live-data SIM for 30-60 sessions. Test disconnect, reconnect, rejected/partial orders, protective stop, target, forced flat and emergency flatten. Confirm account name indicates SIM.

## Stage 4 — live readiness
Require: out-of-sample pass; forward-test pass; broker eligibility and fees confirmed; margin buffer confirmed; all order/reconciliation defects resolved; protective orders verified; alerts/kill switch tested; tax/accounting process understood; explicit operator approval. Live source allow-list is blank by default and must not be populated casually.

## Daily runbook
Before: verify contract expiry, session/timezone, data, news calendar, broker connection, account, margin, no residual positions/orders and strategy version.
During: monitor data freshness, order acknowledgements, positions, protective orders and P&L. Halt on unexpected broker state.
After: verify flat/no working orders, reconcile fills and fees, archive logs and config hash.

After crash/disconnect, never assume flat. Reconnect, query broker positions/orders, reconcile, protect or flatten exposure, then require manual acknowledgement before resuming.
