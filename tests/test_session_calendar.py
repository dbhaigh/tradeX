"""
Unit tests for session calendar.

Tests cover:
- Holiday detection
- Trading day detection
- Session boundary calculation (RTH/ETH)
- Contract month determination
- Calendar generation for year ranges
"""

from datetime import datetime, date, timedelta
import pytest
from mnq_orb.session_calendar import CMECalendar, is_weekend, is_holiday, get_trading_date_range, is_trading_day


def test_is_weekend():
    """Test weekend detection."""
    # Sunday (0) and Saturday (6) are weekends
    assert is_weekend(datetime(2026, 1, 1)) == False  # Monday
    assert is_weekend(datetime(2026, 1, 2)) == True  # Tuesday
    assert is_weekend(datetime(2026, 1, 3)) == False  # Wednesday
    assert is_weekend(datetime(2026, 1, 4)) == False  # Thursday
    assert is_weekend(datetime(2026, 1, 5)) == False  # Friday
    assert is_weekend(datetime(2026, 1, 6)) == True  # Saturday
    assert is_weekend(datetime(2026, 1, 7)) == False  # Sunday
    assert is_weekend(datetime(2026, 1, 8)) == True  # Monday


def test_is_holiday():
    """Test holiday detection."""
    # New Year's Day 2026
    assert is_holiday(date(2026, 1, 1)) == (True, "New Year's Day")
    
    # Regular day (not holiday)
    assert is_holiday(date(2026, 1, 2)) == (False, None)
    
    # New Year's Day 2025 (not in our calendar range)
    assert is_holiday(date(2025, 1, 1)) == (False, None)
    
    # Christmas 2026
    assert is_holiday(date(2026, 12, 25)) == (True, "Christmas")
    
    # Memorial Day 2026
    assert is_holiday(date(2026, 5, 31)) == (True, "Memorial Day")


def test_trading_day_detection():
    """Test trading day detection."""
    # Weekday that's not a holiday
    assert is_trading_day(datetime(2026, 1, 2)) == True  # Tuesday
    
    # Weekend
    assert is_trading_day(datetime(2026, 1, 6)) == False  # Saturday
    
    # Holiday
    assert is_trading_day(datetime(2026, 1, 1)) == False  # New Year's Day
    
    # Early close holiday (Memorial Day 2026)
    assert is_trading_day(datetime(2026, 5, 31)) == True  # Still trades, but early


def test_session_boundaries():
    """Test session boundary detection."""
    from mnq_orb.session_calendar import get_session_boundaries
    
    cfg = get_session_boundaries()
    
    # Default boundaries
    assert cfg["session_type"] == "RTH"
    assert "session_start" in cfg
    assert "session_end" in cfg
    assert "timezone" in cfg


def test_rth_session_boundaries():
    """Test RTH session time boundaries."""
    # RTH: 09:30 - 16:00 ET
    assert is_trading_day(datetime(2026, 1, 2, 0, 0)) == False  # Midnight
    assert is_trading_day(datetime(2026, 1, 2, 9, 30)) == True  # RTH start
    assert is_trading_day(datetime(2026, 1, 2, 15, 59)) == True  # RTH end (just before close)
    assert is_trading_day(datetime(2026, 1, 2, 16, 0)) == False  # RTH end
    assert is_trading_day(datetime(2026, 1, 2, 17, 30)) == True  # ETH start


def test_get_trading_date_range():
    """Test trading date range generation."""
    calendar = CMECalendar(start_year=2026, end_year=2026)
    
    # Test around New Year's Day (holiday)
    trading_days = calendar.trading_days[2026]
    
    # January 1 and January 19 should not be in trading days
    assert date(2026, 1, 1) not in trading_days
    assert date(2026, 1, 19) not in trading_days
    assert date(2026, 1, 2) in trading_days  # Tuesday
    assert date(2026, 1, 5) in trading_days  # Friday
    assert date(2026, 1, 6) not in trading_days  # Saturday
    assert date(2026, 1, 7) not in trading_days  # Sunday
    assert date(2026, 1, 8) in trading_days  # Monday


def test_get_sessions():
    """Test session generation."""
    calendar = CMECalendar(start_year=2026, end_year=2026, session_type="RTH")
    
    sessions = calendar.sessions[2026]
    
    # Check that sessions are generated for weekdays only
    for session_date, session_type, start_dt, end_dt in sessions:
        assert session_date.weekday not in [5, 6]  # Not weekends
        assert session_type == "RTH"
    
    # Check that trading days before Jan 1 are not included
    assert not any(session_date < date(2026, 1, 1) for session_date, _, _, _ in sessions)


def test_contract_months():
    """Test MNQ contract month determination."""
    calendar = CMECalendar(start_year=2026, end_year=2026)
    
    # Before roll (early January)
    assert calendar.get_contract_month(date(2026, 1, 5)) == "H"
    
    # At and after first roll (March)
    assert calendar.get_contract_month(date(2026, 3, 17)) == "M"  # Rolls to June
    
    # At and after second roll (June)
    assert calendar.get_contract_month(date(2026, 6, 18)) == "U"  # Rolls to September
    
    # At and after third roll (September)
    assert calendar.get_contract_month(date(2026, 9, 16)) == "Z"  # Rolls to December
    
    # At and after fourth roll (December)
    assert calendar.get_contract_month(date(2026, 12, 16)) == "H"  # Rolls to March next year


def test_early_closes():
    """Test early close detection."""
    calendar = CMECalendar(start_year=2026, end_year=2026)
    
    # Memorial Day 2026 is an early close
    early_closes = calendar.early_closes[2026]
    
    memday = date(2026, 5, 31)
    found_memday = any(date == memday for date, _, _ in early_closes)
    assert found_memday == True
    
    # Christmas is a full close (no early trade)
    # So it won't be in early_closes (only holidays with early trading are listed)


if __name__ == "__main__":
    test_is_weekend()
    test_is_holiday()
    test_trading_day_detection()
    test_session_boundaries()
    test_rth_session_boundaries()
    test_get_trading_date_range()
    test_get_sessions()
    test_contract_months()
    test_early_closes()
    print("All tests passed!")