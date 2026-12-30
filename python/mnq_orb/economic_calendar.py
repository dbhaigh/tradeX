"""
Economic calendar blackout filter.

Provides:
- EconomicEvent: a calendar entry with impact level
- EconomicCalendar: loads events, flags high-impact days as blackouts

Data format (data/economic_calendar.csv):
``date,event_name,impact,expected_value,actual_value,forecast,symbol``
where value fields may be non-numeric placeholders (e.g. "NA", "2.5%")
and are coerced to floats when possible.
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Union

import pandas as pd


@dataclass
class EconomicEvent:
    """Economic event with impact level and date."""

    date: pd.Timestamp
    event_name: str
    impact: str  # "high", "medium", "low"
    expected_value: Optional[float] = None
    actual_value: Optional[float] = None
    forecast: Optional[float] = None
    symbol: str = ""


def _to_float(value: object) -> Optional[float]:
    """Coerce a CSV value to float, returning None for placeholders like 'NA'."""
    if value is None:
        return None
    try:
        result = pd.to_numeric(value, errors="coerce")
    except (TypeError, ValueError):
        return None
    if pd.isna(result):
        return None
    return float(result)


class EconomicCalendar:
    """Economic calendar with news blackout periods."""

    def __init__(self, events_path: Union[str, Path] = "data/economic_calendar.csv"):
        """
        Initialize economic calendar.

        Args:
            events_path: Path to economic calendar CSV file
        """
        self.events_path = Path(events_path)
        self.events: List[EconomicEvent] = []
        self.high_impact_events: List[EconomicEvent] = []

    def load_events(self) -> List[EconomicEvent]:
        """
        Load economic events from CSV file.

        Returns:
            List of EconomicEvent objects
        """
        df = pd.read_csv(self.events_path, comment="#")
        self.events = []
        for _, row in df.iterrows():
            event = EconomicEvent(
                date=pd.Timestamp(row["date"]),
                event_name=str(row["event_name"]),
                impact=str(row["impact"]),
                expected_value=_to_float(row.get("expected_value")),
                actual_value=_to_float(row.get("actual_value")),
                forecast=_to_float(row.get("forecast")),
                symbol=str(row.get("symbol", "") or ""),
            )
            self.events.append(event)

        self.high_impact_events = [
            e for e in self.events if e.impact == "high"
        ]

        return self.events

    def get_high_impact_events(self) -> List[EconomicEvent]:
        """Return high impact economic events."""
        return self.high_impact_events

    def get_events_by_date(self, dt: Union[datetime, pd.Timestamp]) -> Optional[EconomicEvent]:
        """
        Get the first economic event for a given date.

        Args:
            dt: Datetime to check

        Returns:
            EconomicEvent if an event exists, None otherwise
        """
        dt_check = pd.Timestamp(dt)
        for event in self.events:
            if event.date.date() == dt_check.date():
                return event
        return None

    def is_news_blackout(self, dt: Union[datetime, pd.Timestamp]) -> bool:
        """
        Check if datetime falls on a high-impact economic event day.

        Args:
            dt: Datetime to check

        Returns:
            True if in blackout period
        """
        if not self.events:
            return False

        dt_check = pd.Timestamp(dt)
        if dt_check.tz is not None:
            dt_check = dt_check.tz_convert("America/New_York")
        for event in self.high_impact_events:
            if event.date.date() == dt_check.date():
                return True
        return False

    def get_affected_symbols(self, dt: Union[datetime, pd.Timestamp]) -> List[str]:
        """
        Get symbols affected by a high-impact event on the given date.

        Args:
            dt: Datetime to check

        Returns:
            List of affected symbol codes
        """
        dt_check = pd.Timestamp(dt)
        return [
            event.symbol
            for event in self.high_impact_events
            if event.date.date() == dt_check.date()
        ]