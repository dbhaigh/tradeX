"""
MNQ-ORB-VWAP strategy package.

Exports:
- indicators: Technical indicator calculations
- session_calendar: CME session calendar
- contract_roll: Contract roll management
- config: Configuration loading
- backtest: Backtesting engine
- logging: Comprehensive logging and monitoring
- event_journal: Persistent event journal
- order_tracker: Idempotent order tracking
- state_manager: Persistent state management
- docker_config: Docker containerization
- economic_calendar: Economic calendar blackout filter
- broker: Broker-specific logic
- cost_stress: Cost stress scenarios and Monte Carlo testing
- tick_sim: Tick-level fill simulation
- tear_sheet_generator: Performance tear-sheet generator
- multi_timeframe: Multi-timeframe and multi-symbol analysis
- dashboard: Streamlit dashboard for visualization
- execution_adapter: Execution adapter interface (NT8, broker, simulation)
- observability: Observability (logging, metrics, kill-switch)
"""

from .indicators import add_indicators
from .session_calendar import CMECalendar, get_trading_date_range, is_trading_day
from .contract_roll import ContractRollCalendar, get_contract_symbol
from .config import load_config
from .backtest import run_backtest
from .logging import Logger
from .event_journal import EventJournal
from .order_tracker import OrderTracker
from .state_manager import StateManager
from .docker_config import DockerConfigManager
from .economic_calendar import EconomicCalendar
from .broker import BrokerLogic
from .cost_stress import CostScenario, CostStressScenarios
from .tick_sim import TickLevelFillSimulator
from .tear_sheet_generator import TearSheetGenerator
from .multi_timeframe import MultiTimeframeAnalyzer
from .dashboard import StreamlitDashboard
from .execution_adapter import BrokerExecutionAdapter, NT8ExecutionAdapter, SimulationExecutionAdapter
from .observability import StructuredLogger, KillSwitch, HealthChecker
from .resampler import TimeframeResampler
from .weekly_pnl import WeeklyPnLTracker, OpenEquityDrawdownTracker