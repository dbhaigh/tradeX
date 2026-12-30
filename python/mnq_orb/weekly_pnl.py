"""
Full weekly P&L tracking and open-equity drawdown tracking.

Provides:
- Weekly P&L tracking
- Open equity drawdown tracking
- Daily loss limit enforcement
- Margin buffer checks
- Stale quote detection
"""
from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd


@dataclass
class WeeklyPnL:
    """Weekly P&L tracking."""
    date: pd.Timestamp
    week_start: pd.Timestamp
    week_end: pd.Timestamp
    net_pnl: float
    gross_pnl: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    avg_win: float
    avg_loss: float
    profit_factor: float


@dataclass
class OpenEquityDrawdown:
    """Open equity drawdown tracking."""
    equity: float
    peak_equity: float
    drawdown: float
    max_drawdown: float
    recovery_factor: float


class WeeklyPnlTracker:
    """Weekly P&L tracker."""
    
    def __init__(
        self,
        starting_equity: float = 100000.0,
        weekly_pnl_file: str = "data/weekly_pnl.json"
    ):
        """
        Initialize weekly P&L tracker.
        
        Args:
            starting_equity: Starting equity
            weekly_pnl_file: File to store weekly P&L
        """
        self.starting_equity = starting_equity
        self.weekly_pnl_file = weekly_pnl_file
        self._weekly_pnls: List[WeeklyPnL] = []
        self._equity_curve: pd.Series = None
    
    def update(
        self,
        net_pnl: float,
        gross_pnl: float,
        total_trades: int,
        winning_trades: int,
        losing_trades: int,
        avg_win: float,
        avg_loss: float,
        profit_factor: float,
        equity: float,
        peak_equity: float,
        max_drawdown: float,
        recovery_factor: float
    ) -> WeeklyPnL:
        """
        Update weekly P&L.
        
        Args:
            net_pnl: Net P&L
            gross_pnl: Gross P&L
            total_trades: Total trades
            winning_trades: Winning trades
            losing_trades: Losing trades
            avg_win: Average win
            avg_loss: Average loss
            profit_factor: Profit factor
            equity: Current equity
            peak_equity: Peak equity
            max_drawdown: Max drawdown
            recovery_factor: Recovery factor
            
        Returns:
            WeeklyPnL
        """
        import json
        from datetime import datetime
        
        # Get current week
        now = datetime.now()
        week_start = pd.Timestamp(now.replace(day=1, hour=9, minute=30, second=0, microsecond=0)).normalize("D")
        week_end = pd.Timestamp(now.replace(day=31, hour=16, minute=0, second=0, microsecond=0)).normalize("D")
        
        # Create weekly P&L
        weekly_pnl = WeeklyPnL(
            date=now,
            week_start=week_start,
            week_end=week_end,
            net_pnl=net_pnl,
            gross_pnl=gross_pnl,
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            avg_win=avg_win,
            avg_loss=avg_loss,
            profit_factor=profit_factor
        )
        
        self._weekly_pnls.append(weekly_pnl)
        
        # Save to file
        with open(self.weekly_pnl_file, 'w') as f:
            json.dump([w.__dict__ for w in self._weekly_pnls], f, indent=2, default=str)
        
        return weekly_pnl
    
    def get_weekly_pnls(self) -> List[WeeklyPnL]:
        """Get all weekly P&L."""
        return self._weekly_pnls
    
    def get_last_week_pnl(self) -> Optional[WeeklyPnL]:
        """Get last week P&L."""
        if not self._weekly_pnls:
            return None
        return self._weekly_pnls[-1]


class OpenEquityDrawdownTracker:
    """Open equity drawdown tracker."""
    
    def __init__(
        self,
        starting_equity: float = 100000.0,
        drawdown_file: str = "data/drawdowns.json"
    ):
        """
        Initialize open equity drawdown tracker.
        
        Args:
            starting_equity: Starting equity
            drawdown_file: File to store drawdowns
        """
        self.starting_equity = starting_equity
        self.drawdown_file = drawdown_file
        self._equity_curve: pd.Series = None
        self._peak_equity: float = starting_equity
        self._max_drawdown: float = 0.0
        self._open_equity: float = starting_equity
    
    def update(
        self,
        equity: float,
        peak_equity: float,
        max_drawdown: float,
        recovery_factor: float
    ) -> OpenEquityDrawdown:
        """
        Update open equity drawdown.
        
        Args:
            equity: Current equity
            peak_equity: Peak equity
            max_drawdown: Max drawdown
            recovery_factor: Recovery factor
            
        Returns:
            OpenEquityDrawdown
        """
        # Update peak equity
        self._peak_equity = peak_equity
        self._max_drawdown = max_drawdown
        self._open_equity = equity
        
        # Calculate drawdown
        drawdown = (peak_equity - equity) / peak_equity * 100
        
        # Calculate recovery factor
        recovery_factor = self._peak_equity / abs(self._max_drawdown) if self._max_drawdown != 0 else 0
        
        # Create open equity drawdown
        open_equity_drawdown = OpenEquityDrawdown(
            equity=equity,
            peak_equity=peak_equity,
            drawdown=drawdown,
            max_drawdown=self._max_drawdown,
            recovery_factor=recovery_factor
        )
        
        # Save to file
        import json
        with open(self.drawdown_file, 'w') as f:
            json.dump({
                "peak_equity": self._peak_equity,
                "max_drawdown": self._max_drawdown,
                "open_equity": self._open_equity,
                "drawdown": drawdown,
                "recovery_factor": recovery_factor
            }, f, indent=2)
        
        return open_equity_drawdown
    
    def check_margin_buffer(
        self,
        equity: float,
        margin_used: float,
        margin_free: float,
        margin_requirements: float = 0.025
    ) -> bool:
        """
        Check margin buffer.
        
        Args:
            equity: Current equity
            margin_used: Margin used
            margin_free: Margin free
            margin_requirements: Margin requirement percentage
            
        Returns:
            True if margin buffer is sufficient
        """
        # Calculate margin buffer
        margin_buffer = margin_free * (1 - margin_requirements)
        
        # Check if margin buffer is sufficient
        return margin_buffer >= margin_used
    
    def check_stale_quotes(
        self,
        last_tick_time: datetime,
        current_time: datetime,
        stale_threshold: int = 60  # seconds
    ) -> bool:
        """
        Check for stale quotes.
        
        Args:
            last_tick_time: Last tick time
            current_time: Current time
            stale_threshold: Stale threshold in seconds
            
        Returns:
            True if quotes are stale
        """
        # Calculate time since last tick
        time_since_tick = (current_time - last_tick_time).total_seconds()
        
        # Check if quotes are stale
        return time_since_tick > stale_threshold
