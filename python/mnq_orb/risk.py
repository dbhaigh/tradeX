from dataclasses import dataclass

@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    estimated_risk: float

def estimate_risk(entry, stop, qty, execution):
    points = abs(entry-stop)
    slippage = 2*execution["slippage_ticks_per_side"]*execution["tick_value_usd"]*qty
    fees = execution["estimated_round_trip_commission_fees_usd"]*qty
    return points*execution["point_value_usd"]*qty + slippage + fees

def approve(entry, stop, qty, risk, execution):
    if qty < 1 or qty > risk["max_contracts"]:
        return Decision(False, "contract_limit", 0)
    amount = estimate_risk(entry, stop, qty, execution)
    if amount > risk["risk_per_trade_usd"]:
        return Decision(False, "risk_budget_exceeded", amount)
    return Decision(True, "approved", amount)
