"""
NT8 execution adapter implementation.

Provides:
- NinjaTrader 8 API integration surface
- Order management on the shared OrderState/ExecutionResult contract
- Fill reconciliation hooks
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from . import ExecutionAdapter, ExecutionResult, OrderState


class NT8ExecutionAdapter(ExecutionAdapter):
    """NT8 execution adapter implementation.

    The NinjaScript bridge wiring is intentionally a stub: this adapter owns
    order-state bookkeeping and documents where the bridge calls belong.
    """

    def __init__(
        self,
        nt8_api_instance: Any = None,
        base_order_id: int = 1000000
    ):
        """
        Initialize NT8 execution adapter.

        Args:
            nt8_api_instance: NT8 API bridge instance
            base_order_id: Base order ID for generated IDs
        """
        self.nt8_api = nt8_api_instance
        self.base_order_id = base_order_id
        self._order_states: Dict[int, OrderState] = {}
        self._next_order_id: int = base_order_id

    def connect(self) -> bool:
        """Connect to NT8 API."""
        return self.nt8_api is not None

    def disconnect(self) -> bool:
        """Disconnect from NT8 API."""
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
        """Place an order.

        Args:
            symbol: Symbol code
            side: "long" or "short"
            quantity: Order quantity
            stop_price: Stop price (optional)
            target_price: Target price (optional)
            order_id: Optional explicit order ID

        Returns:
            ExecutionResult with pending status; fill reconciliation is the
            bridge's responsibility.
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

        # NT8 API order placement goes here:
        # nt8_api.place_order(order_id, symbol, side, quantity, stop_price, target_price)

        return ExecutionResult(
            order_id=order_id,
            filled_qty=0.0,
            remaining_qty=quantity,
            fill_price=0.0,
            fill_time=datetime.now(),
            status="pending",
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
        order.updated_at = datetime.now()

        # nt8_api.cancel_order(order_id)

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
        return []

    def get_account_info(self) -> Dict[str, Any]:
        """Get account info via NT8 API."""
        return {
            "account_name": "Demo Account",
            "equity": 0.0,
            "margin_free": 0.0,
            "margin_used": 0.0,
        }

    def get_tick_data(self, symbol: str) -> Dict[str, float]:
        """Get tick data for symbol via NT8 API."""
        return {
            "bid": 0.0,
            "ask": 0.0,
            "last_price": 0.0,
            "volume": 0.0,
        }