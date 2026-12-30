"""
MNQ-ORB-VWAP strategy package.

Core strategy path (tested):
- indicators: Technical indicator calculations
- strategy: ORB-VWAP signal generation
- risk: Risk approval and position sizing
- backtest: Bar-based backtest runner
- config: YAML configuration loading
- session_calendar: CME session/holiday calendar
- contract_roll: Front-month contract tracking
- news_feed: News blackout and holiday filtering
- economic_calendar: Economic event blackout filter
- broker: Broker-specific margin logic
- execution_adapter: Execution adapter interface (NT8, broker, simulation)
- cli: Command-line backtest entry point

Untested research scaffolding lives in the repo-root ``research/`` directory
and is deliberately NOT exported here.
"""

from .backtest import TradeRecord, run_backtest
from .broker import BrokerLogic
from .config import load_config
from .contract_roll import ContractRollCalendar, get_contract_symbol
from .economic_calendar import EconomicCalendar
from .execution_adapter import (
    ExecutionAdapter,
    ExecutionResult,
    NT8ExecutionAdapter,
    OrderState,
    SimulationExecutionAdapter,
)
from .indicators import add_indicators
from .news_feed import HolidayFilter, NewsFeed
from .risk import Decision, approve, estimate_risk
from .session_calendar import CMECalendar, get_trading_date_range, is_trading_day
from .strategy import Pending, generate_signals, tm

__all__ = [
    "add_indicators",
    "approve",
    "estimate_risk",
    "BrokerLogic",
    "CMECalendar",
    "ContractRollCalendar",
    "Decision",
    "EconomicCalendar",
    "ExecutionAdapter",
    "ExecutionResult",
    "get_contract_symbol",
    "get_trading_date_range",
    "HolidayFilter",
    "is_trading_day",
    "load_config",
    "NewsFeed",
    "NT8ExecutionAdapter",
    "OrderState",
    "Pending",
    "run_backtest",
    "SimulationExecutionAdapter",
    "TradeRecord",
    "generate_signals",
    "tm",
]