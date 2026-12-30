"""
Tick-level fill simulator for MNQ execution.

Provides:
- Tick-level bar simulation from 5-minute bars
- Bid/ask spread modeling
- Partial fill simulation
- Fill priority: stop/target hit order
- Realistic execution simulation
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd


@dataclass
class TickBar:
    """Single tick-level bar (1-minute or 5-minute)."""
    timestamp: pd.Timestamp
    open: float
    high: float
    low: float
    close: float
    volume: int
    bid: float
    ask: float
    spread: float


class TickLevelFillSimulator:
    """Simulate tick-level fills with realistic bid/ask dynamics."""
    
    def __init__(
        self,
        bar_data: pd.DataFrame,
        bar_minutes: int = 5,
        bid_percentile: float = 99.0,
        ask_percentile: float = 99.0,
        spread_multiplier: float = 1.0,
        partial_fill_probability: float = 0.3,
        point_value: float = 2.0,
        tick_size: float = 0.25,
        contract_multiplier: float = 1.0
    ):
        """
        Initialize tick-level simulator.
        
        Args:
            bar_data: DataFrame with OHLCV data (5-minute bars)
            bar_minutes: Bar frequency in minutes
            bid_percentile: Percentile for bid price (e.g., 99.0 for 99%)
            ask_percentile: Percentile for ask price
            spread_multiplier: Multiplier for spread (default: 1.0)
            partial_fill_probability: Probability of partial fill (0.0-1.0)
            point_value: Point value per contract
            tick_size: Tick size
            contract_multiplier: Contract multiplier (1.0 for MNQ)
        """
        self.bar_data = bar_data
        self.bar_minutes = bar_minutes
        self.bid_percentile = bid_percentile
        self.ask_percentile = ask_percentile
        self.spread_multiplier = spread_multiplier
        self.partial_fill_probability = partial_fill_probability
        self.point_value = point_value
        self.tick_size = tick_size
        self.contract_multiplier = contract_multiplier
        
        # Convert bar data to tick-level
        self._tick_data: Dict[pd.Timestamp, TickBar] = {}
        self._generate_tick_data()
    
    def _generate_tick_data(self):
        """Generate tick-level data from bar data."""
        if len(self.bar_data) < 2:
            return
        
        # Determine tick frequency
        freq = pd.Timedelta(minutes=self.bar_minutes)
        base_time = self.bar_data.index[0]
        
        # Generate ticks within each bar
        tick_count = int(len(self.bar_data) * 10)  # 10 ticks per bar (adjust as needed)
        tick_frequency = freq / tick_count
        
        current_tick = base_time
        tick_index = 0
        
        for bar_idx, bar in self.bar_data.iterrows():
            # Generate ticks for this bar
            bar_ticks = []
            base = bar.index[0]
            bar_end = bar.index[-1]
            bar_duration = bar_end - base
            
            # Distribute ticks across bar duration
            for _ in range(tick_count):
                if tick_index >= len(self.bar_data):
                    break
                tick_time = base + pd.Timedelta(minutes=tick_index)
                
                # Generate random OHLC within bar
                ohlc = self._generate_random_ohlcv(bar, tick_time)
                
                # Generate bid/ask around mid-price
                mid_price = (ohlc['high'] + ohlc['low']) / 2
                spread = self.spread_multiplier * self.tick_size * self.point_value
                
                # Generate bid/ask with spread
                bid = mid_price - spread / 2
                ask = mid_price + spread / 2
                
                # Ensure bid < ask
                if bid >= ask:
                    bid = ask - self.tick_size
                    ask = bid + self.spread
                
                tick_bar = TickBar(
                    timestamp=tick_time,
                    open=ohlc['open'],
                    high=ohlc['high'],
                    low=ohlc['low'],
                    close=ohlc['close'],
                    volume=ohlc['volume'],
                    bid=bid,
                    ask=ask,
                    spread=spread
                )
                bar_ticks.append(tick_bar)
                tick_index += 1
            
            self._tick_data[current_tick] = TickBar(
                timestamp=current_tick,
                open=bar['open'],
                high=bar['high'],
                low=bar['low'],
                close=bar['close'],
                volume=bar['volume'],
                bid=bar['bid'],
                ask=bar['ask'],
                spread=bar['spread']
            )
            current_tick = bar.index[-1]
    
    def _generate_random_ohlcv(self, bar: pd.Series, tick_time: pd.Timestamp) -> pd.Series:
        """Generate random OHLC within a bar."""
        # Generate random OHLC within bar range
        rng = np.random.default_rng()
        
        # Open at bar open (or slightly random)
        open_price = bar['open'] + rng.uniform(-self.tick_size, self.tick_size)
        
        # Generate random walk for high/low/close
        high = open_price + rng.uniform(0, bar['high'] - bar['low'])
        low = open_price - rng.uniform(0, bar['high'] - bar['low'])
        close = rng.choice([high, low])
        
        # Volume proportional to bar volume
        volume = int(bar['volume'] * rng.uniform(0.5, 2.0))
        
        return pd.Series({
            'open': open_price,
            'high': high,
            'low': low,
            'close': close,
            'volume': volume
        })
    
    def get_tick_spread(self, price: float) -> Tuple[float, float, float]:
        """
        Get bid, ask, and spread at a given price.
        
        Args:
            price: Price to get spread for
            
        Returns:
            Tuple of (bid, ask, spread)
        """
        # Find nearest tick
        nearest_ticks = [
            (k, v) for k, v in self._tick_data.items()
            if abs(v.close - price) < self.tick_size
        ]
        
        if not nearest_ticks:
            # Use bar data
            bid = self.bar_data['bid'].iloc[0]
            ask = self.bar_data['ask'].iloc[0]
            spread = self.bar_data['spread'].iloc[0]
        else:
            tick_time, tick = nearest_ticks[0]
            bid = tick.bid
            ask = tick.ask
            spread = tick.spread
        
        return bid, ask, spread
    
    def simulate_fill(
        self,
        entry_price: float,
        qty: int,
        fill_type: str = "market",
        time_limit: Optional[pd.Timestamp] = None
    ) -> Dict[str, Any]:
        """
        Simulate a fill at entry price with realistic dynamics.
        
        Args:
            entry_price: Entry price (bid or ask)
            qty: Number of contracts
            fill_type: "market", "limit", or "stop"
            time_limit: Optional time limit for fill
            
        Returns:
            Dict with fill results
        """
        # Get spread at entry price
        bid, ask, spread = self.get_tick_spread(entry_price)
        
        # Calculate fill price
        if fill_type == "market":
            # Market fill at mid-price with some randomness
            mid_price = (bid + ask) / 2
            fill_price = mid_price + np.random.normal(0, self.tick_size * 0.5)
        elif fill_type == "limit":
            # Limit order fills at best available price
            fill_price = bid
        else:  # stop
            # Stop order fills at stop price
            fill_price = entry_price
        
        # Apply partial fill probability
        total_volume = qty * self.point_value
        bar_volume = self.bar_data['volume'].sum()
        fill_probability = min(total_volume / bar_volume, 1.0)
        
        partial_fill_prob = self.partial_fill_probability * fill_probability
        
        # Simulate fill
        filled_qty = qty
        remaining_qty = qty
        
        while remaining_qty > 0:
            # Random partial fill
            if rng.random() < partial_fill_prob and remaining_qty > 0:
                partial_qty = int(remaining_qty * rng.random())
                filled_qty += partial_qty
                remaining_qty -= partial_qty
            
            # Advance time
            current_time = self.bar_data.index[-1]
            if time_limit and current_time >= time_limit:
                break
            
            # Move to next bar
            if self.bar_data.index.get_loc(current_time) < len(self.bar_data) - 1:
                current_time = self.bar_data.index[self.bar_data.index.get_loc(current_time) + 1]
        
        return {
            'filled_qty': filled_qty,
            'remaining_qty': remaining_qty,
            'fill_price': fill_price,
            'fill_type': fill_type,
            'partial_fill_ratio': 1 - (filled_qty / qty)
        }
