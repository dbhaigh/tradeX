# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0/).

## [1.0.0] - 2026-12-27

### Added
- Initial implementation of MNQ-ORB-VWAP strategy
- Python backtester (`python/mnq_orb/`)
- NinjaTrader 8 execution (`ninjatrader/MNQ_ORB_VWAP.cs`)
- Multi-layered risk controls (contract limits, daily loss limit, weekly loss limit)
- Configuration files for strategy, execution, and risk
- Documentation (BACKTESTING.md, DEPLOYMENT.md, IMPLEMENTATION_SPEC.md, RISK_CONTROLS.md, KNOWN_LIMITATIONS.md)
- Test suite: `test_backtest.py`, `test_indicators.py`, `test_risk.py`
- Safety-first defaults: live execution disabled, SIM account required by default
- Multi-platform execution (Python for research/backtesting, NinjaTrader 8 for execution)
- Example data files (`data/mnq_5m_synthetic.csv`, `data/holidays.txt`, `data/news_feed.csv`)
- CI/CD workflows (`.github/workflows/tests.yml`)
- Linting configuration (`ruff.toml`, `.pre-commit-config.yaml`)
- New config parameter: `session_start_date` for session-based VWAP
- Type hints added to `indicators.py`
- Docstrings added to `indicators.py`
- Test file: `test_strategy.py` for signal generation logic

### Changed
- **ATR calculation**: Changed from rolling mean to Wilder exponential smoothing
  - Formula: `ATR[N] = (ATR[N-1] * (N-1) + TR[N]) / N`
- **VWAP calculation**: Changed from date-based reset to session-based reset
  - Now resets at configurable session boundaries instead of calendar date
- Added `session_start_date` parameter to `config/strategy.yaml`

### Security
- Safety-first execution enabled by default
- SIM account enforcement for live trading
- Exact live account name allow-list required for live trading
- Daily loss limit halt implemented

---

## [Unreleased]

### Planned
- News feed integration for blackout periods
- Exchange holiday handling
- Contract roll/expiry handling for CME futures
- Tick-level fill simulation
- Bid/ask spread modeling
- Partial fill support
- Persistent state (event journal)
- Idempotent order ID generation
- Broker-specific margin checks
- Type hints for `strategy.py`, `risk.py`, `backtest.py`
- Docstrings for `strategy.py`, `risk.py`, `backtest.py`
- Docker containerization
- Additional test coverage for edge cases
