"""
News and economic calendar blackout filter.

Provides:
- Configurable high-impact news events
- Economic calendar integration
- Entry veto logic around news releases
- Flat forcing around releases
- News impact scoring
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd


@dataclass
class EconomicEvent:
    """Economic event with impact level and date."""
    date: pd.Timestamp
    event_name: str
    impact: str  # "high", "medium", "low"
    expected_value: float  # Expected value (e.g., 3.5 for unemployment rate)
    actual_value: Optional[float] = None  # Actual value (post-event)
    forecast: Optional[float] = None  # Forecast (pre-event)
    symbol: str = ""  # Related symbol (e.g., "ESZ26", "SPY")


class EconomicCalendar:
    """Economic calendar with news blackout periods."""
    
    def __init__(self, events_path: str = "data/economic_calendar.csv"):
        """
        Initialize economic calendar.
        
        Args:
            events_path: Path to economic calendar CSV file
        """
        self.events_path = events_path
        self.events: List[EconomicEvent] = []
        self.high_impact_events: List[EconomicEvent] = []
    
    def load_events(self) -> List[EconomicEvent]:
        """
        Load economic events from CSV file.
        
        Returns:
            List of EconomicEvent objects
        """
        import pandas as pd
        
        df = pd.read_csv(self.events_path)
        self.events = []
        for _, row in df.iterrows():
            event = EconomicEvent(
                date=pd.to_datetime(row['date']),
                event_name=row['event_name'],
                impact=row['impact'],
                expected_value=row['expected_value'],
                actual_value=row.get('actual_value'),
                forecast=row.get('forecast'),
                symbol=row.get('symbol', '')
            )
            self.events.append(event)
        
        # Separate high impact events
        self.high_impact_events = [
            e for e in self.events 
            if e.impact == 'high'
        ]
        
        return self.events
    
    def get_high_impact_events(self) -> List[EconomicEvent]:
        """Return high impact economic events."""
        return self.high_impact_events
    
    def get_events_by_date(self, dt: Union[datetime, pd.Timestamp]) -> Optional[EconomicEvent]:
        """
        Get economic event for a given datetime.
        
        Args:
            dt: Datetime to check
            
        Returns:
            EconomicEvent if event exists, None otherwise
        """
        dt_check = pd.Timestamp(dt)
        for event in self.events:
            if event.date.date() == dt_check.date():
                return event
        return None
    
    def is_news_blackout(self, dt: Union[datetime, pd.Timestamp]) -> bool:
        """
        Check if datetime falls within a high-impact news/economic event.
        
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
    
    def get_affected_symbols(self, dt: Union[datetime, pd.Timestamp]) -> List[str]:
        """
        Get symbols affected by an economic event.
        
        Args:
            dt: Datetime to check
            
        Returns:
            List of affected symbol codes
        """
        dt_check = pd.Timestamp(dt)
        affected_symbols = []
        
        for event in self.high_impact_events:
            if event.date.date() == dt_check.date():
                affected_symbols.append(event.symbol)
        
        return affected_symbols


class NewsFilter:
    """Filter news and economic events for trading decisions."""
    
    def __init__(self, economic_calendar: EconomicCalendar):
        """
        Initialize news filter.
        
        Args:
            economic_calendar: EconomicCalendar instance
        """
        self.economic_calendar = economic_calendar
        self.news_feed = None  # Can be initialized if needed
    
    def is_trading_day(self, dt: Union[datetime, pd.Timestamp]) -> bool:
        """
        Check if datetime is a valid trading day.
        
        Args:
            dt: Datetime to check
            
        Returns:
            True if trading day
        """
        dt_check = pd.Timestamp(dt)
        
        # Check if weekend
        if dt_check.dayofweek >= 5:  # Saturday or Sunday
            return False
        
        # Check if holiday
        if self.economic_calendar.is_holiday(dt):
            return False
        
        # Check if news blackout period
        if self.economic_calendar.is_news_blackout(dt):
            return False
        
        return True
    
    def should_veto_entry(self, dt: Union[datetime, pd.Timestamp]) -> bool:
        """
        Check if entry should be vetoed due to news/economic event.
        
        Args:
            dt: Datetime to check
            
        Returns:
            True if entry should be vetoed
        """
        dt_check = pd.Timestamp(dt)
        
        # Check for high-impact news/economic event
        if self.economic_calendar.is_news_blackout(dt):
            return True
        
        # Check for economic event within 15 minutes
        for event in self.economic_calendar.high_impact_events:
            if event.date.date() == dt_check.date():
                # Event is within 15 minutes of dt
                if abs((dt_check - event.date).total_seconds()) <= 15 * 60:
                    return True
        
        return False
    
    def should_force_flat(self, dt: Union[datetime, pd.Timestamp]) -> bool:
        """
        Check if position should be forced flat due to news/economic event.
        
        Args:
            dt: Datetime to check
            
        Returns:
            True if position should be forced flat
        """
        dt_check = pd.Timestamp(dt)
        
        # Check for high-impact economic event
        for event in self.economic_calendar.high_impact_events:
            if event.date.date() == dt_check.date():
                # Force flat 5 minutes before and after high-impact event
                if (dt_check >= event.date - pd.Timedelta(minutes=5) and
                    dt_check <= event.date + pd.Timedelta(minutes=5)):
                    return True
        
        return False
