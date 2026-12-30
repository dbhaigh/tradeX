"""Execution adapter interface for MNQ-ORB-VWAP.

Provides a shared contract (ExecutionAdapter ABC, ExecutionResult, OrderState)
used by all execution backends (NT8, generic broker, simulation).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from .broker_adapter import BrokerExecutionAdapter
from .nt8_adapter import NT8ExecutionAdapter
from .simulation_adapter import SimulationExecutionAdapter


@dataclass
class ExecutionResult:
    """Result of an order placement or cancellation."""

    order_id: int
    filled_qty: float
    remaining_qty: float
    fill_price: float
    fill_time: datetime
    status: str  # "pending", "filled", "cancelled", "rejected"


@dataclass
class OrderState:
    """Canonical order state shared by all adapters."""

    order_id: int
    symbol: str
    side: str  # "long" or "short"
    quantity: float
    stop_price: Optional[float] = None
    target_price: Optional[float] = None
    status: str = "pending"
    filled_qty: float = 0.0
    remaining_qty: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


class ExecutionAdapter(ABC):
    """Abstract base class for execution backends."""

    @abstractmethod
    def connect(self) -> bool:
        """Connect to the execution backend."""

    @abstractmethod
    def disconnect(self) -> bool:
        """Disconnect from the execution backend."""

    @abstractmethod
    def get_order_state(self, order_id: int) -> Optional[OrderState]:
        """Return the state of an order, or None if unknown."""

    @abstractmethod
    def place_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: Optional[float] = None,
        target_price: Optional[float] = None,
        order_id: Optional[int] = None,
    ) -> ExecutionResult:
        """Place an order."""

    @abstractmethod
    def cancel_order(self, order_id: int) -> ExecutionResult:
        """Cancel an order."""

    @abstractmethod
    def get_orders(self) -> List[OrderState]:
        """Return all known orders."""

    @abstractmethod
    def get_fills(self) -> List[Dict[str, Any]]:
        """Return all fills."""

    @abstractmethod
    def get_account_info(self) -> Dict[str, Any]:
        """Return account information."""

    @abstractmethod
    def get_tick_data(self, symbol: str) -> Dict[str, float]:
        """Return bid/ask/last for a symbol."""


__all__ = [
    "ExecutionAdapter",
    "ExecutionResult",
    "OrderState",
    "BrokerExecutionAdapter",
    "NT8ExecutionAdapter",
    "SimulationExecutionAdapter",
]