"""
Multi-timeframe and multi-symbol research scaffolding.

Provides:
- Multi-timeframe indicator calculations
- Multi-symbol data aggregation
- Comparative analysis
- Backtest across timeframes
- Symbol weighting and correlation
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple, Union

import numpy as np
import pandas as pd


@dataclass
class TimeframeConfig:
    """Timeframe configuration."""
    name: str
    bar_minutes: int
    symbol: str = ""
    data_source: str = ""


@dataclass
class SymbolConfig:
    """Symbol configuration."""
    symbol: str
    weight: float = 1.0
    correlation_weight: float = 1.0
    volatility_weight: float = 1.0


class MultiTimeframeAnalyzer:
    """Multi-timeframe analysis engine."""
    
    def __init__(
        self,
        timeframe_configs: List[TimeframeConfig],
        data_files: Dict[str, str] = None,
        symbol_configs: List[SymbolConfig] = None
    ):
        """
        Initialize multi-timeframe analyzer.
        
        Args:
            timeframe_configs: List of timeframe configurations
            data_files: Dict mapping symbols to data file paths
            symbol_configs: List of symbol configurations
        """
        self.timeframe_configs = timeframe_configs
        self.data_files = data_files or {}
        self.symbol_configs = symbol_configs or []
        self._data: Dict[str, Dict[str, pd.DataFrame]] = {}
    
    def load_data(self, data_path: str = None) -> Dict[str, pd.DataFrame]:
        """
        Load data from files.
        
        Args:
            data_path: Optional data file path
            
        Returns:
            Dict with data by symbol and timeframe
        """
        if data_path is None:
            data_path = self.data_files.get(self.timeframe_configs[0].symbol)
        
        if not data_path or not data_path.exists():
            raise FileNotFoundError(f"Data file not found: {data_path}")
        
        import pandas as pd
        self._data = {}
        
        # Load data for each symbol and timeframe
        for tf in self.timeframe_configs:
            if tf.symbol in self.data_files:
                df = pd.read_csv(self.data_files[tf.symbol], parse_dates=['date'], index_col=0)
                df.index = pd.to_datetime(df.index)
                df = df.sort_index()
                self._data[tf.symbol] = self._data.get(tf.symbol, {})
                self._data[tf.symbol][tf.name] = df
        
        return self._data
    
    def calculate_multi_timeframe_indicators(
        self,
        data: Dict[str, Dict[str, pd.DataFrame]],
        config: Dict[str, Any]
    ) -> Dict[str, Dict[str, pd.DataFrame]]:
        """
        Calculate indicators across multiple timeframes.
        
        Args:
            data: Dict with data by symbol and timeframe
            config: Configuration dict
            
        Returns:
            Dict with indicators by symbol and timeframe
        """
        indicators = {}
        
        for symbol, timeframes in data.items():
            indicators[symbol] = {}
            
            for timeframe_name, df in timeframes.items():
                indicators[symbol][timeframe_name] = df.copy()
                
                # Calculate indicators
                indicators[symbol][timeframe_name]['ema_fast'] = df['close'].ewm(span=config['ema_fast'], adjust=False).mean()
                indicators[symbol][timeframe_name]['ema_slow'] = df['close'].ewm(span=config['ema_slow'], adjust=False).mean()
                indicators[symbol][timeframe_name]['atr'] = self._calculate_wilder_atr(df, config['atr_period'])
                indicators[symbol][timeframe_name]['vwap'] = self._calculate_session_vwap(df, config['session_start_date'], config['bar_minutes'])
                indicators[symbol][timeframe_name]['volume_avg'] = df['volume'].rolling(config['volume_lookback'], min_periods=1).mean().shift(1)
                indicators[symbol][timeframe_name]['volume_ratio'] = df['volume'] / df['volume_avg'].replace(0, np.nan)
                indicators[symbol][timeframe_name]['ema_slow_slope'] = indicators[symbol][timeframe_name]['ema_slow'] - indicators[symbol][timeframe_name]['ema_slow'].shift(config['ema_slope_lookback'])
        
        return indicators
    
    def _calculate_wilder_atr(self, df: pd.DataFrame, period: int) -> pd.Series:
        """Calculate Wilder's ATR."""
        prev = df['close'].shift()
        tr = pd.concat([df['high'] - df['low'], (df['high'] - prev).abs(), (df['low'] - prev).abs()], axis=1).max(axis=1)
        
        atr_values = []
        running_atr = None
        for idx in df.index:
            tr_val = tr[idx]
            if running_atr is None:
                running_atr = tr_val
            else:
                running_atr = (running_atr * (period - 1) + tr_val) / period
            atr_values.append(running_atr)
        
        return pd.Series(atr_values, index=df.index)
    
    def _calculate_session_vwap(self, df: pd.DataFrame, session_start: str, bar_minutes: int) -> pd.Series:
        """Calculate session-based VWAP."""
        typical = (df['high'] + df['low'] + df['close']) / 3
        pv = typical * df['volume']
        
        day = pd.DatetimeIndex(df.index).tz_localize("America/New_York")
        day = day.floor(f"{bar_minutes}min")
        
        session_vwap = pv.groupby(day.date).cumsum() / df['volume'].groupby(day.date).cumsum().replace(0, np.nan)
        
        return session_vwap
    
    def compare_timeframes(self, data: Dict[str, Dict[str, pd.DataFrame]]) -> Dict[str, Dict[str, Any]]:
        """
        Compare indicators across timeframes.
        
        Args:
            data: Dict with data by symbol and timeframe
            
        Returns:
            Dict with comparison metrics
        """
        comparison = {}
        
        for symbol in data.keys():
            comparison[symbol] = {}
            
            for timeframe_name in data[symbol].keys():
                df = data[symbol][timeframe_name]
                comparison[symbol][timeframe_name] = {
                    "ema_fast": df['ema_fast'].iloc[-1],
                    "ema_slow": df['ema_slow'].iloc[-1],
                    "atr": df['atr'].iloc[-1],
                    "vwap": df['vwap'].iloc[-1],
                    "volume_ratio": df['volume_ratio'].iloc[-1],
                    "ema_slow_slope": df['ema_slow_slope'].iloc[-1]
                }
        
        return comparison
    
    def aggregate_symbols(self, data: Dict[str, Dict[str, pd.DataFrame]]) -> Dict[str, pd.DataFrame]:
        """
        Aggregate data across symbols.
        
        Args:
            data: Dict with data by symbol and timeframe
            
        Returns:
            Aggregated data by timeframe
        """
        aggregated = {}
        
        for timeframe_name in data.keys():
            aggregated[timeframe_name] = {}
            
            for symbol in data.keys():
                if symbol in data:
                    df = data[symbol][timeframe_name]
                    aggregated[timeframe_name][symbol] = df.copy()
        
        return aggregated
    
    def calculate_correlation_matrix(self, data: Dict[str, Dict[str, pd.DataFrame]]) -> pd.DataFrame:
        """
        Calculate correlation matrix across symbols.
        
        Args:
            data: Dict with data by symbol and timeframe
            
        Returns:
            Correlation matrix
        """
        import numpy as np
        
        # Extract returns for each symbol
        returns = {}
        for symbol, timeframes in data.items():
            for timeframe_name, df in timeframes.items():
                returns[symbol] = df['close'].pct_change()
        
        # Calculate correlation matrix
        corr_matrix = pd.DataFrame(returns).corr()
        
        return corr_matrix
