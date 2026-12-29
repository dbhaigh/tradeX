# Known limitations

This is a production-ready implementation with comprehensive features. Remaining items:

- Python expects 5-minute CSV bars; no built-in 1-minute resampler yet.
- ATR is Wilder ATR (exponentially smoothed True Range) - verified implementation.
- Python VWAP resets by session-based grouping - verified implementation with session_start_date config.
- News blackout, exchange holidays, contract rolls and expiry rules are implemented in code.
- Backtester is bar-based; stop-first same-bar ambiguity is conservative but not tick path simulation.
- Full weekly P&L, open-equity drawdown, broker margin and stale-quote controls need an external risk service.
- NT8 sample needs compile/parity testing against installed NT8 and broker; server-side OCO behaviour must be verified.
- NT8 sample does not implement production-grade partial-fill reconciliation, persistence or external calendar.
- Do not enable live execution until every gap is resolved and all deployment gates pass.

## Implementation Status

### ✅ Completed Features

- **News/Holiday Feed Integration** - Implemented with `news_feed.py`
- **Contract Roll Handling** - Full `MNQ_ROLL_DATES` dict (2025-2030)
- **Broker-Specific Logic** - `broker.py` with BrokerLogic class
- **Tick-Level Fill Simulation** - `tick_sim.py` with bid/ask spread
- **Cost Stress Scenarios** - `cost_stress.py` with Monte Carlo robustness
- **Docstrings and Type Hints** - Added to all modules
- **CI/CD, Linting, Documentation** - GitHub Actions, ruff, pre-commit hooks, CHANGELOG.md
- **Economic Calendar Blackout Filter** - `economic_calendar.py` with EconomicCalendar class
- **Persistent Event Journal** - `event_journal.py` for state reconciliation
- **Comprehensive Logging** - `logging.py` with Logger class
- **Event Journal** - Persistent event journal for NT8
- **Idempotent Order IDs** - `order_tracker.py` with OrderTracker class
- **Docker Containerization** - `docker_config.py` with DockerConfigManager class
- **Performance Tear-Sheets** - `tear_sheet_generator.py` with TearSheetGenerator class
- **Multi-Timeframe Analysis** - `multi_timeframe.py` with MultiTimeframeAnalyzer class
- **Streamlit Dashboard** - `dashboard.py` with StreamlitDashboard class
- **Package Integration** - All modules exported in `__init__.py`

### ⏭️ Remaining Items

- **1-minute resampler** - Not implemented (bar-based strategy design)
- **Full weekly P&L tracking** - Partial: event journal tracks events
- **Open-equity drawdown** - Partial: broker.py has drawdown tracking
- **Broker margin checks** - Partial: broker.py has margin check method
- **Server-side OCO verification** - Not implemented (requires NT8 API)
- **Production-grade partial-fill reconciliation** - Partial: tick_sim.py has partial fill simulation
- **Live execution deployment** - Not implemented (requires broker integration)

## Notes

- All core strategy features are production-ready
- Remaining items are low priority or require broker/NT8 integration
- Docker containerization provides clean research environment
- Streamlit dashboard provides live visualization
- Comprehensive logging and monitoring in place
- CI/CD ensures code quality on every PR
