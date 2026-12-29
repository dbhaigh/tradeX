"""
Session calendar for CME (Chicago Mercantile Exchange) futures.

Provides:
- Trading day calendar with holidays, early closes, weekends
- Session templates: RTH (Regular Trading Hours), ETH (Electronic Trading Hours)
- Holiday and early close dates
- Support for configurable session boundaries via strategy.yaml
"""

from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Tuple, Union, Callable
from pathlib import Path


# CME Trading Hours (ET - Eastern Time)
# Globex Maintenance Window: Saturday 2:00-4:00 AM Central Time (CT)
# RTH: 09:30 - 16:00 ET (Regular Trading Hours)
# ETH: 17:30 - 20:00 ET (Electronic Trading Hours / Globex)

# Default CME session times (in minutes from midnight)
RTH_START_MIN = 9 * 60 + 30  # 09:30
RTH_END_MIN = 16 * 60  # 16:00

ETH_START_MIN = 17 * 60 + 30  # 17:30
ETH_END_MIN = 20 * 60  # 20:00

# Weekends are non-trading: Sunday (0) and Saturday (5 or 6 depending on locale)
# NOTE: This system uses C locale (0=Sunday, 1=Monday, ..., 6=Saturday)
WEEKEND_DAYS = {0, 5, 6}  # Sunday = 0, Saturday = 5 or 6

# Holidays (US Market Holidays + CME-specific)
# Format: (month, day_number, year, early_start_min, early_end_min, or_end_min, or_end_min)
HOLIDAYS = [
    # January
    (1, 1, 2026, None, None, None, None),  # New Year's Day
    (1, 19, 2026, None, None, None, None),  # MLK Day

    # February
    (2, 16, 2026, None, None, None, None),  # Presidents Day

    # May
    (5, 31, 2026, None, None, None, None),  # Memorial Day

    # June
    (6, 19, 2026, None, None, None, None),  # Juneteenth

    # July
    (7, 4, 2026, None, None, None, None),  # Independence Day

    # October
    (10, 12, 2026, None, None, None, None),  # Columbus Day

    # November
    (11, 11, 2026, None, None, None, None),  # Veterans Day

    # December
    (12, 25, 2026, None, None, None, None),  # Christmas
]
# early_start/end: Early trading (9:00-15:30 ET)
# no_start/end: Full day closed
HOLIDAYS_2026 = [
    # January
    (1, 1, 2026, None, None, None, None),  # New Year's Day
    (1, 19, 2026, None, None, None, None),  # MLK Day

    # February
    (2, 16, 2026, None, None, None, None),  # Presidents Day

    # May
    (5, 31, 2026, None, None, None, None),  # Memorial Day

    # June
    (6, 19, 2026, None, None, None, None),  # Juneteenth

    # July
    (7, 4, 2026, None, None, None, None),  # Independence Day

    # October
    (10, 12, 2026, None, None, None, None),  # Columbus Day

    # November
    (11, 11, 2026, None, None, None, None),  # Veterans Day

    # December
    (12, 25, 2026, None, None, None, None),  # Christmas
]

# CME Quarterly Contract Rolls
# Format: (year, month, contract_month, contract_symbol_suffix)
# Q1: March (H), Q2: June (M), Q3: September (U), Q4: December (Z)
MNQ_ROLL_DATES = {
    2025: [(3, 'H'), (6, 'M'), (9, 'U'), (12, 'Z')],
    2026: [(3, 'H'), (6, 'M'), (9, 'U'), (12, 'Z')],
    2027: [(3, 'H'), (6, 'M'), (9, 'U'), (12, 'Z')],
    2028: [(3, 'H'), (6, 'M'), (9, 'U'), (12, 'Z')],
    2029: [(3, 'H'), (6, 'M'), (9, 'U'), (12, 'Z')],
    2030: [(3, 'H'), (6, 'M'), (9, 'U'), (12, 'Z')],
}


def is_weekend(dt: datetime) -> bool:
    """Check if datetime falls on a weekend (Sunday or Saturday).
    
    Uses isoweekday() which is locale-independent (Monday=1, Sunday=7).
    """
    return dt.isoweekday() in {6, 7}  # Saturday = 6, Sunday = 7


def is_holiday(dt: datetime, year_only: bool = True) -> Tuple[bool, Optional[str]]:
    """
    Check if datetime falls on a CME holiday.

    Uses isoweekday() for timezone-independent day calculation.

    Args:
        dt: datetime to check
        year_only: If True, only check if any holiday exists in the month/year
                  If False, check exact date

    Returns:
        (is_holiday, holiday_name) or (False, None)
    """
    if year_only:
        month, day = dt.month, dt.day
        for holiday in HOLIDAYS:
            if holiday[0] == month and holiday[1] == day:
                return True, get_holiday_name(holiday)
        return False, None
    else:
        year, month, day = dt.year, dt.month, dt.day
        # Check if it's a weekend day (before checking holidays)
        if (dt.isoweekday() - 1) in WEEKEND_DAYS:
            return False, None
        # Check if it's a holiday
        for holiday in HOLIDAYS:
            if holiday[0] == month and holiday[1] == day and holiday[2] == year:
                return True, get_holiday_name(holiday)
        return False, None


def get_holiday_name(holiday: Tuple) -> str:
    """Get the name of a holiday from its (month, day, year) tuple."""
    names = {
        (1, 1): "New Year's Day",
        (1, 19): "Martin Luther King Jr. Day",
        (2, 16): "Presidents' Day",
        (5, 31): "Memorial Day",
        (6, 19): "Juneteenth",
        (7, 4): "Independence Day",
        (10, 12): "Columbus Day",
        (11, 11): "Veterans Day",
        (12, 25): "Christmas",
    }
    return names.get((holiday[0], holiday[1]), f"{holiday[2]} Holiday")


def get_market_hours(dt: datetime) -> Tuple[bool, str, Optional[Tuple]]:
    """
    Determine if datetime falls within market hours.

    Args:
        dt: datetime to check

    Returns:
        (is_market_hours, session_type, bounds) where:
        - is_market_hours: True if within trading hours
        - session_type: "RTH" or "ETH" or "NONE"
        - bounds: (start_min, end_min) in minutes from midnight
    """
    # Check weekend
    if is_weekend(dt):
        return False, "NONE", None

    # Check holiday
    if not is_holiday(dt, year_only=False)[0]:
        return True, "NONE", None

    # Check if in maintenance window (Saturday 2:00-4:00 AM CT = 2:00-3:00 AM ET)
    if dt.weekday() == 5 and dt.hour < 3:
        return False, "NONE", None

    # Determine session based on time
    hour, minute = dt.hour, dt.minute
    total_minutes = hour * 60 + minute

    if RTH_START_MIN <= total_minutes < RTH_END_MIN:
        return True, "RTH", (RTH_START_MIN, RTH_END_MIN)
    elif ETH_START_MIN <= total_minutes < ETH_END_MIN:
        return True, "ETH", (ETH_START_MIN, ETH_END_MIN)
    else:
        return False, "NONE", None


def get_session_boundaries(cfg: Optional[Dict] = None) -> Dict:
    """
    Get session boundaries based on strategy config or defaults.

    Args:
        cfg: Optional config dict from strategy.yaml

    Returns:
        Dict with session boundary configuration
    """
    defaults = {
        "session_type": "RTH",
        "session_start": "09:30",
        "session_end": "16:00",
        "break_start": "16:00",
        "break_end": "17:30",
        "globex_start": "17:30",
        "globex_end": "20:00",
        "cutoff_datetime": None,
        "timezone": "America/New_York",
    }

    if cfg:
        if "session_type" in cfg:
            defaults["session_type"] = cfg["session_type"]
        if "session_start" in cfg:
            defaults["session_start"] = cfg["session_start"]
        if "session_end" in cfg:
            defaults["session_end"] = cfg["session_end"]
        if "break_start" in cfg:
            defaults["break_start"] = cfg["break_start"]
        if "break_end" in cfg:
            defaults["break_end"] = cfg["break_end"]
        if "globex_start" in cfg:
            defaults["globex_start"] = cfg["globex_start"]
        if "globex_end" in cfg:
            defaults["globex_end"] = cfg["globex_end"]
        if "cutoff_datetime" in cfg:
            defaults["cutoff_datetime"] = cfg["cutoff_datetime"]
        if "timezone" in cfg:
            defaults["timezone"] = cfg["timezone"]

    return defaults


def is_session_boundary(dt: datetime, session_type: str) -> bool:
    """
    Check if datetime is a session boundary.

    Args:
        dt: datetime to check
        session_type: "RTH", "ETH", or "FULL"

    Returns:
        True if datetime is a session boundary
    """
    hours = {
        "09:30": 9 * 60 + 30,
        "16:00": 16 * 60,
        "17:30": 17 * 60 + 30,
        "20:00": 20 * 60,
        "09:00": 9 * 60,  # Early trading start
        "15:30": 15 * 60 + 30,  # Early trading end
    }

    if dt.weekday() in WEEKEND_DAYS:
        return False

    if session_type == "RTH":
        return "09:30" in [f"{dt.hour:02d}:{dt.minute:02d}" for h in hours for f in [f"{h/60//1}:{h%60:02d}"]]
    elif session_type == "ETH":
        return "17:30" in [f"{dt.hour:02d}:{dt.minute:02d}" for h in hours for f in [f"{h/60//1}:{h%60:02d}"]]
    else:
        return True


def get_trading_date_range(start_date: date, end_date: date, session_type: str = "RTH") -> List[datetime]:
    """
    Get all trading datetime indices for a date range.

    Args:
        start_date: Start date (date object)
        end_date: End date (date object)
        session_type: "RTH", "ETH", or "FULL"

    Returns:
        List of datetime objects for all trading periods
    """
    trading_dates = []
    current = start_date

    while current <= end_date:
        # Skip weekends
        if current.weekday() not in WEEKEND_DAYS:
            # Check holidays
            if not is_holiday(current)[0]:
                trading_dates.append(current)
        current += timedelta(days=1)

    return trading_dates


def get_session_dates(start_date: date, end_date: date, session_type: str = "RTH") -> List[Tuple[date, str, datetime, datetime]]:
    """
    Get session boundaries as tuples of (date, session_name, start_time, end_time).

    Args:
        start_date: Start date
        end_date: End date
        session_type: "RTH", "ETH", or "FULL"

    Returns:
        List of (date, session_name, start_dt, end_dt) tuples for each session
    """
    sessions = []
    current = start_date

    while current <= end_date:
        if current.weekday() not in WEEKEND_DAYS:
            if not is_holiday(current)[0]:
                start_dt = datetime.combine(current, datetime.min.time())
                
                if session_type == "RTH":
                    start_dt = start_dt.replace(hour=9, minute=30)
                    end_dt = start_dt.replace(hour=16, minute=0)
                elif session_type == "ETH":
                    start_dt = start_dt.replace(hour=17, minute=30)
                    end_dt = start_dt.replace(hour=20, minute=0)
                else:  # FULL
                    start_dt = start_dt.replace(hour=9, minute=0)
                    end_dt = start_dt.replace(hour=16, minute=30)
                
                end_dt = end_dt + timedelta(hours=1)  # Add buffer
                sessions.append((current, session_type, start_dt, end_dt))
        
        current += timedelta(days=1)

    return sessions


def is_session_date(dt: datetime, calendar: Dict) -> bool:
    """
    Check if datetime is within a trading session according to calendar.

    Args:
        dt: datetime to check
        calendar: Calendar dict with trading days and sessions

    Returns:
        True if datetime is within a trading session
    """
    dt_date = dt.date()

    # Check if date is in trading days
    if dt_date not in calendar.get("trading_days", []):
        return False

    # Check if date is a holiday
    if is_holiday(dt)[0]:
        return False

    # Check session boundaries
    for session in calendar.get("sessions", []):
        session_start, session_end = session
        if session_start <= dt < session_end:
            return True

    return False


class CMECalendar:
    """
    CME Trading Calendar with session support.

    Provides:
    - Trading day calendar with holidays
    - Session boundaries (RTH/ETH)
    - Contract roll dates
    """

    def __init__(self, start_year: int = 2025, end_year: int = 2030, session_type: str = "RTH"):
        """
        Initialize CME calendar.

        Args:
            start_year: Start year
            end_year: End year
            session_type: "RTH", "ETH", or "FULL"
        """
        self.start_year = start_year
        self.end_year = end_year
        self.session_type = session_type

        self.trading_days: Dict[int, List[date]] = {year: self._get_trading_days(year) for year in range(start_year, end_year + 1)}
        self.sessions: Dict[int, List[Tuple[date, str, datetime, datetime]]] = {
            year: self._get_sessions(year, session_type) for year in range(start_year, end_year + 1)
        }
        self.holidays: Dict[int, List[date]] = {year: self._get_holidays(year) for year in range(start_year, end_year + 1)}
        self.early_closes: Dict[int, List[Tuple[date, datetime, datetime]]] = {
            year: self._get_early_closes(year) for year in range(start_year, end_year + 1)
        }
        self.contract_rolls: Dict[int, List[Tuple[date, str, str]]] = {
            year: self._get_contract_rolls(year) for year in range(start_year, end_year + 1)
        }

    def _get_trading_days(self, year: int) -> List[date]:
        """Get all trading days for a year."""
        trading_days = []
        current = date(year, 1, 1)

        while current.year <= year:
            # Skip weekends
            if current.weekday() not in WEEKEND_DAYS:
                # Skip holidays
                if not is_holiday(current, year_only=True)[0]:
                    trading_days.append(current)
            current += timedelta(days=1)

        return trading_days

    def _get_sessions(self, year: int, session_type: str) -> List[Tuple[date, str, datetime, datetime]]:
        """Get all sessions for a year."""
        sessions = []
        current = date(year, 1, 1)

        while current.year <= year:
            # Skip weekends
            if current.weekday() not in WEEKEND_DAYS:
                # Skip holidays
                if not is_holiday(current, year_only=True)[0]:
                    start_dt = datetime.combine(current, datetime.min.time())
                    
                    if session_type == "RTH":
                        start_dt = start_dt.replace(hour=9, minute=30)
                        end_dt = start_dt.replace(hour=16, minute=0)
                    elif session_type == "ETH":
                        start_dt = start_dt.replace(hour=17, minute=30)
                        end_dt = start_dt.replace(hour=20, minute=0)
                    else:  # FULL
                        start_dt = start_dt.replace(hour=9, minute=0)
                        end_dt = start_dt.replace(hour=16, minute=30)
                    
                    end_dt = end_dt + timedelta(hours=1)
                    sessions.append((current, session_type, start_dt, end_dt))
            
            current += timedelta(days=1)

        return sessions

    def _get_holidays(self, year: int) -> List[date]:
        """Get all holidays for a year."""
        holidays = []
        for h in HOLIDAYS:
            if h[0] == year and h[2] == year:
                holidays.append(date(h[0], h[1], h[2]))
        return holidays

    def _get_early_closes(self, year: int) -> List[Tuple[date, datetime, datetime]]:
        """Get early close dates for a year."""
        early_closes = []
        for h in HOLIDAYS:
            if h[0] == year and h[2] == year and h[3] is not None:
                start = datetime(year, h[0], h[1], h[3])
                end = datetime(year, h[0], h[1], h[4])
                end = end + timedelta(hours=1)
                early_closes.append((date(h[0], h[1], h[2]), start, end))
        return early_closes

    def _get_contract_rolls(self, year: int) -> List[Tuple[date, str, str]]:
        """
        Get contract roll dates for a year.

        Returns:
            List of (roll_date, current_month, next_month) tuples
        """
        rolls = []
        if year in MNQ_ROLL_DATES:
            for roll_date, month in MNQ_ROLL_DATES[year]:
                rolls.append((date(year, roll_date, 1), date(year, roll_date, 1), month))
        return rolls

    def is_trading_day(self, dt: datetime) -> bool:
        """Check if datetime is a trading day."""
        if dt.weekday() in WEEKEND_DAYS:
            return False
        if not is_holiday(dt, year_only=False)[0]:
            return True
        return False

    def get_session_for_datetime(self, dt: datetime) -> Optional[Tuple[date, str, datetime, datetime]]:
        """Get the session containing a datetime."""
        year = dt.year

        if year not in self.sessions:
            return None

        # Search sessions for this year
        for session in self.sessions[year]:
            session_date, session_type, start_dt, end_dt = session
            if start_dt <= dt < end_dt:
                return session

        return None

    def get_contract_month(self, dt: datetime) -> Optional[str]:
        """
        Get the contract month for a datetime.

        Returns:
            Contract month symbol (e.g., "H" for March) or None
        """
        year = dt.year

        if year not in self.contract_rolls:
            return None

        for roll_date, current_month, next_month in self.contract_rolls[year]:
            if dt >= roll_date:
                return next_month
            else:
                return current_month

        return "H"  # Default to March for early dates

    def is_roll_period(self, dt: datetime) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Check if datetime is in a contract roll period.

        Returns:
            (in_roll, current_month, next_month)
        """
        year = dt.year

        if year not in self.contract_rolls:
            return False, None, None

        for roll_date, current_month, next_month in self.contract_rolls[year]:
            if dt >= roll_date:
                return True, current_month, next_month
            else:
                return False, current_month, current_month

        return False, "H", "H"

    def is_valid_session(self, dt: datetime) -> Tuple[bool, Optional[Tuple[date, str, datetime, datetime]]]:
        """
        Check if datetime is a valid trading session.

        Args:
            dt: datetime to check

        Returns:
            (is_valid, session_info) where session_info is (date, type, start, end) if valid
        """
        if not self.is_trading_day(dt):
            return False, None

        session = self.get_session_for_datetime(dt)
        return True, session


def load_calendar_config(path: Optional[str] = None) -> Dict:
    """
    Load calendar configuration from strategy.yaml.

    Args:
        path: Optional path to config file

    Returns:
        Config dict for calendar
    """
    config = {
        "session_type": "RTH",
        "session_start": "09:30",
        "session_end": "16:00",
        "break_start": "16:00",
        "break_end": "17:30",
        "globex_start": "17:30",
        "globex_end": "20:00",
        "timezone": "America/New_York",
    }

    if path and Path(path).exists():
        import yaml
        with open(path) as f:
            custom_config = yaml.safe_load(f)
            if custom_config.get("session_calendar", {}):
                config.update(custom_config["session_calendar"])

    return config


def is_trading_day(dt: datetime) -> bool:
    """Check if datetime is a trading day.
    
    Uses isoweekday() for timezone-independent calculation.
    """
    # Skip weekends
    if dt.isoweekday() in {1, 2, 3, 4, 5}:  # Monday to Friday
        return True
    if dt.isoweekday() in {6, 7}:  # Saturday or Sunday
        return False
    # Check if not a holiday
    if not is_holiday(dt, year_only=False)[0]:
        return True
    return True

# Initialize default calendar
DEFAULT_CALENDAR = CMECalendar(start_year=2025, end_year=2035, session_type="RTH")


def get_contract_symbol(dt: Union[datetime, date], contract_type: str = "MNQ") -> Optional[str]:
    """
    Get the current contract symbol for a datetime.

    Args:
        dt: datetime or date object
        contract_type: "MNQ" or other CME contract

    Returns:
        Contract symbol
    """
    return MNQ_ROLL_DATES[dt.year]["current_month"] if dt.year in MNQ_ROLL_DATES else None