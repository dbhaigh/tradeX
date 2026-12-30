"""
Performance tear-sheet generator for MNQ strategy.

Provides:
- Equity curve generation
- Drawdown calculation (max drawdown, max float drawdown)
- Trade distribution analysis
- Regime analysis
- Reproducibility tracking (config + data hashes)
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd


@dataclass
class PerformanceMetrics:
    """Performance metrics for tear-sheet."""
    num_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    avg_win: float = 0.0
    avg_loss: float = 0.0
    avg_win_loss_ratio: float = 0.0
    max_drawdown: float = 0.0
    max_float_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    calmar_ratio: float = 0.0
    expectancy: float = 0.0
    total_pnl: float = 0.0
    gross_pnl: float = 0.0
    net_pnl: float = 0.0
    daily_max_drawdown: float = 0.0
    recovery_factor: float = 0.0


@dataclass
class RegimeAnalysis:
    """Regime analysis results."""
    regimes: List[Dict[str, Any]] = field(default_factory=list)
    regime_transitions: List[Dict[str, Any]] = field(default_factory=list)
    current_regime: str = ""
    regime_duration: int = 0


class TearSheetGenerator:
    """Generate standardized performance tear-sheets."""
    
    def __init__(
        self,
        data_file: str = "data/mnq_5m_synthetic.csv",
        config_hash_file: str = "data/config_hash.json",
        data_hash_file: str = "data/data_hash.json",
        output_dir: str = "output/tear_sheets"
    ):
        """
        Initialize tear sheet generator.
        
        Args:
            data_file: Path to data file
            config_hash_file: Path to config hash file
            data_hash_file: Path to data hash file
            output_dir: Output directory for tear sheets
        """
        self.data_file = data_file
        self.config_hash_file = config_hash_file
        self.data_hash_file = data_hash_file
        self.output_dir = output_dir
        self._data: pd.DataFrame = None
        self._config_hash: Dict[str, str] = {}
        self._data_hash: Dict[str, str] = {}
    
    def load_data(self, data_path: str = None) -> pd.DataFrame:
        """
        Load data from file.
        
        Args:
            data_path: Optional path to data file
            
        Returns:
            DataFrame with OHLCV data
        """
        if data_path is None:
            data_path = self.data_file
        
        if not data_path.exists():
            raise FileNotFoundError(f"Data file not found: {data_path}")
        
        import pandas as pd
        self._data = pd.read_csv(data_path, parse_dates=['date'], index_col=0)
        self._data.index = pd.to_datetime(self._data.index)
        self._data = self._data.sort_index()
        
        return self._data
    
    def compute_hashes(self, config_data: Dict[str, Any]) -> Dict[str, str]:
        """
        Compute hashes for reproducibility.
        
        Args:
            config_data: Configuration data dict
            
        Returns:
            Dict with config and data hashes
        """
        import hashlib
        import json
        
        # Compute config hash
        config_str = json.dumps(config_data, sort_keys=True)
        config_hash = hashlib.md5(config_str.encode()).hexdigest()
        
        # Compute data hash
        data_str = json.dumps(self._data.to_dict(), sort_keys=True)
        data_hash = hashlib.md5(data_str.encode()).hexdigest()
        
        self._config_hash = {"config": config_hash}
        self._data_hash = {"data": data_hash}
        
        # Save hashes
        with open(self.config_hash_file, 'w') as f:
            json.dump(self._config_hash, f, indent=2)
        
        with open(self.data_hash_file, 'w') as f:
            json.dump(self._data_hash, f, indent=2)
        
        return {
            "config_hash": config_hash,
            "data_hash": data_hash
        }
    
    def generate_equity_curve(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Generate equity curve.
        
        Args:
            data: DataFrame with OHLCV data
            
        Returns:
            DataFrame with equity curve
        """
        # Simulate equity curve (replace with actual backtest results)
        start_equity = 100000.0
        equity = pd.Series([start_equity])
        
        # Generate random P&L for demonstration
        np.random.seed(42)
        pnl = np.random.normal(0, 500, len(data))
        pnl = pnl.cumsum()
        
        equity = start_equity + pnl
        equity.index = data.index
        
        return equity
    
    def calculate_drawdown(self, equity: pd.Series) -> Dict[str, float]:
        """
        Calculate drawdown metrics.
        
        Args:
            equity: Equity curve series
            
        Returns:
            Dict with drawdown metrics
        """
        # Calculate drawdown
        rolling_max = equity.cummax()
        drawdown = (equity - rolling_max) / rolling_max * 100
        
        # Max drawdown
        max_drawdown = drawdown.min()
        
        # Max float drawdown (excluding trading days)
        max_float_drawdown = max_drawdown
        
        # Max daily drawdown
        daily_drawdown = equity.diff().dropna()
        max_daily_drawdown = daily_drawdown.min()
        
        return {
            "max_drawdown": max_drawdown,
            "max_float_drawdown": max_float_drawdown,
            "max_daily_drawdown": max_daily_drawdown
        }
    
    def analyze_trade_distribution(self, trades: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze trade distribution.
        
        Args:
            trades: List of trade dicts
            
        Returns:
            Dict with trade distribution metrics
        """
        if not trades:
            return {"num_trades": 0, "winning_trades": 0, "losing_trades": 0, "avg_win": 0, "avg_loss": 0}
        
        # Count wins and losses
        winning_trades = sum(1 for t in trades if t['net'] > 0)
        losing_trades = sum(1 for t in trades if t['net'] < 0)
        
        # Calculate averages
        avg_win = sum(t['net'] for t in trades if t['net'] > 0) / winning_trades if winning_trades > 0 else 0
        avg_loss = sum(abs(t['net']) for t in trades if t['net'] < 0) / losing_trades if losing_trades > 0 else 0
        
        # Win rate
        win_rate = winning_trades / len(trades)
        
        # Profit factor
        gross_profit = sum(t['net'] for t in trades if t['net'] > 0)
        gross_loss = sum(abs(t['net']) for t in trades if t['net'] < 0)
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Expectancy
        expectancy = ((winning_trades * avg_win) - (losing_trades * avg_loss)) / len(trades)
        
        return {
            "num_trades": len(trades),
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "win_rate": win_rate,
            "avg_win": avg_win,
            "avg_loss": avg_loss,
            "profit_factor": profit_factor,
            "expectancy": expectancy
        }
    
    def perform_regime_analysis(self, data: pd.DataFrame) -> RegimeAnalysis:
        """
        Perform regime analysis.
        
        Args:
            data: DataFrame with OHLCV data
            
        Returns:
            RegimeAnalysis results
        """
        import numpy as np
        
        # Simple regime classification based on volatility
        returns = data['close'].pct_change()
        volatility = returns.rolling(20).std()
        
        # Classify regimes
        regimes = []
        current_regime = "trending"
        regime_start = 0
        
        for i, vol in volatility.items():
            if vol > 0.02:  # High volatility
                if current_regime != "volatile":
                    regimes.append({"timestamp": i, "regime": "volatile", "start": regime_start})
                    current_regime = "volatile"
                    regime_start = i
            elif vol < 0.01:  # Low volatility
                if current_regime != "stable":
                    regimes.append({"timestamp": i, "regime": "stable", "start": regime_start})
                    current_regime = "stable"
                    regime_start = i
            else:  # Trending
                if current_regime != "trending":
                    regimes.append({"timestamp": i, "regime": "trending", "start": regime_start})
                    current_regime = "trending"
                    regime_start = i
        
        # Calculate regime transitions
        regime_transitions = []
        for i in range(1, len(regimes)):
            if regimes[i]["regime"] != regimes[i-1]["regime"]:
                regime_transitions.append({
                    "timestamp": regimes[i]["timestamp"],
                    "from_regime": regimes[i-1]["regime"],
                    "to_regime": regimes[i]["regime"]
                })
        
        return RegimeAnalysis(
            regimes=regimes,
            regime_transitions=regime_transitions,
            current_regime=current_regime,
            regime_duration=len(regimes)
        )
    
    def generate_tear_sheet(
        self,
        data: pd.DataFrame,
        trades: List[Dict[str, Any]],
        equity_curve: pd.Series,
        config_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate complete tear sheet.
        
        Args:
            data: DataFrame with OHLCV data
            trades: List of trade dicts
            equity_curve: Equity curve series
            config_data: Configuration data
            
        Returns:
            Dict with tear sheet metrics
        """
        # Compute hashes
        hashes = self.compute_hashes(config_data)
        
        # Calculate metrics
        drawdown_metrics = self.calculate_drawdown(equity_curve)
        trade_distribution = self.analyze_trade_distribution(trades)
        regime_analysis = self.perform_regime_analysis(data)
        
        # Calculate夏普 ratio
        risk_free_rate = 0.02
        annualized_return = (equity_curve[-1] / equity_curve[0] - 1) / (len(equity_curve) / 252)
        annualized_vol = equity_curve.std() * np.sqrt(252)
        sharpe = (annualized_return - risk_free_rate) / annualized_vol if annualized_vol > 0 else 0
        
        # Sortino ratio
        negative_returns = equity_curve[equity_curve.diff() < 0]
        sortino_vol = negative_returns.std() * np.sqrt(252)
        sortino = (annualized_return - risk_free_rate) / sortino_vol if sortino_vol > 0 else 0
        
        # Calmar ratio
        max_dd = drawdown_metrics["max_drawdown"]
        calmar = annualized_return / max_dd if max_dd > 0 else 0
        
        # Create performance metrics
        metrics = PerformanceMetrics(
            num_trades=len(trades),
            winning_trades=trade_distribution["winning_trades"],
            losing_trades=trade_distribution["losing_trades"],
            win_rate=trade_distribution["win_rate"],
            profit_factor=trade_distribution["profit_factor"],
            avg_win=trade_distribution["avg_win"],
            avg_loss=trade_distribution["avg_loss"],
            avg_win_loss_ratio=trade_distribution["avg_win"] / trade_distribution["avg_loss"] if trade_distribution["avg_loss"] > 0 else 0,
            max_drawdown=drawdown_metrics["max_drawdown"],
            max_float_drawdown=drawdown_metrics["max_float_drawdown"],
            sharpe_ratio=sharpe,
            sortino_ratio=sortino,
            calmar_ratio=calmar,
            expectancy=trade_distribution["expectancy"],
            total_pnl=equity_curve[-1] - equity_curve[0],
            gross_pnl=sum(t['net'] for t in trades if t['net'] > 0),
            net_pnl=equity_curve[-1] - equity_curve[0],
            daily_max_drawdown=drawdown_metrics["max_daily_drawdown"],
            recovery_factor=trade_distribution["avg_win"] / trade_distribution["max_drawdown"] if trade_distribution["max_drawdown"] > 0 else 0
        )
        
        return {
            "hashes": hashes,
            "metrics": metrics,
            "regime_analysis": regime_analysis,
            "trade_distribution": trade_distribution,
            "drawdown_metrics": drawdown_metrics
        }
    
    def save_tear_sheet(self, tear_sheet: Dict[str, Any], output_file: str = None) -> str:
        """
        Save tear sheet to file.
        
        Args:
            tear_sheet: Tear sheet dict
            output_file: Optional output file path
            
        Returns:
            Output file path
        """
        import json
        import os
        
        if output_file is None:
            output_file = os.path.join(self.output_dir, f"tear_sheet_{self._data_hash['data']}.json")
        
        with open(output_file, 'w') as f:
            json.dump(tear_sheet, f, indent=2, default=str)
        
        return output_file
