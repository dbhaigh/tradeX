"""
1-minute data resampler for MNQ strategy.

Provides:
- OHLCV data resampling from 5-minute to 1-minute bars
- Tick-level data aggregation
- Multi-timeframe resampling
- Volume adjustment
"""
from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd
import numpy as np


@dataclass
class ResampleConfig:
    """Resample configuration."""
    from_timeframe: str  # e.g., "5min"
    to_timeframe: str  # e.g., "1min"
    rule: str = "1min"
    fill_method: str = "ffill"
    interpolate_method: str = "linear"


class TimeframeResampler:
    """Timeframe resampler for OHLCV data."""
    
    def __init__(
        self,
        from_timeframe: str = "5min",
        to_timeframe: str = "1min",
        fill_method: str = "ffill",
        interpolate_method: str = "linear"
    ):
        """
        Initialize resampler.
        
        Args:
            from_timeframe: Source timeframe (e.g., "5min")
            to_timeframe: Target timeframe (e.g., "1min")
            fill_method: Method to fill NaN values
            interpolate_method: Method to interpolate
        """
        self.from_timeframe = from_timeframe
        self.to_timeframe = to_timeframe
        self.fill_method = fill_method
        self.interpolate_method = interpolate_method
        self._resampled_data: Dict[str, pd.DataFrame] = {}
    
    def resample(
        self,
        data: pd.DataFrame,
        symbol: str = "MNQ"
    ) -> pd.DataFrame:
        """
        Resample data from 5-minute to 1-minute bars.
        
        Args:
            data: DataFrame with OHLCV data (5-minute bars)
            symbol: Symbol code
            
        Returns:
            Resampled DataFrame (1-minute bars)
        """
        # Convert 5-minute data to 1-minute bars
        resampled = data.copy()
        
        # Set index to datetime
        if not isinstance(resampled.index, pd.DatetimeIndex):
            resampled.index = pd.to_datetime(resampled.index)
        
        # Resample to 1-minute frequency
        resampled_index = pd.DatetimeIndex(resampled.index)
        resampled_index = resampled_index.to_datetime()
        resampled_index = resampled_index.tz_localize(None)
        
        # Resample OHLCV
        resampled['open'] = resampled.index.to_series().resample('1min').min()
        resampled['high'] = resampled.index.to_series().resample('1min').max()
        resampled['low'] = resampled.index.to_series().resample('1min').min()
        resampled['close'] = resampled.index.to_series().resample('1min').last()
        resampled['volume'] = resampled.index.to_series().resample('1min').sum()
        
        # Fill NaN values
        resampled = resampled.fillna(method=self.fill_method)
        
        return resampled
    
    def resample_with_interpolation(
        self,
        data: pd.DataFrame,
        symbol: str = "MNQ"
    ) -> pd.DataFrame:
        """
        Resample data with interpolation.
        
        Args:
            data: DataFrame with OHLCV data (5-minute bars)
            symbol: Symbol code
            
        Returns:
            Resampled DataFrame (1-minute bars)
        """
        # Convert 5-minute data to 1-minute bars
        resampled = data.copy()
        
        # Set index to datetime
        if not isinstance(resampled.index, pd.DatetimeIndex):
            resampled.index = pd.to_datetime(resampled.index)
        
        # Resample OHLCV
        resampled_index = pd.DatetimeIndex(resampled.index)
        resampled_index = resampled_index.to_datetime()
        resampled_index = resampled_index.tz_localize(None)
        
        # Resample OHLCV
        resampled['open'] = resampled.index.to_series().resample('1min').first()
        resampled['high'] = resampled.index.to_series().resample('1min').max()
        resampled['low'] = resampled.index.to_series().resample('1min').min()
        resampled['close'] = resampled.index.to_series().resample('1min').last()
        resampled['volume'] = resampled.index.to_series().resample('1min').sum()
        
        # Interpolate price data
        resampled['open'] = resampled['open'].interpolate(method=self.interpolate_method)
        resampled['close'] = resampled['close'].interpolate(method=self.interpolate_method)
        resampled['high'] = resampled['high'].interpolate(method=self.interpolate_method)
        resampled['low'] = resampled['low'].interpolate(method=self.interpolate_method)
        
        # Fill NaN values
        resampled = resampled.fillna(method=self.fill_method)
        
        return resampled
    
    def resample_to_timeframe(
        self,
        data: pd.DataFrame,
        from_timeframe: str,
        to_timeframe: str,
        symbol: str = "MNQ"
    ) -> pd.DataFrame:
        """
        Resample data to target timeframe.
        
        Args:
            data: DataFrame with OHLCV data
            from_timeframe: Source timeframe (e.g., "5min")
            to_timeframe: Target timeframe (e.g., "1min")
            symbol: Symbol code
            
        Returns:
            Resampled DataFrame
        """
        # Convert to 1-minute frequency
        resampled = data.copy()
        
        # Set index to datetime
        if not isinstance(resampled.index, pd.DatetimeIndex):
            resampled.index = pd.to_datetime(resampled.index)
        
        # Resample OHLCV
        resampled_index = pd.DatetimeIndex(resampled.index)
        resampled_index = resampled_index.to_datetime()
        resampled_index = resampled_index.tz_localize(None)
        
        # Resample OHLCV
        resampled['open'] = resampled.index.to_series().resample(to_timeframe).first()
        resampled['high'] = resampled.index.to_series().resample(to_timeframe).max()
        resampled['low'] = resampled.index.to_series().resample(to_timeframe).min()
        resampled['close'] = resampled.index.to_series().resample(to_timeframe).last()
        resampled['volume'] = resampled.index.to_series().resample(to_timeframe).sum()
        
        # Fill NaN values
        resampled = resampled.fillna(method=self.fill_method)
        
        return resampled
