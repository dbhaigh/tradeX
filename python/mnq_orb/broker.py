"""
Broker-specific logic for MNQ execution.

Provides:
- Margin checks
- Account-specific limits
- Symbol-specific parameters
- Exchange-specific adjustments
"""
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class BrokerConfig:
    """Broker-specific configuration."""
    broker_name: str
    margin_requirements: Dict[str, float]
    account_type: str  # "retail", "professional", "institutional"
    symbol_specific: Dict[str, Any]


class BrokerLogic:
    """Broker-specific execution logic."""
    
    def __init__(self, broker_config: Dict[str, Any]):
        """
        Initialize broker logic.
        
        Args:
            broker_config: Broker configuration dict
        """
        self.broker_config = broker_config
        self.broker_name = broker_config.get("broker_name", "default")
        self.margin_requirements = broker_config.get("margin_requirements", {})
        self.account_type = broker_config.get("account_type", "retail")
        self.symbol_specific = broker_config.get("symbol_specific", {})
    
    def check_margin(self, qty: int, side: str) -> bool:
        """
        Check if position fits within margin requirements.
        
        Args:
            qty: Number of contracts
            side: "long" or "short"
            
        Returns:
            True if margin check passes
        """
        margin_req = self.margin_requirements.get("maintenance_margin_percent", 0.025)
        point_value = self.symbol_specific.get("point_value_usd", 2.0)
        
        # Calculate margin required
        margin_required = qty * point_value * margin_req
        
        # Check against account equity
        account_equity = self.broker_config.get("account_equity", 0)
        available_margin = account_equity * (1 - self.margin_requirements.get("maintenance_margin_percent", 0.025))
        
        return margin_required <= available_margin
    
    def get_position_limit(self, qty: int) -> bool:
        """
        Check if position size is within limits.
        
        Args:
            qty: Number of contracts
            
        Returns:
            True if position size is valid
        """
        max_positions = self.broker_config.get("max_positions", 5)
        min_positions = self.broker_config.get("min_positions", 1)
        
        return min_positions <= qty <= max_positions
    
    def get_tick_value(self) -> float:
        """Get tick value for the symbol."""
        return self.symbol_specific.get("tick_value_usd", 0.5)
    
    def get_point_value(self) -> float:
        """Get point value for the symbol."""
        return self.symbol_specific.get("point_value_usd", 2.0)
    
    def get_contract_multiplier(self) -> float:
        """Get contract multiplier (e.g., 0.5 for micro contracts)."""
        return self.symbol_specific.get("contract_multiplier", 1.0)
    
    def get_slippage_multiplier(self) -> float:
        """Get slippage multiplier for this broker."""
        return self.broker_config.get("slippage_multiplier", 1.0)
    
    def validate_account_type(self) -> bool:
        """
        Validate account type against broker restrictions.
        
        Returns:
            True if account type is valid
        """
        restricted_types = self.broker_config.get("restricted_account_types", [])
        return self.account_type not in restricted_types
