"""
News feed and holiday filtering for the trading strategy.

Provides:
- NewsFeed: loads news events, flags high-intensity release days as blackouts
- HolidayFilter: loads exchange holidays from an ISO-date file

Data formats (see data/ directory):
- news_feed.csv: comment lines start with '#'; rows are
  ``timestamp,source,headline,sentiment,intensity`` where intensity is 0-1.
- holidays.txt: comment lines start with '#'; rows are ``YYYY-MM-DD``
  optionally followed by a tab and a description.
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Union

import pandas as pd

# News events at or above this intensity veto new entries for the day.
HIGH_IMPACT_THRESHOLD = 0.8


@dataclass
class NewsEvent:
    """News event with sentiment and release intensity."""

    date: pd.Timestamp
    source: str
    headline: str
    sentiment: float  # -1 (bearish) .. +1 (bullish)
    intensity: float  # 0..1


class NewsFeed:
    """Load and filter news events."""

    def __init__(self, data_path: Union[str, Path] = "data/news_feed.csv"):
        """
        Initialize news feed loader.

        Args:
            data_path: Path to news feed CSV file
        """
        self.data_path = Path(data_path)
        self.events: List[NewsEvent] = []
        self.high_impact_events: List[NewsEvent] = []

    def load_events(self) -> List[NewsEvent]:
        """
        Load news events from CSV file.

        Returns:
            List of NewsEvent objects
        """
        df = pd.read_csv(
            self.data_path,
            comment="#",
            header=None,
            names=["timestamp", "source", "headline", "sentiment", "intensity"],
        )
        self.events = []
        for _, row in df.iterrows():
            event = NewsEvent(
                date=pd.Timestamp(row["timestamp"]),
                source=str(row["source"]),
                headline=str(row["headline"]),
                sentiment=float(row["sentiment"]),
                intensity=float(row["intensity"]),
            )
            self.events.append(event)

        self.high_impact_events = [
            e for e in self.events if e.intensity >= HIGH_IMPACT_THRESHOLD
        ]

        return self.events

    def get_high_impact_events(self) -> List[NewsEvent]:
        """Return high impact news events."""
        return self.high_impact_events

    def is_news_blackout(self, dt: Union[datetime, pd.Timestamp]) -> bool:
        """
        Check if datetime falls on a high-impact news release day.

        Args:
            dt: Datetime to check

        Returns:
            True if in news blackout period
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


class HolidayFilter:
    """Market holiday and closure filter."""

    def __init__(self, holidays_path: Union[str, Path] = "data/holidays.txt"):
        """
        Initialize holiday filter.

        Args:
            holidays_path: Path to holidays file
        """
        self.holidays_path = Path(holidays_path)
        self.holidays: List[pd.Timestamp] = []

    def load_holidays(self) -> List[pd.Timestamp]:
        """
        Load holidays from file.

        Format: one ISO date (YYYY-MM-DD) per line; '#' comments and
        trailing tab-separated descriptions are ignored.

        Returns:
            List of holiday Timestamps (midnight, naive)
        """
        if not self.holidays_path or not self.holidays_path.exists():
            return []

        self.holidays = []
        with open(self.holidays_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                # Take the first field; ignore any trailing description
                date_str = line.split("\t")[0].split(",")[0].strip()
                try:
                    self.holidays.append(pd.Timestamp(date_str))
                except ValueError:
                    continue

        return self.holidays

    def is_holiday(self, dt: Union[datetime, pd.Timestamp]) -> bool:
        """
        Check if datetime is a market holiday.

        Args:
            dt: Datetime to check

        Returns:
            True if holiday
        """
        if not self.holidays:
            return False

        dt_check = pd.Timestamp(dt)
        for holiday in self.holidays:
            if dt_check.date() == holiday.date():
                return True
        return False