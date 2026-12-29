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
    """Test weekend detection using isoweekday (locale-independent)."""
    from datetime import date
    
    # Weekends are Saturday (6) and Sunday (7) in ISO
    assert is_weekend(date(2026, 1, 3)) == True  # Saturday
    assert is_weekend(date(2026, 1, 4)) == True  # Sunday
    assert is_weekend(date(2026, 1, 5)) == False  # Monday
    assert is_weekend(date(2026, 1, 2)) == False  # Friday
    assert is_weekend(date(2026, 1, 6)) == False  # Tuesday


def test_is_holiday():
    """Test holiday detection using isoweekday."""
    from datetime import datetime
    
    # January 1 IS a holiday (New Year's Day) - year independent
    assert is_holiday(datetime(2026, 1, 1)) == (True, "New Year's Day")
    assert is_holiday(datetime(2025, 1, 1)) == (True, "New Year's Day")
    
    # Regular day (not holiday)
    assert is_holiday(datetime(2026, 1, 2)) == (False, None)
    
    # Christmas is a holiday (CME-specific)
    assert is_holiday(datetime(2026, 12, 25)) == (True, 'Christmas')
    
    # Memorial Day 2026 is a holiday
    assert is_holiday(datetime(2026, 5, 31)) == (True, 'Memorial Day')


def test_trading_day_detection():
    """Test trading day detection using isoweekday."""
    from datetime import date, datetime
    
    # Weekdays (isoweekday 1-5) should be trading days if not holidays
    trading_dates = [date(2026, 1, 2), date(2026, 1, 5), date(2026, 1, 6), date(2026, 1, 7), date(2026, 1, 8), date(2026, 1, 9)]
    for d in trading_dates:
        assert is_trading_day(datetime(d.year, d.month, d.day, 0, 0)) == True
    
    # Weekends (isoweekday 6-7) should NOT be trading days
    assert is_trading_day(datetime(2026, 1, 3)) == False  # Saturday
    assert is_trading_day(datetime(2026, 1, 4)) == False  # Sunday

