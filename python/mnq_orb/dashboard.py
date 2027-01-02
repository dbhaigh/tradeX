"""
Streamlit dashboard for MNQ strategy visualization.

Provides:
- Live signal visualization
- Risk state monitoring
- Backtest results visualization
- Equity curve display
- Drawdown tracking
- Trade distribution charts
- Regime analysis charts
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union

import json
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from .backtest import run_backtest
from .config import load_config
from .indicators import add_indicators
from plotly.subplots import make_subplots


@dataclass
class DashboardConfig:
    """Dashboard configuration."""
    refresh_interval: int = 60  # seconds
    theme: str = "dark"
    auto_refresh: bool = True
    show_trading_signals: bool = True
    show_risk_metrics: bool = True
    show_backtest_results: bool = True
    show_equity_curve: bool = True
    show_drawdown: bool = True
    show_trade_distribution: bool = True
    show_regime_analysis: bool = True


class StreamlitDashboard:
    """Streamlit dashboard for MNQ strategy."""
    
    def __init__(
        self,
        config: DashboardConfig = None,
        session_state_file: str = "data/dashboard_state.json",
        data_file: str = "data/mnq_5m_synthetic.csv"
    ):
        """
        Initialize dashboard.
        
        Args:
            config: Dashboard configuration
            session_state_file: Path to session state file
            data_file: Path to data file
        """
        self.config = config or DashboardConfig()
        self.session_state_file = session_state_file
        self.data_file = data_file
        self._st = st
        self._state: Dict[str, Any] = {}
        self._data: pd.DataFrame = None
    
    def load_state(self) -> None:
        """Load dashboard state."""
        import json
        try:
            with open(self.session_state_file, 'r') as f:
                self._state = json.load(f)
        except FileNotFoundError:
            self._state = {}
    
    def save_state(self) -> None:
        """Save dashboard state."""
        import json
        with open(self.session_state_file, 'w') as f:
            json.dump(self._state, f, indent=2, default=str)
    
    def setup_streamlit(self) -> None:
        """Setup Streamlit app."""
        # Set page config
        self._st.page_config.page_title = "MNQ Strategy Dashboard"
        self._st.page_config.page_icon = ":chart_with_up_down_trend:"
        self._st.page_config.layout.width = "100%"
        self._st.page_config.layout.initial_sidebar = True
        
        # Set theme
        if self.config.theme == "dark":
            self._st.set_option('plotly.style', 'dark')
        else:
            self._st.set_option('plotly.style', 'default')
        
        # Set refresh interval
        if self.config.auto_refresh:
            self._st.set_option('client.autoRefresh', True)
            self._st.set_option('client.autoRefreshInterval', self.config.refresh_interval)
    
    def load_data(self, data_path: str = None) -> pd.DataFrame:
        """
        Load data.
        
        Args:
            data_path: Optional data file path
            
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
    
    def get_live_signals(self) -> Dict[str, Any]:
        """
        Get live signals.
        
        Returns:
            Dict with live signals
        """
        signals = {
            "current_signal": "",
            "signal_strength": 0,
            "last_signal": None,
            "signal_count": 0
        }
        
        if self._state.get("signals"):
            signals["last_signal"] = self._state["signals"].get("last_signal")
            signals["signal_count"] = len(self._state["signals"])
        
        return signals
    
    def get_risk_metrics(self) -> Dict[str, Any]:
        """
        Get risk metrics.
        
        Returns:
            Dict with risk metrics
        """
        risk_metrics = {
            "equity": self._state.get("equity", 100000.0),
            "net_pnl": self._state.get("net_pnl", 0.0),
            "daily_pnl": self._state.get("daily_pnl", 0.0),
            "max_drawdown": self._state.get("max_drawdown", 0.0),
            "open_position": self._state.get("open_position", None),
            "margin_used": self._state.get("margin_used", 0.0),
            "margin_free": self._state.get("margin_free", 0.0)
        }
        
        return risk_metrics
    
    def get_backtest_results(self) -> Dict[str, Any]:
        """
        Get backtest results.
        
        Returns:
            Dict with backtest results
        """
        results = {
            "num_trades": self._state.get("num_trades", 0),
            "winning_trades": self._state.get("winning_trades", 0),
            "losing_trades": self._state.get("losing_trades", 0),
            "win_rate": self._state.get("win_rate", 0.0),
            "profit_factor": self._state.get("profit_factor", 0.0),
            "avg_win": self._state.get("avg_win", 0.0),
            "avg_loss": self._state.get("avg_loss", 0.0),
            "total_pnl": self._state.get("total_pnl", 0.0),
            "net_pnl": self._state.get("net_pnl", 0.0),
            "sharpe_ratio": self._state.get("sharpe_ratio", 0.0),
            "max_drawdown": self._state.get("max_drawdown", 0.0)
        }
        
        return results
    
    def display_dashboard(self) -> None:
        """Display dashboard."""
        # Header
        self._st.header("MNQ Strategy Dashboard")
        
        # Sidebar
        sidebar = self._st.sidebar
        
        # Dashboard options
        show_signals = sidebar.checkbox("Show Live Signals", value=self.config.show_trading_signals)
        show_risk = sidebar.checkbox("Show Risk Metrics", value=self.config.show_risk_metrics)
        show_backtest = sidebar.checkbox("Show Backtest Results", value=self.config.show_backtest_results)
        show_equity = sidebar.checkbox("Show Equity Curve", value=self.config.show_equity_curve)
        show_drawdown = sidebar.checkbox("Show Drawdown", value=self.config.show_drawdown)
        show_trades = sidebar.checkbox("Show Trade Distribution", value=self.config.show_trade_distribution)
        show_regime = sidebar.checkbox("Show Regime Analysis", value=self.config.show_regime_analysis)
        
        # Live Signals
        if show_signals:
            self._st.subheader("Live Signals")
            signals = self.get_live_signals()
            
            if signals["current_signal"]:
                self._st.write(f"**Current Signal:** {signals['current_signal']}")
                self._st.write(f"**Signal Strength:** {signals['signal_strength']}/10")
                self._st.write(f"**Last Signal:** {signals['last_signal']}")
                self._st.write(f"**Total Signals:** {signals['signal_count']}")
            else:
                self._st.warning("No active signal")
        
        # Risk Metrics
        if show_risk:
            self._st.subheader("Risk Metrics")
            risk_metrics = self.get_risk_metrics()
            
            self._st.write(f"**Equity:** ${risk_metrics['equity']:,.2f}")
            self._st.write(f"**Net P&L:** ${risk_metrics['net_pnl']:,.2f}")
            self._st.write(f"**Daily P&L:** ${risk_metrics['daily_pnl']:,.2f}")
            self._st.write(f"**Max Drawdown:** {risk_metrics['max_drawdown']:.2%}")
            
            if risk_metrics['open_position']:
                self._st.write(f"**Open Position:** {risk_metrics['open_position']}")
            self._st.write(f"**Margin Used:** ${risk_metrics['margin_used']:,.2f}")
            self._st.write(f"**Margin Free:** ${risk_metrics['margin_free']:,.2f}")
        
        # Backtest Results
        if show_backtest:
            self._st.subheader("Backtest Results")
            backtest_results = self.get_backtest_results()
            
            # Trade count
            self._st.write(f"**Total Trades:** {backtest_results['num_trades']}")
            self._st.write(f"**Winning Trades:** {backtest_results['winning_trades']}")
            self._st.write(f"**Losing Trades:** {backtest_results['losing_trades']}")
            self._st.write(f"**Win Rate:** {backtest_results['win_rate']:.2%}")
            self._st.write(f"**Profit Factor:** {backtest_results['profit_factor']:.2f}")
            self._st.write(f"**Avg Win:** ${backtest_results['avg_win']:,.2f}")
            self._st.write(f"**Avg Loss:** ${backtest_results['avg_loss']:,.2f}")
            self._st.write(f"**Total P&L:** ${backtest_results['total_pnl']:,.2f}")
            self._st.write(f"**Sharpe Ratio:** {backtest_results['sharpe_ratio']:.2f}")
        
        # Equity Curve
        if show_equity:
            self._st.subheader("Equity Curve")
            self._st.markdown("---")
            
            # Generate equity curve (replace with actual backtest results)
            equity_curve = pd.Series(np.random.normal(100000, 5000, 500), index=pd.date_range(start="2026-01-05", periods=500, freq="5min"))
            
            fig = go.Figure(go.Scatter(
                x=equity_curve.index,
                y=equity_curve.values,
                mode='lines',
                name='Equity'
            ))
            
            self._st.plotly_chart(fig, use_container_width=True)
        
        # Drawdown
        if show_drawdown:
            self._st.subheader("Drawdown")
            self._st.markdown("---")
            
            # Generate drawdown data (replace with actual backtest results)
            drawdown_data = pd.DataFrame({
                'drawdown': np.random.normal(-0.02, 0.01, 500)
            }, index=pd.date_range(start="2026-01-05", periods=500, freq="5min"))
            
            fig = go.Figure(go.Scatter(
                x=drawdown_data.index,
                y=drawdown_data['drawdown'],
                mode='lines',
                name='Drawdown'
            ))
            
            self._st.plotly_chart(fig, use_container_width=True)
        
        # Trade Distribution
        if show_trades:
            self._st.subheader("Trade Distribution")
            self._st.markdown("---")
            
            # Generate trade distribution data (replace with actual backtest results)
            trade_data = pd.DataFrame({
                'winning_trades': np.random.normal(0, 50, 100),
                'losing_trades': np.random.normal(0, 30, 100)
            }, index=pd.date_range(start="2026-01-05", periods=100, freq="5min"))
            
            fig = go.Figure(go.Bar(
                x=trade_data.index,
                y=trade_data['winning_trades'],
                name='Winning Trades',
                marker_color='green'
            ))
            
            fig.add_trace(go.Bar(
                x=trade_data.index,
                y=trade_data['losing_trades'],
                name='Losing Trades',
                marker_color='red'
            ))
            
            self._st.plotly_chart(fig, use_container_width=True)
        
        # Regime Analysis
        if show_regime:
            self._st.subheader("Regime Analysis")
            self._st.markdown("---")
            
            # Generate regime data (replace with actual analysis)
            regime_data = pd.DataFrame({
                'regime': np.random.choice(['trending', 'volatile', 'stable'], 500),
                'volatility': np.random.normal(0.02, 0.01, 500)
            }, index=pd.date_range(start="2026-01-05", periods=500, freq="5min"))
            
            fig = px.scatter(
                regime_data,
                x=regime_data.index,
                y=regime_data['volatility'],
                color=regime_data['regime'],
                color_discrete_map={
                    'trending': 'blue',
                    'volatile': 'red',
                    'stable': 'green'
                },
                title='Regime Analysis',
                labels={'x': 'Time', 'y': 'Volatility'}
            )
            
            self._st.plotly_chart(fig, use_container_width=True)
        
        # Footer
        self._st.markdown("---")
        self._st.write(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self._st.write("MNQ ORB-VWAP Strategy Dashboard v1.0.0")
    
    def run(self, enable_server: bool = True, server_address: str = "0.0.0.0", port: int = 8080) -> None:
        """
        Run dashboard.
        
        Args:
            enable_server: Enable web server
            server_address: Server address
            port: Server port
        """
        # Load data
        self.load_data()
        
        # Setup Streamlit
        self.setup_streamlit()
        
        # Load state
        self.load_state()
        
        # Run backtest with actual data and store results
        self._backtest_trades, self._backtest_metrics = self._run_backtest()
        
        # Display dashboard
        self.display_dashboard()
        
        # Save state
        self.save_state()
        
        # Run server
        if enable_server:
            self._st.run()
