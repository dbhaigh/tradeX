# Risk controls

Initial values: $5,000 equity; $20 max estimated risk/trade; $40 daily loss limit; $100 weekly loss limit; 5% drawdown kill switch; max two entries/session; one contract; one open position; no overnight exposure. Include realised + unrealised P&L and costs in live limits.

Hard invariants:
- No entry unless flat and no entry order pending.
- No entry without protective stop and target.
- Reject if stop risk + slippage + fees exceeds $20.
- Reject if broker margin buffer is insufficient.
- No new trades after daily/weekly loss limit or drawdown kill.
- Never widen a stop, average down, pyramid or martingale.
- Broker position/order state is authoritative.
- Disconnect or stale feed => cancel entries, reconcile before restart.
- Unprotected position => emergency remediation and halt.
- Live execution requires explicit approval and exact account allow-list.

Margin and stop risk are separate. A broker's low intraday margin does not reduce market risk or prevent forced liquidation.
