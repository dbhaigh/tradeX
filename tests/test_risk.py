from mnq_orb.risk import approve, estimate_risk


def test_risk_includes_fees_and_slippage():
    ex={"point_value_usd":2,"tick_value_usd":.5,"slippage_ticks_per_side":2,
        "estimated_round_trip_commission_fees_usd":1.5}
    rc={"risk_per_trade_usd":20,"max_contracts":1}
    assert estimate_risk(20000,19992,1,ex)==19.5
    assert approve(20000,19992,1,rc,ex).allowed

def test_too_wide_stop_is_rejected():
    ex={"point_value_usd":2,"tick_value_usd":.5,"slippage_ticks_per_side":2,
        "estimated_round_trip_commission_fees_usd":1.5}
    rc={"risk_per_trade_usd":20,"max_contracts":1}
    assert not approve(20000,19990,1,rc,ex).allowed
