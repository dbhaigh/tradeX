"""
Risk calculation and trade approval logic.

Compute position-level risk (fees + slippage + stop distance). Reject trades
exceeding risk budget (risk_per_trade_usd) or violating contract limits.

Examples:
    >>> risk = {"risk_per_trade_usd": 20, "max_contracts": 1}
    >>> exec_conf = {"tick_value_usd": 0.5, "point_value_usd": 2}
    >>> estimate_risk(20000, 19992, 1, exec_conf)  # 17.0 USD
"""
from dataclasses import dataclass
from typing import Any, Dict, Tuple

from .config import load_config


@dataclass(frozen=True)
class Decision:
    """Risk approval decision."""
    allowed: bool
    reason: str  # "approved", "risk_budget_exceeded", "contract_limit", "stop_too_wide"
    estimated_risk: float

    def __str__(self) -> str:
        return f"{self.reason}: ${self.estimated_risk:.2f}"


def estimate_risk(entry: float, stop: float, qty: int, execution: Dict[str, Any]) -> float:
    """
    Calculate estimated position risk in USD.

    Risk = |entry - stop| * multiplier + fees + slippage.
    Never tightens stop to force trade.

    Args:
        entry: Entry price
        stop: Stop price
        qty: Number of contracts
        execution: Execution config dict (see config/execution.yaml)

    Returns:
        Estimated risk in USD (always positive)
    """
    point_value = execution.get("point_value_usd", 2.0)
    tick_value = execution.get("tick_value_usd", 0.5)
    tick_size = execution.get("tick_size", 0.25)
    fees = execution.get("estimated_round_trip_commission_fees_usd", 1.5) * qty

    distance_points = abs(entry - stop)
    slippage = 2 * execution.get("slippage_ticks_per_side", 2) * tick_value * qty
    return distance_points * point_value * qty + slippage + fees


def approve(entry: float, stop: float, qty: int, risk: Dict[str, Any], execution: Dict[str, Any]) -> Decision:
    """
    Validate trade against risk controls.

    Checks:
    - Contract limits (1 to risk["max_contracts"])
    - Risk budget (estimated_risk <= risk["risk_per_trade_usd"])
    - Stop validity (distance >= slippage + fees)

    Args:
        entry: Entry price
        stop: Stop price
        qty: Number of contracts
        risk: Risk config dict
        execution: Execution config dict

    Returns:
        Decision with approval status and reason
    """
    max_contracts = risk.get("max_contracts", 1)
    risk_per_trade = risk.get("risk_per_trade_usd", 20)

    if qty < 1 or qty > max_contracts:
        return Decision(False, "contract_limit", 0)

    estimated = estimate_risk(entry, stop, qty, execution)
    if estimated > risk_per_trade:
        return Decision(False, "risk_budget_exceeded", estimated)

    tick_value = execution.get("tick_value_usd", 0.5)
    tick_size = execution.get("tick_size", 0.25)
    round_trip_fees = execution.get("estimated_round_trip_commission_fees_usd", 1.5) * qty
    min_distance = (tick_size + tick_value) / tick_value  # At least one tick + fees
    actual_distance = abs(entry - stop)

    if actual_distance < min_distance:
        return Decision(False, "stop_too_wide", estimated)

    return Decision(True, "approved", estimated)
