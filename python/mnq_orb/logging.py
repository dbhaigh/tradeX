"""
Comprehensive logging and monitoring surface for MNQ strategy.

Provides:
- File-based logging with structured format
- Optional webhook support for real-time alerts
- Data freshness monitoring
- Order state tracking
- P&L tracking
- Risk violation detection
- Event journal for persistent state reconciliation
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd


class LogLevel(Enum):
    """Log level enumeration."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class LogEvent:
    """Log event structure."""
    timestamp: datetime
    level: LogLevel
    category: str  # "data", "orders", "pnl", "risk", "system"
    message: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RiskViolation:
    """Risk violation record."""
    timestamp: datetime
    violation_type: str  # "daily_loss_limit", "drawdown_limit", "margin_buffer"
    violation_value: float
    threshold: float
    message: str


class Logger:
    """Structured logger with file and webhook support."""
    
    def __init__(
        self,
        log_file: str = "logs/strategy.log",
        webhook_url: Optional[str] = None,
        max_log_size: int = 10 * 1024 * 1024,  # 10MB
        max_log_files: int = 5
    ):
        """
        Initialize logger.
        
        Args:
            log_file: File path for log output
            webhook_url: Optional webhook URL for real-time alerts
            max_log_size: Maximum log file size in bytes
            max_log_files: Maximum number of log files to keep
        """
        self.log_file = log_file
        self.webhook_url = webhook_url
        self.max_log_size = max_log_size
        self.max_log_files = max_log_files
        self._log_file = None
        self._webhook_client = None
        self._logger = None
    
    def setup(self):
        """Setup logging infrastructure."""
        import logging
        
        # Configure file logger
        self._logger = logging.getLogger("mnq_strategy")
        self._logger.setLevel(logging.DEBUG)
        
        # File handler
        file_handler = logging.FileHandler(self.log_file)
        file_handler.setLevel(logging.DEBUG)
        
        # Format
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(category)s | %(message)s | %(metadata)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        
        self._logger.addHandler(file_handler)
    
    def log(
        self,
        level: LogLevel,
        category: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log a message.
        
        Args:
            level: Log level
            category: Log category
            message: Log message
            metadata: Optional metadata dict
        """
        if self._logger is None:
            self.setup()
        
        self._logger.log(
            level.value,
            f"{category.upper()}: {message}",
            extra={
                'metadata': metadata or {}
            }
        )
    
    def log_data_freshness(self, last_update: datetime, expected_update: datetime) -> None:
        """
        Log data freshness.
        
        Args:
            last_update: Last data update timestamp
            expected_update: Expected next update timestamp
        """
        if expected_update > last_update:
            self.log(
                LogLevel.WARNING,
                "data",
                f"Data freshness warning: last update {last_update}, expected {expected_update}",
                {"last_update": last_update, "expected_update": expected_update}
            )
    
    def log_order_state(
        self,
        order_id: int,
        side: str,
        status: str,
        filled_qty: float,
        remaining_qty: float
    ) -> None:
        """
        Log order state.
        
        Args:
            order_id: Order ID
            side: "long" or "short"
            status: Order status
            filled_qty: Filled quantity
            remaining_qty: Remaining quantity
        """
        self.log(
            LogLevel.INFO,
            "orders",
            f"Order {order_id}: {side} {status} - filled: {filled_qty}, remaining: {remaining_qty}",
            {"order_id": order_id, "side": side, "status": status, "filled_qty": filled_qty, "remaining_qty": remaining_qty}
        )
    
    def log_pnl(
        self,
        equity: float,
        net_pnl: float,
        daily_pnl: float,
        total_trades: int
    ) -> None:
        """
        Log P&L.
        
        Args:
            equity: Current equity
            net_pnl: Net P&L
            daily_pnl: Daily P&L
            total_trades: Total number of trades
        """
        self.log(
            LogLevel.INFO,
            "pnl",
            f"P&L: equity={equity:.2f}, net_pnl={net_pnl:.2f}, daily_pnl={daily_pnl:.2f}, trades={total_trades}",
            {"equity": equity, "net_pnl": net_pnl, "daily_pnl": daily_pnl, "total_trades": total_trades}
        )
    
    def log_risk_violation(
        self,
        violation_type: str,
        violation_value: float,
        threshold: float,
        message: str
    ) -> None:
        """
        Log risk violation.
        
        Args:
            violation_type: Type of violation
            violation_value: Violation value
            threshold: Threshold that was exceeded
            message: Violation message
        """
        self.log(
            LogLevel.ERROR,
            "risk",
            f"Risk violation: {violation_type} - value={violation_value:.2f}, threshold={threshold:.2f}",
            {"violation_type": violation_type, "violation_value": violation_value, "threshold": threshold, "message": message}
        )
    
    def send_webhook(self, event: Dict[str, Any]) -> None:
        """
        Send webhook notification.
        
        Args:
            event: Event dict to send
        """
        if self.webhook_url:
            import requests
            try:
                requests.post(self.webhook_url, json=event, timeout=5)
            except Exception as e:
                self.log(
                    LogLevel.ERROR,
                    "system",
                    f"Webhook send failed: {e}",
                    {"webhook_url": self.webhook_url, "error": str(e)}
                )
    
    def close(self) -> None:
        """Close logger resources."""
        if self._logger:
            self._logger.handlers.clear()
            self._logger = None


class EventJournal:
    """Persistent event journal for state reconciliation."""
    
    def __init__(self, journal_path: str = "data/event_journal.json"):
        """
        Initialize event journal.
        
        Args:
            journal_path: Path to journal file
        """
        self.journal_path = journal_path
        self._journal: List[Dict[str, Any]] = []
        self._load_journal()
    
    def _load_journal(self) -> None:
        """Load journal from file."""
        import json
        try:
            with open(self.journal_path, 'r') as f:
                self._journal = json.load(f)
        except FileNotFoundError:
            self._journal = []
    
    def _save_journal(self) -> None:
        """Save journal to file."""
        import json
        with open(self.journal_path, 'w') as f:
            json.dump(self._journal, f, indent=2, default=str)
    
    def append_event(
        self,
        event_type: str,
        timestamp: datetime,
        data: Dict[str, Any]
    ) -> None:
        """
        Append event to journal.
        
        Args:
            event_type: Event type (e.g., "signal", "order", "fill", "risk_decision")
            timestamp: Event timestamp
            data: Event data dict
        """
        event = {
            "timestamp": timestamp.isoformat(),
            "event_type": event_type,
            "data": data
        }
        self._journal.append(event)
        self._save_journal()
    
    def get_events_by_type(self, event_type: str) -> List[Dict[str, Any]]:
        """
        Get events by type.
        
        Args:
            event_type: Event type to filter by
            
        Returns:
            List of events
        """
        return [e for e in self._journal if e["event_type"] == event_type]
    
    def reconcile_state(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Reconcile journal state with current state.
        
        Args:
            current_state: Current state dict
            
        Returns:
            Dict with reconciliation results
        """
        import json
        import hashlib
        
        # Generate hash of current state
        state_hash = hashlib.md5(
            json.dumps(current_state, sort_keys=True).encode()
        ).hexdigest()
        
        # Find last state in journal
        last_journal_state = None
        for event in reversed(self._journal):
            if event["event_type"] in ["state_update", "reconcile_complete"]:
                last_journal_state = event["data"].get("state")
                break
        
        # Compare states
        state_match = False
        if last_journal_state:
            state_match = json.dumps(current_state, sort_keys=True) == json.dumps(last_journal_state, sort_keys=True)
        
        return {
            "state_hash": state_hash,
            "last_journal_state": last_journal_state,
            "state_match": state_match,
            "journal_size": len(self._journal)
        }
    
    def get_trades_history(self) -> List[Dict[str, Any]]:
        """
        Get trades history from journal.
        
        Returns:
            List of trade events
        """
        return self.get_events_by_type("fill")
    
    def get_risk_decisions(self) -> List[Dict[str, Any]]:
        """
        Get risk decisions from journal.
        
        Returns:
            List of risk decision events
        """
        return self.get_events_by_type("risk_decision")
