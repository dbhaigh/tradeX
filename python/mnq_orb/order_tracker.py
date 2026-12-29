"""
Idempotent order tracking and management.

Provides:
- Unique order ID generation
- Order status tracking
- Duplicate order detection
- Order cancellation support
- Order reconciliation
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple, Union

import pandas as pd


@dataclass
class Order:
    """Order structure with idempotent ID tracking."""
    order_id: int
    nt8_order_id: int  # NT8 order ID
    symbol: str
    side: str  # "long" or "short"
    quantity: float
    stop_price: Optional[float] = None
    target_price: Optional[float] = None
    status: str = "pending"  # "pending", "filled", "cancelled", "stopped"
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    filled_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    filled_qty: float = 0.0
    remaining_qty: float = 0.0
    fill_history: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class OrderEvent:
    """Order event for tracking."""
    timestamp: datetime
    event_type: str  # "order_created", "order_filled", "order_cancelled", "order_stopped"
    order_id: int
    data: Dict[str, Any]


class OrderTracker:
    """Idempotent order tracker with unique ID generation."""
    
    def __init__(
        self,
        orders_file: str = "data/orders.json",
        order_events_file: str = "data/order_events.json",
        base_order_id: int = 1000000
    ):
        """
        Initialize order tracker.
        
        Args:
            orders_file: Path to orders file
            order_events_file: Path to order events file
            base_order_id: Base ID for order ID generation
        """
        self.orders_file = orders_file
        self.order_events_file = order_events_file
        self.base_order_id = base_order_id
        self._orders: Dict[int, Order] = {}
        self._next_order_id = base_order_id
        self._load_orders()
    
    def _load_orders(self) -> None:
        """Load orders from file."""
        import json
        try:
            with open(self.orders_file, 'r') as f:
                order_data = json.load(f)
                for order_id, order_data_item in order_data.items():
                    self._orders[order_id] = Order(**order_data_item)
        except FileNotFoundError:
            self._orders = {}
    
    def _save_orders(self) -> None:
        """Save orders to file."""
        import json
        orders_dict = {
            str(k): v.__dict__ for k, v in self._orders.items()
        }
        with open(self.orders_file, 'w') as f:
            json.dump(orders_dict, f, indent=2, default=str)
    
    def generate_order_id(self) -> int:
        """Generate unique order ID."""
        self._next_order_id += 1
        return self._next_order_id
    
    def create_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: Optional[float] = None,
        target_price: Optional[float] = None,
        nt8_order_id: Optional[int] = None
    ) -> Order:
        """
        Create new order with idempotent ID.
        
        Args:
            symbol: Symbol code
            side: "long" or "short"
            quantity: Order quantity
            stop_price: Stop price (optional)
            target_price: Target price (optional)
            nt8_order_id: NT8 order ID (optional, auto-generated if not provided)
            
        Returns:
            Created Order object
        """
        # Generate or use provided order ID
        order_id = nt8_order_id or self.generate_order_id()
        
        # Create order
        order = Order(
            order_id=order_id,
            nt8_order_id=nt8_order_id or order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            stop_price=stop_price,
            target_price=target_price,
            status="pending",
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Add to orders
        self._orders[order_id] = order
        self._save_orders()
        
        # Record event
        self._log_order_event(
            event_type="order_created",
            order_id=order_id,
            data={
                "symbol": symbol,
                "side": side,
                "quantity": quantity,
                "stop_price": stop_price,
                "target_price": target_price
            }
        )
        
        return order
    
    def update_order(
        self,
        order_id: int,
        stop_price: Optional[float] = None,
        target_price: Optional[float] = None,
        filled_qty: Optional[float] = None,
        remaining_qty: Optional[float] = None
    ) -> Order:
        """
        Update existing order.
        
        Args:
            order_id: Order ID
            stop_price: Updated stop price
            target_price: Updated target price
            filled_qty: Updated filled quantity
            remaining_qty: Updated remaining quantity
            
        Returns:
            Updated Order object
        """
        if order_id not in self._orders:
            raise ValueError(f"Order {order_id} not found")
        
        order = self._orders[order_id]
        
        # Update fields
        if stop_price is not None:
            order.stop_price = stop_price
        if target_price is not None:
            order.target_price = target_price
        if filled_qty is not None:
            order.filled_qty = filled_qty
        if remaining_qty is not None:
            order.remaining_qty = remaining_qty
        
        # Update timestamps
        order.updated_at = datetime.now()
        
        # Add fill history if filled
        if filled_qty is not None and filled_qty > 0:
            order.filled_at = datetime.now()
            order.fill_history.append({
                "timestamp": datetime.now().isoformat(),
                "filled_qty": filled_qty,
                "fill_price": order.stop_price or order.target_price
            })
        
        self._save_orders()
        
        # Record event
        self._log_order_event(
            event_type="order_updated",
            order_id=order_id,
            data={
                "stop_price": order.stop_price,
                "target_price": order.target_price,
                "filled_qty": order.filled_qty,
                "remaining_qty": order.remaining_qty
            }
        )
        
        return order
    
    def cancel_order(self, order_id: int) -> Order:
        """
        Cancel order.
        
        Args:
            order_id: Order ID
            
        Returns:
            Cancelled Order object
        """
        if order_id not in self._orders:
            raise ValueError(f"Order {order_id} not found")
        
        order = self._orders[order_id]
        order.status = "cancelled"
        order.cancelled_at = datetime.now()
        
        self._save_orders()
        
        # Record event
        self._log_order_event(
            event_type="order_cancelled",
            order_id=order_id,
            data={
                "cancelled_at": order.cancelled_at.isoformat()
            }
        )
        
        return order
    
    def get_order(self, order_id: int) -> Optional[Order]:
        """Get order by ID."""
        return self._orders.get(order_id)
    
    def get_orders_by_symbol(self, symbol: str) -> List[Order]:
        """Get all orders by symbol."""
        return [o for o in self._orders.values() if o.symbol == symbol]
    
    def get_pending_orders(self) -> List[Order]:
        """Get all pending orders."""
        return [o for o in self._orders.values() if o.status == "pending"]
    
    def detect_duplicates(self) -> List[Tuple[int, Order, Order]]:
        """
        Detect duplicate orders.
        
        Returns:
            List of (order_id, order1, order2) tuples
        """
        duplicates = []
        order_ids = list(self._orders.keys())
        
        for i, id1 in enumerate(order_ids):
            for id2 in order_ids[i + 1:]:
                if id1 == id2:
                    continue
                
                order1 = self._orders[id1]
                order2 = self._orders[id2]
                
                # Check if orders are duplicates (same symbol, side, quantity, status)
                if (order1.symbol == order2.symbol and
                    order1.side == order2.side and
                    order1.quantity == order2.quantity and
                    order1.status == order2.status):
                    duplicates.append((id1, order1, order2))
        
        return duplicates
    
    def _log_order_event(
        self,
        event_type: str,
        order_id: int,
        data: Dict[str, Any]
    ) -> None:
        """Log order event."""
        import json
        event = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "order_id": order_id,
            "data": data
        }
        
        try:
            with open(self.order_events_file, 'a') as f:
                f.write(json.dumps(event) + "\n")
        except Exception:
            pass
    
    def reconcile_orders(self, current_orders: Dict[str, Any]) -> Dict[str, Any]:
        """
        Reconcile orders with current state.
        
        Args:
            current_orders: Current orders dict
            
        Returns:
            Dict with reconciliation results
        """
        import json
        import hashlib
        
        # Compute hash of current orders
        orders_str = json.dumps(current_orders, sort_keys=True)
        orders_hash = hashlib.md5(orders_str.encode()).hexdigest()
        
        # Find last orders in journal
        last_journal_orders = None
        for event in reversed(self._state_journal):
            if event["event_type"] == "order_state":
                last_journal_orders = event["data"].get("orders")
                break
        
        # Compare
        orders_match = False
        if last_journal_orders:
            orders_match = json.dumps(current_orders, sort_keys=True) == json.dumps(last_journal_orders, sort_keys=True)
        
        return {
            "current_orders_hash": orders_hash,
            "last_journal_orders": last_journal_orders,
            "orders_match": orders_match,
            "journal_size": len(self._state_journal)
        }
