"""
Cost stress scenarios and Monte Carlo robustness testing.

Provides:
- Configurable cost stress scenarios (slippage, commissions, adverse selection)
- Monte Carlo simulation for robustness testing
- Walk-forward analysis
- Performance metrics under stress
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd


@dataclass
class CostScenario:
    """Cost stress scenario configuration."""
    name: str
    slippage_multiplier: float  # Multiplier for slippage ticks
    commission_multiplier: float  # Multiplier for commission fees
    adverse_selection: float  # Additional adverse selection (0.0-1.0)
    description: str


@dataclass
class MonteCarloScenario:
    """Monte Carlo scenario configuration."""
    name: str
    num_simulations: int  # Number of simulations (e.g., 1000)
    variance_multiplier: float  # Variance multiplier for noise
    drift_multiplier: float  # Drift multiplier for trend
    description: str


class CostStressScenarios:
    """Generate and run cost stress scenarios."""
    
    def __init__(
        self,
        base_slippage_ticks: int = 2,
        base_commission: float = 1.5,
        base_adverse_selection: float = 0.0
    ):
        """
        Initialize cost stress scenarios.
        
        Args:
            base_slippage_ticks: Base slippage in ticks
            base_commission: Base commission per trade
            base_adverse_selection: Base adverse selection
        """
        self.base_slippage_ticks = base_slippage_ticks
        self.base_commission = base_commission
        self.base_adverse_selection = base_adverse_selection
        self.scenarios: List[CostScenario] = []
    
    def add_scenario(
        self,
        name: str,
        slippage_multiplier: float,
        commission_multiplier: float,
        adverse_selection: float,
        description: str
    ) -> None:
        """
        Add a cost stress scenario.
        
        Args:
            name: Scenario name
            slippage_multiplier: Slippage multiplier (e.g., 2.0 = 2x)
            commission_multiplier: Commission multiplier (e.g., 1.5 = 1.5x)
            adverse_selection: Adverse selection (0.0-1.0)
            description: Scenario description
        """
        self.scenarios.append(CostScenario(
            name=name,
            slippage_multiplier=slippage_multiplier,
            commission_multiplier=commission_multiplier,
            adverse_selection=adverse_selection,
            description=description
        ))
    
    def get_scenarios(self) -> List[CostScenario]:
        """Return list of cost scenarios."""
        return self.scenarios
    
    def run_scenario(
        self,
        trades: List[Dict[str, Any]],
        scenario: CostScenario,
        equity: float = 100000.0
    ) -> Dict[str, Any]:
        """
        Run backtest with cost stress scenario.
        
        Args:
            trades: List of trade dicts with entry/exit prices
            scenario: CostScenario to apply
            equity: Starting equity
            
        Returns:
            Dict with performance metrics
        """
        # Calculate costs for each trade
        total_cost = 0.0
        gross_pnl = 0.0
        net_pnl = 0.0
        num_trades = len(trades)
        
        for trade in trades:
            entry = trade['entry']
            exit = trade['exit']
            side = trade['side']
            qty = trade['qty']
            
            # Calculate profit/loss
            if side == "long":
                pnl = (exit - entry) * qty * 2.0  # MNQ point value
            else:
                pnl = (entry - exit) * qty * 2.0
            
            gross_pnl += pnl
            
            # Calculate costs
            slippage = scenario.slippage_multiplier * self.base_slippage_ticks
            commission = scenario.commission_multiplier * self.base_commission * qty
            adverse = scenario.adverse_selection * qty * 2.0
            
            total_cost += (slippage + commission + adverse) * qty
            
            net_pnl += (pnl - total_cost)
        
        # Calculate metrics
        win_rate = sum(1 for t in trades if t['net'] > 0) / num_trades if num_trades else 0
        avg_win = sum(t['net'] for t in trades if t['net'] > 0) / win_rate if win_rate > 0 else 0
        avg_loss = sum(abs(t['net']) for t in trades if t['net'] < 0) / (num_trades - win_rate) if num_trades > win_rate else 0
        profit_factor = abs(avg_win / avg_loss) if avg_loss > 0 else float('inf')
        
        return {
            'name': scenario.name,
            'num_trades': num_trades,
            'gross_pnl': gross_pnl,
            'net_pnl': net_pnl,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'total_cost': total_cost
        }


class MonteCarloRobustness:
    """Monte Carlo simulation for robustness testing."""
    
    def __init__(
        self,
        base_scenario: Dict[str, Any],
        num_simulations: int = 1000,
        variance_multiplier: float = 1.0,
        drift_multiplier: float = 1.0
    ):
        """
        Initialize Monte Carlo robustness testing.
        
        Args:
            base_scenario: Base scenario dict with strategy config
            num_simulations: Number of Monte Carlo simulations
            variance_multiplier: Variance multiplier for noise
            drift_multiplier: Drift multiplier for trend
        """
        self.base_scenario = base_scenario
        self.num_simulations = num_simulations
        self.variance_multiplier = variance_multiplier
        self.drift_multiplier = drift_multiplier
        self.results: List[Dict[str, Any]] = []
    
    def run_simulation(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        Run Monte Carlo simulation on data.
        
        Args:
            data: DataFrame with OHLCV data
            
        Returns:
            List of simulation results
        """
        rng = np.random.default_rng()
        results = []
        
        for sim in range(self.num_simulations):
            # Generate noisy data
            noisy_data = self._apply_noise(data)
            
            # Run backtest on noisy data
            trades, metrics = self._run_backtest(noisy_data, self.base_scenario)
            
            results.append({
                'simulation': sim,
                'num_trades': len(trades),
                'net_pnl': metrics['net_pnl'],
                'win_rate': metrics['win_rate'],
                'profit_factor': metrics['profit_factor']
            })
        
        self.results = results
        return results
    
    def _apply_noise(self, data: pd.DataFrame) -> pd.DataFrame:
        """Apply Monte Carlo noise to data."""
        # Add random noise to prices
        noise = self.variance_multiplier * np.random.normal(0, 0.01, len(data))
        noisy_data = data.copy()
        
        # Apply noise to close price
        for idx in noisy_data.index:
            noisy_data.loc[idx, 'close'] = data.loc[idx, 'close'] * (1 + noise[idx])
        
        # Adjust other prices to maintain OHLC structure
        noisy_data['open'] = noisy_data['close'] * (1 - np.random.normal(0, 0.001, len(noisy_data)))
        noisy_data['high'] = noisy_data['close'] + np.abs(noisy_data['close'] - noisy_data['open']) * (1 + noise[idx] / 2)
        noisy_data['low'] = noisy_data['close'] - np.abs(noisy_data['close'] - noisy_data['open']) * (1 + noise[idx] / 2)
        
        return noisy_data
    
    def _run_backtest(self, data: pd.DataFrame, config: Dict[str, Any]) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Run backtest on data with simulation config.
        
        Args:
            data: DataFrame with OHLCV data
            config: Simulation config
            
        Returns:
            Tuple of (trades, metrics)
        """
        # Import backtest runner
        from .backtest import run_backtest
        from .strategy import generate_signals
        from .risk import approve
        from .indicators import add_indicators
        from .session_calendar import load_calendar_config
        
        # Run backtest
        trades, metrics = run_backtest(
            data,
            config,
            config,  # risk_cfg
            config  # exec_cfg
        )
        
        return trades, metrics
    
    def get_robustness_metrics(self) -> Dict[str, Any]:
        """
        Get robustness metrics across simulations.
        
        Returns:
            Dict with robustness metrics
        """
        if not self.results:
            return {}
        
        # Calculate metrics across simulations
        net_pnls = [r['net_pnl'] for r in self.results]
        win_rates = [r['win_rate'] for r in self.results]
        profit_factors = [r['profit_factor'] for r in self.results]
        
        return {
            'mean_net_pnl': np.mean(net_pnls),
            'std_net_pnl': np.std(net_pnls),
            'mean_win_rate': np.mean(win_rates),
            'std_win_rate': np.std(win_rates),
            'mean_profit_factor': np.mean(profit_factors),
            'std_profit_factor': np.std(profit_factors),
            'success_rate': sum(1 for r in self.results if r['net_pnl'] > 0) / len(self.results)
        }
