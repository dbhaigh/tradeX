"""
Simulation execution adapter implementation.

Provides:
- Pure simulation mode
- Order management
- Fill reconciliation
- Signal and risk engine compatibility
"""
from abc import ABC
from .broker_adapter import ExecutionResult
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd


@dataclass
class SimulationOrderState:
    """Simulation order state."""
    order_id: int
    symbol: str
    side: str
    quantity: float
    stop_price: Optional[float] = None
    target_price: Optional[float] = None
    status: str = "pending"
    filled_qty: float = 0.0
    remaining_qty: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


class SimulationExecutionAdapter:
    """Simulation execution adapter implementation."""
    
    def __init__(
        self,
        base_order_id: int = 1000000,
        tick_data: Dict[str, Dict[str, float]] = None,
        equity: float = 100000.0
    ):
        """
        Initialize simulation execution adapter.
        
        Args:
            base_order_id: Base order ID
            tick_data: Dict of tick data by symbol
            equity: Starting equity
        """
        self.base_order_id = base_order_id
        self.tick_data = tick_data or {}
        self.equity = equity
        self._order_states: Dict[int, SimulationOrderState] = {}
        self._next_order_id: int = base_order_id
        self._fills: List[Dict[str, Any]] = []
    
    def connect(self) -> bool:
        """
        Connect to simulation engine.
        
        Returns:
            True if connection successful (always successful)
        """
        return True
    
    def disconnect(self) -> bool:
        """
        Disconnect from simulation engine.
        
        Returns:
            True if disconnect successful (always successful)
        """
        return True
    
    def get_order_state(self, order_id: int) -> Optional[SimulationOrderState]:
        """
        Get order state by order ID.
        
        Args:
            order_id: Order ID
            
        Returns:
            SimulationOrderState or None
        """
        if order_id not in self._order_states:
            return None
        
        order = self._order_states[order_id]
        return order
    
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
        """
        Place an order.
        
        Args:
            symbol: Symbol code
            side: "long" or "short"
            quantity: Order quantity
            stop_price: Stop price (optional)
            target_price: Target price (optional)
            order_id: Optional order ID
            
        Returns:
            ExecutionResult
        """
        # Generate or use provided order ID
        if order_id is None:
            order_id = self._generate_order_id()
        
        # Create order state
        order = SimulationOrderState(
            order_id=order_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            stop_price=stop_price,
            target_price=target_price,
            status="pending"
        )
        
        # Store order state
        self._order_states[order_id] = order
        
        # Simulate fill
        fill_result = self.simulate_fill(
            entry_price=self._get_last_price(symbol),
            qty=quantity,
            fill_type="market"
        )
        
        # Update order state
        order.status = "filled"
        order.filled_qty = fill_result["filled_qty"]
        order.remaining_qty = fill_result["remaining_qty"]
        order.updated_at = datetime.now()
        
        # Store fill
        self._fills.append({
            "order_id": order_id,
            "symbol": symbol,
            "side": side,
            "filled_qty": fill_result["filled_qty"],
            "remaining_qty": fill_result["remaining_qty"],
            "fill_price": fill_result["fill_price"],
            "fill_time": datetime.now()
        })
        
        # Update equity
        self.equity -= self._calculate_cost(fill_result["fill_price"], quantity)
        
        # Return execution result
        return ExecutionResult(
            order_id=order_id,
            filled_qty=fill_result["filled_qty"],
            remaining_qty=fill_result["remaining_qty"],
            fill_price=fill_result["fill_price"],
            fill_time=fill_result["fill_time"],
            status="filled"
        )
    
    def cancel_order(self, order_id: int) -> ExecutionResult:
        """
        Cancel an order.
        
        Args:
            order_id: Order ID
            
        Returns:
            ExecutionResult
        """
        if order_id not in self._order_states:
            raise ValueError(f"Order {order_id} not found")
        
        order = self._order_states[order_id]
        order.status = "cancelled"
        order.cancelled_at = datetime.now()
        order.updated_at = datetime.now()
        
        # Update equity (recover filled quantity)
        self.equity += self._calculate_cost(
            order.stop_price or 0.0,
            order.filled_qty
        )
        
        return ExecutionResult(
            order_id=order_id,
            filled_qty=0.0,
            remaining_qty=0.0,
            fill_price=0.0,
            fill_time=datetime.now(),
            status="cancelled"
        )
    
    def get_orders(self) -> List[SimulationOrderState]:
        """
        Get all orders.
        
        Returns:
            List of SimulationOrderState objects
        """
        return list(self._order_states.values())
    
    def get_open_orders(self) -> List[SimulationOrderState]:
        """
        Get open (pending) orders.
        
        Returns:
            List of SimulationOrderState objects
        """
        return [o for o in self._order_states.values() if o.status == "pending"]
    
    def get_fills(self) -> List[Dict[str, Any]]:
        """
        Get fills.
        
        Returns:
            List of fill dicts
        """
        return self._fills
    
    def get_account_info(self) -> Dict[str, Any]:
        """
        Get account info.
        
        Returns:
            Account info dict
        """
        return {
            "account_name": "Simulation Account",
            "equity": self.equity,
            "margin_free": self.equity * 0.975,
            "margin_used": self.equity * 0.025,
            "margin_requirements": 0.025
        }
    
    def get_tick_data(self, symbol: str) -> Dict[str, float]:
        """
        Get tick data for symbol.
        
        Args:
            symbol: Symbol code
            
        Returns:
            Dict with bid, ask, last_price, etc.
        """
        # Get tick data from simulation
        if symbol in self.tick_data:
            return self.tick_data[symbol]
        
        # Return defaults
        return {
            "bid": 0.0,
            "ask": 0.0,
            "last_price": 0.0,
            "volume": 0.0
        }
    
    def _get_last_price(self, symbol: str) -> float:
        """
        Get last price for symbol.
        
        Args:
            symbol: Symbol code
            
        Returns:
            Last price
        """
        # Get last price from simulation
        if symbol in self.tick_data:
            return self.tick_data[symbol].get("last_price", 0.0)
        
        # Return defaults
        return 0.0
    
    def simulate_fill(
        self,
        entry_price: float,
        qty: float,
        fill_type: str = "market"
    ) -> Dict[str, Any]:
        """
        Simulate a fill.
        
        Args:
            entry_price: Entry price
            qty: Quantity
            fill_type: "market", "limit", or "stop"
            
        Returns:
            Dict with fill results
        """
        # Simulate fill
        filled_qty = qty
        remaining_qty = 0.0
        fill_price = entry_price
        
        return {
            "filled_qty": filled_qty,
            "remaining_qty": remaining_qty,
            "fill_price": fill_price,
            "fill_time": datetime.now(),
            "fill_type": fill_type
        }
    
    def _calculate_cost(self, price: float, qty: float) -> float:
        """
        Calculate fill cost.
        
        Args:
            price: Fill price
            qty: Quantity
            
        Returns:
            Cost
        """
        # Calculate cost
        cost = price * qty
        # Add slippage
        slippage = 0.5 * qty  # 0.5 tick slippage
        # Add commission
        commission = 1.5 * qty  # $1.5 per contract
        
        return cost + slippage + commission
