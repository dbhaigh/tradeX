"""
News feed integration for trading strategy.

Provides:
- News event loading and filtering
- Sentiment analysis
- News blackout periods
- Holiday and market closure filtering
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd


@dataclass
class NewsEvent:
    """News event with sentiment and date."""
    date: pd.Timestamp
    headline: str
    sentiment: int  # -1 (negative), 0 (neutral), 1 (positive)
    impact: str  # "high", "medium", "low"
    symbol: str  # Related symbol (e.g., "SPY", "ESZ26")


class NewsFeed:
    """Load and filter news events."""
    
    def __init__(self, data_path: str = "data/news_feed.csv"):
        """
        Initialize news feed loader.
        
        Args:
            data_path: Path to news feed CSV file
        """
        self.data_path = data_path
        self.events: List[NewsEvent] = []
        self.high_impact_events: List[NewsEvent] = []
    
    def load_events(self) -> List[NewsEvent]:
        """
        Load news events from CSV file.
        
        Returns:
            List of NewsEvent objects
        """
        import pandas as pd
        
        df = pd.read_csv(self.data_path)
        self.events = []
        for _, row in df.iterrows():
            event = NewsEvent(
                date=pd.to_datetime(row['date']),
                headline=row['headline'],
                sentiment=int(row['sentiment']),
                impact=row['impact'],
                symbol=row.get('symbol', '')
            )
            self.events.append(event)
        
        # Separate high impact events
        self.high_impact_events = [
            e for e in self.events 
            if e.impact == 'high'
        ]
        
        return self.events
    
    def get_high_impact_events(self) -> List[NewsEvent]:
        """Return high impact news events."""
        return self.high_impact_events
    
    def is_news_blackout(self, dt: Union[datetime, pd.Timestamp]) -> bool:
        """
        Check if datetime falls within a high-impact news event.
        
        Args:
            dt: Datetime to check
            
        Returns:
            True if in news blackout period
        """
        if not self.events:
            return False
        
        dt_check = pd.Timestamp(dt)
        for event in self.high_impact_events:
            if event.date.date() == dt_check.date():
                return True
        return False


class HolidayFilter:
    """Market holiday and closure filter."""
    
    def __init__(self, holidays_path: str = "data/holidays.txt"):
        """
        Initialize holiday filter.
        
        Args:
            holidays_path: Path to holidays file
        """
        self.holidays_path = holidays_path
        self.holidays: List[Tuple[int, int, int]] = []
    
    def load_holidays(self) -> List[Tuple[int, int, int]]:
        """
        Load holidays from file.
        
        Format: (month, day, year)
        
        Returns:
            List of (month, day, year) tuples
        """
        import pandas as pd
        
        if not self.holidays_path or not self.holidays_path.exists():
            return []
        
        self.holidays = []
        with open(self.holidays_path, 'r') as f:
            for line in f:
                parts = line.strip().split(',')
                if len(parts) >= 3:
                    month = int(parts[0])
                    day = int(parts[1])
                    year = int(parts[2])
                    self.holidays.append((month, day, year))
        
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
        year = dt_check.year
        month = dt_check.month
        day = dt_check.day
        
        for (m, d, y) in self.holidays:
            if y == year and m == month and d == day:
                return True
        return False
