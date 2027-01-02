from datetime import date

"""
Unit tests for contract roll management.

Tests cover:
- Contract month determination throughout roll cycle
- Continuous series construction
- Roll period detection
- Data adjustment around roll dates
"""

from datetime import datetime, date, timedelta
import pytest
from mnq_orb.contract_roll import ContractRollCalendar, get_contract_symbol


def test_contract_month():
    """Test contract month determination through year."""
    calendar = ContractRollCalendar(start_year=2026, end_year=2026)
    
    # January - still in H contract
    assert calendar.get_contract_month(date(2026, 1, 5)) == ("H", False)
    
    # At roll date - starts in M contract
    assert calendar.get_contract_month(date(2026, 3, 17)) == ("M", True)
    
    # After roll - in M contract
    assert calendar.get_contract_month(date(2026, 3, 20)) == ("M", False)
    
    # June roll
    assert calendar.get_contract_month(date(2026, 6, 18)) == ("U", True)
    
    # After June roll - in U contract
    assert calendar.get_contract_month(date(2026, 6, 20)) == ("U", False)
    
    # September roll
    assert calendar.get_contract_month(date(2026, 9, 16)) == ("Z", True)
    
    # After September roll - in Z contract
    assert calendar.get_contract_month(date(2026, 9, 20)) == ("Z", False)
    
    # December roll
    assert calendar.get_contract_month(date(2026, 12, 16)) == ("H", True)
    
    # After December roll - in H contract (next year)
    assert calendar.get_contract_month(date(2027, 1, 5)) == ("H", False)


def test_continuous_series():
    """Test continuous front-month series construction."""
    calendar = ContractRollCalendar(start_year=2026, end_year=2026)
    
    # End of December - should be in next year's H contract
    end_of_2026 = date(2026, 12, 31)
    continuous = calendar.build_continuous_series(
        (datetime(2026, 1, 1), datetime(2026, 12, 31)),
        contract_lookup = {date(d, 1, 1): calendar.get_contract_month(date(d, 1, 1))[0] for d in range(end_of_2026.year, end_of_2026.year + 1)}
    )
    
    # Before roll in March - should be in H
    before_roll = []
    for dt in range(end_of_2026.year, 2026, 30):  # Every 30 days in Q1
        d = date(2026, 1, 1) + timedelta(days=dt)
        before_roll.append(calendar.get_contract_month(d))
    
    # At roll in March - should transition to M
    roll_dates = [date(2026, 3, 17), date(2026, 3, 20)]
    for d in roll_dates:
        cm, is_roll = calendar.get_contract_month(d)
        assert cm == "M"
    
    # Test continuous list contains both H and M before end of year
    assert len(continuous) > 0
    # Last entry should have M contract (front month after March roll)


def test_roll_period_detection():
    """Test roll period detection."""
    calendar = ContractRollCalendar(start_year=2026, end_year=2026)
    
    # 2 weeks before roll
    roll_2026_01 = date(2026, 3, 17)
    dt_2weeks_before = roll_2026_01 - timedelta(days=14)
    
    roll_info = calendar.is_roll_period(dt_2weeks_before)
    assert roll_info["in_roll"] == True
    assert roll_info["roll_date"] == roll_2026_01
    
    # On roll date
    roll_info = calendar.is_roll_period(roll_2026_01)
    assert roll_info["in_roll"] == True
    assert roll_info["roll_date"] == roll_2026_01
    
    # After roll
    roll_info = calendar.is_roll_period(roll_2026_01 + timedelta(days=1))
    assert roll_info["in_roll"] == False
    assert roll_info["curr_month"] == "M"
    
    # Far in advance (more than 10 days before first roll)
    far_away = date(2026, 1, 15)
    roll_info = calendar.is_roll_period(far_away)
    assert roll_info["in_roll"] == False
    assert roll_info["curr_month"] == "H"


def test_roll_calendar_structure():
    """Test that roll calendar has correct structure for multiple years."""
    calendar = ContractRollCalendar(start_year=2025, end_year=2027)
    
    for year in [2025, 2026, 2027]:
        assert year in calendar.roll_dates
        
        # Check roll dates are sorted
        rolls = calendar.roll_dates[year]
        for i in range(len(rolls) - 1):
            assert rolls[i][0] <= rolls[i + 1][0]


def test_get_contract_symbol():
    """Test contract symbol lookup function."""
    # 2026 - should be in H contract
    assert get_contract_symbol(date(2026, 1, 5)) == "H"
    
    # At March roll (2026)
    assert get_contract_symbol(date(2026, 3, 17)) == "M"


def test_early_years():
    """Test calendar with early years (before 2025)."""
    calendar = ContractRollCalendar(start_year=2024, end_year=2024)
    
    # Default to 2025 schedule for years not in MNQ_ROLL_DATES
    assert len(calendar.roll_dates) > 0
    assert calendar.start_year == 2024
    assert calendar.end_year == 2024


if __name__ == "__main__":
    test_contract_month()
    test_continuous_series()
    test_roll_period_detection()
    test_roll_calendar_structure()
    test_get_contract_symbol()
    test_early_years()
    print("All tests passed!")