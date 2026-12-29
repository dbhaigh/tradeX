"""
Contract roll management for CME futures.

Handles:
- Monthly/quarterly contract rotations
- Continuous front-month series construction
- Flagging and adjusting data around roll periods
"""

from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Tuple, Union
from pathlib import Path


# MNQ (MICRO E-mini Nasdaq-100) contract specifications
# Quarterly rotations: March, June, September, December
MNQ_ROLL_DATES = {
    2025: {
        "roll_dates": [
            (date(2025, 3, 17), "March", "June"),
            (date(2025, 6, 18), "June", "September"),
            (date(2025, 9, 16), "September", "December"),
            (date(2025, 12, 16), "December", "March"),
        ],
        "current_month": "H",
    },
    2026: {
        "roll_dates": [
            (date(2026, 3, 17), "March", "June"),
            (date(2026, 6, 18), "June", "September"),
            (date(2026, 9, 16), "September", "December"),
            (date(2026, 12, 16), "December", "March"),
        ],
        "current_month": "H",
    },
    2027: {
        "roll_dates": [
            (date(2027, 3, 16), "March", "June"),
            (date(2027, 6, 17), "June", "September"),
            (date(2027, 9, 16), "September", "December"),
            (date(2027, 12, 16), "December", "March"),
        ],
        "current_month": "H",
    },
    2028: {
        "roll_dates": [
            (date(2028, 3, 15), "March", "June"),
            (date(2028, 6, 17), "June", "September"),
            (date(2028, 9, 16), "September", "December"),
            (date(2028, 12, 15), "December", "March"),
        ],
        "current_month": "H",
    },
    2029: {
        "roll_dates": [
            (date(2029, 3, 15), "March", "June"),
            (date(2029, 6, 17), "June", "September"),
            (date(2029, 9, 16), "September", "December"),
            (date(2029, 12, 16), "December", "March"),
        ],
        "current_month": "H",
    },
    2030: {
        "roll_dates": [
            (date(2030, 3, 14), "March", "June"),
            (date(2030, 6, 17), "June", "September"),
            (date(2030, 9, 16), "September", "December"),
            (date(2030, 12, 16), "December", "March"),
        ],
        "current_month": "H",
    },
}

# Contract month symbols for quarterly contracts
MNQ_MONTH_SYMBOLS = {
    "March": "H",
    "June": "M",
    "September": "U",
    "December": "Z",
}


class ContractRollCalendar:
    """
    Contract roll calendar for MNQ futures.

    Tracks contract rotations and provides methods to:
    - Get current contract month for a date
    - Determine roll dates
    - Handle continuous contract series
    - Flag data around roll periods
    """

    def __init__(self, start_year: int = 2025, end_year: int = 2035, contract_symbol: str = "MNQ"):
        """
        Initialize contract roll calendar.

        Args:
            start_year: Start year for calendar
            end_year: End year for calendar
            contract_symbol: Contract symbol (default "MNQ" for Micro E-mini Nasdaq-100)
        """
        self.start_year = start_year
        self.end_year = end_year
        self.contract_symbol = contract_symbol.upper()
        self.roll_dates = self._build_roll_calendar()
        self.continuous_series = None

    def _build_roll_calendar(self) -> Dict[int, Dict]:
        """Build roll date calendar for all years."""
        roll_calendar = {}

        for year in range(self.start_year, self.end_year + 1):
            if year not in MNQ_ROLL_DATES:
                # Default to 2025 schedule for unknown years
                roll_calendar[year] = MNQ_ROLL_DATES[2025]["roll_dates"].copy()
            else:
                roll_calendar[year] = MNQ_ROLL_DATES[year]["roll_dates"].copy()

        return roll_calendar

    def get_contract_month(self, dt: Union[datetime, date]) -> Tuple[Optional[str], bool]:
        """
        Get the contract month for a given datetime.
        
        Args:
            dt: datetime or date object
            
        Returns:
            (contract_month, is_roll_month) tuple
                - contract_month: Current contract symbol (e.g., "H" for March)
                - is_roll_month: True if we're in the month where a roll occurs, False otherwise
        """
        if isinstance(dt, datetime):
            dt = dt.date()
        
        year = dt.year
        
        # Handle case where year is not in our data
        if year not in self.roll_dates:
            # Fall back to the latest year with data
            for y in range(year - 1, -1, -1):
                if y in self.roll_dates:
                    year = y
                    break
            
            if year not in self.roll_dates:
                return None, False
        
        # Get months in string format
        roll_data = self.roll_dates[year]
        current_month_name = ""
        prev_month_name = None
        current_month_symbol = ""
        prev_month_symbol = None
        
        for roll_date, curr_month_name, next_month_name in roll_data:
            if dt >= roll_date:
                current_month_name = curr_month_name
                next_month_name = next_month_name
                break
            else:
                current_month_name = curr_month_name
                prev_month_name = next_month_name
        
        # Convert month names to symbols
        current_month_symbol = MNQ_MONTH_SYMBOLS.get(current_month_name, current_month_name)
        prev_month_symbol = MNQ_MONTH_SYMBOLS.get(prev_month_name, prev_month_name) if prev_month_name else None
        
        # Determine if this is a roll transition
        if prev_month_symbol and current_month_symbol:
            is_roll_month = True
            roll_date_obj = prev_month_name + "/" + current_month_name
        else:
            is_roll_month = False
            roll_date_obj = current_month_name
        
        return current_month_symbol, is_roll_month

    def get_continuous_contract(self, dt: Union[datetime, date]) -> Optional[str]:
        """
        Get the continuous front-month contract for a date.

        Args:
            dt: datetime or date object

        Returns:
            Continuous contract symbol (e.g., "MNQ_FRA202503_H")
        """
        contract_month, _ = self.get_contract_month(dt)

        if not contract_month:
            return None

        month_date = dt.replace(day=1)
        month_num = month_date.month

        # Format: FR[Month]{year}_{contract_month}
        # E.g., FR032025_H for March 2025
        if contract_month in ["H", "M", "U", "Z"]:
            quarter = (month_num - 1) // 3 + 1  # 1=Q1, 2=Q2, 3=Q3, 4=Q4
            contract_str = f"FR{month_num:02d}{year}{contract_month}"
            return contract_str

        return contract_month

    def is_roll_period(self, dt: Union[datetime, date], window_days: int = 10) -> Dict:
        """
        Check if datetime is in a roll period.

        Args:
            dt: datetime or date object
            window_days: Number of days before/after roll date to consider

        Returns:
            Dict with roll info:
                - in_roll: bool - True if within roll window
                - roll_date: date or None - The actual roll date if in window
                - prev_month: str - Previous contract month
                - curr_month: str - Current contract month
                - next_month: str - Next contract month (only if just rolled)
                - days_until_roll: int - Days until roll (negative if already rolled)
        """
        if isinstance(dt, datetime):
            dt = dt.date()

        year = dt.year

        if year not in self.roll_dates:
            return {"in_roll": False, "roll_date": None, "prev_month": "H", "curr_month": "H",
                   "next_month": None, "days_until_roll": None}

        roll_data = self.roll_dates[year]

        # Find all roll dates for this year
        roll_events = []
        for roll_date, curr, next in roll_data:
            if roll_date.year == year:
                roll_events.append((roll_date, curr, next))

        if not roll_events:
            return {"in_roll": False, "roll_date": None, "prev_month": "H", "curr_month": "H",
                   "next_month": None, "days_until_roll": None}

        # Find current contract month
        current_month = None
        next_month = None
        for roll_date, curr, nxt in roll_events:
            if dt >= roll_date:
                current_month = curr
                next_month = nxt
                break

        if current_month:
            return {"in_roll": False, "roll_date": None, "prev_month": None, "curr_month": current_month,
                   "next_month": None, "days_until_roll": None}

        # We're before first roll of the year
        first_roll_date = roll_events[0][0]
        days_until = (first_roll_date - dt).days
        return {"in_roll": True, "roll_date": first_roll_date, "prev_month": None,
               "curr_month": roll_events[0][1], "next_month": roll_events[0][2],
               "days_until_roll": days_until}

    def build_continuous_series(self, date_range: Tuple[datetime, datetime], 
                                contract_lookup: Optional[Dict[date, str]] = None) -> List[Tuple[str, str, datetime]]:
        """
        Build continuous front-month series for a date range.

        Args:
            date_range: (start_date, end_date) tuple
            contract_lookup: Optional dict mapping dates to contract symbols for custom handling

        Returns:
            List of (symbol, symbol, datetime) tuples for front-month and next-month contracts
        """
        if not contract_lookup:
            contract_lookup = self._build_contract_lookup_for_range(date_range)

        continuous = []
        current_date = date_range[0]

        while current_date <= date_range[1].date():
            contract_month = contract_lookup.get(current_date, self.get_contract_month(current_date)[0])
            roll_info = self.is_roll_period(current_date)
            
            # Determine if we should switch to front month
            if roll_info["in_roll"]:
                roll_date = roll_info["roll_date"]
                next_month = roll_info["next_month"]
                days_until = roll_info["days_until_roll"]

                if days_until <= 0:
                    contract_month = next_month

                if current_date < roll_date and current_date + timedelta(days=days_until) >= roll_date:
                    continuous.append((contract_month, next_month, current_date))

            continuous.append((contract_month, contract_month, current_date))
            current_date += timedelta(days=1)

        return continuous

    def _build_contract_lookup_for_range(self, date_range: Tuple[datetime, datetime]) -> Dict[date, str]:
        """Build a mapping of dates to contract months for a date range."""
        lookup = {}
        current_date = date_range[0]

        while current_date <= date_range[1].date():
            contract_month = self.get_contract_month(current_date)[0]
            lookup[current_date] = contract_month
            current_date += timedelta(days=1)

        return lookup

    def adjust_series_for_roll(self, series: List[Tuple[str, datetime, float, float, float, float, float, str]],
                              roll_date: date, prev_contract: str, next_contract: str,
                              data_field: str = "close", 
                              adjust_strategy: str = "proportional") -> List[Tuple[str, datetime, float, float, float, float, float, str]]:
        """
        Adjust price/volume series around a contract roll.

        Args:
            series: List of (symbol, datetime, ohlcv_dict, ...) tuples
            roll_date: Date when roll occurs
            prev_contract: Previous contract symbol
            next_contract: New contract symbol
            data_field: Field name to adjust (default "close")
            adjust_strategy: "proportional" or "replace"

        Returns:
            Adjusted series with roll adjustments applied
        """
        adjusted = []
        prev_ohlcv = None

        for symbol, dt, ohlcv, vol, open_price, high, low, close, volume in series:
            if dt.date() == roll_date:
                if ohlcv:
                    # Apply adjustment to OHLCV data
                    if adjust_strategy == "proportional":
                        # Calculate price ratio based on previous day's close
                        if prev_ohlcv and prev_ohlcv[6] > 0:
                            ratio = close / prev_ohlcv[6]
                        else:
                            ratio = 1.0
                        # Apply ratio to all prices
                        ohlcv = dict(ohlcv)
                        ohlcv[0] = ohlcv[0] * ratio  # Open
                        ohlcv[1] = ohlcv[1] * ratio  # High
                        ohlcv[2] = ohlcv[2] * ratio  # Low
                        ohlcv[3] = ohlcv[3] * ratio  # Close
                    elif adjust_strategy == "replace":
                        # Replace with next month's opening price (use previous close as proxy)
                        ohlcv = {
                            0: close,  # Open
                            1: high if high else close,  # High
                            2: low if low else close,  # Low
                            3: close,  # Close
                        }

                symbol = next_contract
                if len(adjusted) > 0 and adjusted[-1][0] == prev_contract:
                    # Add transition flag
                    vol = vol * 2 if vol > 0 else vol  # Artificial volume spike at roll

            adjusted.append((symbol, dt, ohlcv, vol, open_price, high, low, close, volume))
            prev_ohlcv = ohlcv

        return adjusted

    def filter_roll_period_data(self, series: List[Tuple[str, datetime, Dict]], 
                               roll_window_days: int = 5) -> Tuple[List[Tuple], List[Tuple]]:
        """
        Filter and separate data into pre-roll and post-roll series.

        Args:
            series: List of (symbol, datetime, ohlcv_dict) tuples
            roll_window_days: Days before/after roll to include

        Returns:
            (pre_roll_series, post_roll_series) tuples
        """
        # Find all roll dates in the series
        roll_dates = set()
        for symbol, dt, ohlcv in series:
            # Check if this date is within roll window for any month transition
            roll_info = self.is_roll_period(dt, roll_window_days)
            if roll_info["in_roll"]:
                roll_dates.add(dt)

        pre_roll = []
        post_roll = []

        for symbol, dt, ohlcv in series:
            if dt in roll_dates:
                continue  # Skip roll dates in filtered series
            else:
                if dt.date() < roll_dates:
                    pre_roll.append((symbol, dt, ohlcv))
                else:
                    post_roll.append((symbol, dt, ohlcv))

        return pre_roll, post_roll

    def get_roll_gap(self, dt: Union[datetime, date]) -> Optional[float]:
        """
        Get the expected gap at the next roll for a given date.

        Args:
            dt: datetime or date object

        Returns:
            Expected gap percentage or None if not applicable
        """
        roll_info = self.is_roll_period(dt)

        if not roll_info["in_roll"]:
            return None

        prev_month = roll_info["prev_month"]
        next_month = roll_info["next_month"]

        if prev_month and next_month:
            # Get historical roll gaps from CME or calculate based on previous day
            # For now, return a default gap estimate
            # In production, this would be looked up from historical data
            return 0.0  # Default - should be replaced with actual gap data

        return None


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


# Convenience class that combines CMECalendar with contract roll info
class FocalContractCalendar:
    """
    Combined CME session calendar with contract roll awareness.

    Provides:
    - Session boundaries
    - Contract month identification
    - Roll date tracking
    - Data adjustment utilities
    """

    def __init__(self, session_calendar: "CMECalendar", contract_calendar: ContractRollCalendar):
        """
        Initialize combined calendar.

        Args:
            session_calendar: CME session calendar
            contract_calendar: Contract roll calendar
        """
        self.session_calendar = session_calendar
        self.contract_calendar = contract_calendar

    def is_valid_trading_datetime(self, dt: datetime) -> Tuple[bool, Optional[str]]:
        """
        Check if datetime is a valid trading time and get current contract.

        Args:
            dt: datetime to check

        Returns:
            (is_valid, contract_symbol)
        """
        is_valid = self.session_calendar.is_valid_session(dt)

        if is_valid:
            contract = self.contract_calendar.get_contract_month(dt)
        else:
            contract = self.contract_calendar.get_contract_month(dt)  # Still return contract even on holidays

        return is_valid, contract

    def get_session_and_contract(self, dt: datetime) -> Tuple[Optional[Tuple], Optional[str]]:
        """
        Get session info and contract symbol for datetime.

        Args:
            dt: datetime to check

        Returns:
            (session_info, contract_symbol)
        """
        session = self.session_calendar.get_session_for_datetime(dt)
        contract = self.contract_calendar.get_contract_month(dt)
        return session, contract