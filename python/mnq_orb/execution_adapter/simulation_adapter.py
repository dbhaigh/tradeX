"""
Simulation execution adapter implementation.

Provides:
- Pure simulation mode with immediate fills
- Order management on the shared OrderState/ExecutionResult contract
- Fill tracking and equity bookkeeping
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from . import ExecutionAdapter, ExecutionResult, OrderState


class SimulationExecutionAdapter(ExecutionAdapter):
    """Simulation execution adapter implementation."""

    def __init__(
        self,
        base_order_id: int = 1000000,
        tick_data: Optional[Dict[str, Dict[str, float]]] = None,
        equity: float = 100000.0
    ):
        """
        Initialize simulation execution adapter.

        Args:
            base_order_id: Base order ID for generated IDs
            tick_data: Dict of tick data by symbol
            equity: Starting equity
        """
        self.base_order_id = base_order_id
        self.tick_data = tick_data or {}
        self.equity = equity
        self._order_states: Dict[int, OrderState] = {}
        self._next_order_id: int = base_order_id
        self._fills: List[Dict[str, Any]] = []

    def connect(self) -> bool:
        """Connect to simulation engine (always successful)."""
        return True

    def disconnect(self) -> bool:
        """Disconnect from simulation engine (always successful)."""
        return True

    def get_order_state(self, order_id: int) -> Optional[OrderState]:
        """Get order state by order ID."""
        return self._order_states.get(order_id)

    def _generate_order_id(self) -> int:
        """Generate new order ID."""
        self._next_order_id += 1
        return self._next_order_id

    def place_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: Optional[float] = None,
        target_price: Optional[float] = None,
        order_id: Optional[int] = None
    ) -> ExecutionResult:
        """Place an order with an immediate simulated fill.

        Args:
            symbol: Symbol code
            side: "long" or "short"
            quantity: Order quantity
            stop_price: Stop price (optional)
            target_price: Target price (optional)
            order_id: Optional explicit order ID

        Returns:
            ExecutionResult with filled status
        """
        if order_id is None:
            order_id = self._generate_order_id()

        order = OrderState(
            order_id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            stop_price=stop_price,
            target_price=target_price,
            status="pending",
            remaining_qty=quantity,
        )
        self._order_states[order_id] = order

        fill_price = self._get_last_price(symbol)
        fill_time = datetime.now()

        order.status = "filled"
        order.filled_qty = quantity
        order.remaining_qty = 0.0
        order.updated_at = fill_time

        self._fills.append({
            "order_id": order_id,
            "symbol": symbol,
            "side": side,
            "filled_qty": quantity,
            "fill_price": fill_price,
            "fill_time": fill_time,
        })

        return ExecutionResult(
            order_id=order_id,
            filled_qty=quantity,
            remaining_qty=0.0,
            fill_price=fill_price,
            fill_time=fill_time,
            status="filled",
        )

    def cancel_order(self, order_id: int) -> ExecutionResult:
        """Cancel an order.

        Args:
            order_id: Order ID

        Returns:
            ExecutionResult

        Raises:
            ValueError: If the order is unknown
        """
        if order_id not in self._order_states:
            raise ValueError(f"Order {order_id} not found")

        order = self._order_states[order_id]
        order.status = "cancelled"
        order.remaining_qty = 0.0
        order.updated_at = datetime.now()

        return ExecutionResult(
            order_id=order_id,
            filled_qty=order.filled_qty,
            remaining_qty=0.0,
            fill_price=0.0,
            fill_time=datetime.now(),
            status="cancelled",
        )

    def get_orders(self) -> List[OrderState]:
        """Get all orders."""
        return list(self._order_states.values())

    def get_open_orders(self) -> List[OrderState]:
        """Get open (pending) orders."""
        return [o for o in self._order_states.values() if o.status == "pending"]

    def get_fills(self) -> List[Dict[str, Any]]:
        """Get fills."""
        return self._fills

    def get_account_info(self) -> Dict[str, Any]:
        """Get simulated account info."""
        return {
            "account_name": "Simulation Account",
            "equity": self.equity,
            "margin_free": self.equity * 0.975,
            "margin_used": self.equity * 0.025,
        }

    def get_tick_data(self, symbol: str) -> Dict[str, float]:
        """Get tick data for symbol from simulation."""
        return self.tick_data.get(symbol, {
            "bid": 0.0,
            "ask": 0.0,
            "last_price": 0.0,
            "volume": 0.0,
        })

    def _get_last_price(self, symbol: str) -> float:
        """Get last price for symbol from simulation tick data."""
        return self.tick_data.get(symbol, {}).get("last_price", 0.0)