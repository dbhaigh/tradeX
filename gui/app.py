"""TradeX GUI - Streamlit Web Dashboard.

Modern web-based GUI for MNQ-ORB-VWAP strategy.
"""

from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import yaml

from mnq_orb.indicators import add_indicators
from mnq_orb.strategy import generate_signals, tm
from mnq_orb.risk import approve
from mnq_orb.config import load_config
from mnq_orb.backtest import run_backtest


def run_dashboard():
    """Run the Streamlit dashboard."""
    import streamlit as st
    
    # Configure page
    st.set_page_config(
        page_title="TradeX Dashboard - MNQ-ORB-VWAP",
        page_icon="📊",
        layout="wide"
    )
    
    # Initialize config
    config_path = Path("config")
    dashboard = TradeXDashboard(config_path)
    
    # Main content
    st.markdown("# 📊 MNQ-ORB-VWAP Trading Dashboard")
    
    # OHLCV chart
    df, cfg = dashboard._get_data()
    charts = dashboard.generate_indicators(df, cfg.copy())
    
    # Create chart
    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=charts.index,
        open=charts.open,
        high=charts.high,
        low=charts.low,
        close=charts.close,
        name='OHLC'
    ))
    fig.add_trace(go.Scatter(x=charts.index, y=charts.vwap, name='VWAP'))
    fig.add_trace(go.Scatter(x=charts.index, y=charts.atr, name='ATR'))
    fig.add_trace(go.Scatter(x=charts.index, y=charts.ema_fast, name='EMA(9)'))
    fig.add_trace(go.Scatter(x=charts.index, y=charts.ema_slow, name='EMA(20)'))
    fig.update_layout(height=600)
    st.plotly_chart(fig, use_container_width=True)
    
    # Generate signals
    signals = dashboard.generate_signals(charts, cfg.copy())
    
    # Display signals
    st.markdown("## 🚦 Trading Signals")
    fig2 = px.area(
        signals, x=signals.index, y=["signal"],
        color_discrete_sequence=['#7ee787', '#ff914b'],
        title='Trading Signals (Long=Green, Short=Red)'
    )
    fig2.update_layout(height=400)
    st.plotly_chart(fig2, use_container_width=True)
    
    # Statistics
    st.markdown("## 📊 Signal Statistics")
    signal_counts = signals['signal'].value_counts()
    for side, count in signal_counts.items():
        st.write(f"{side.upper()} signals: {count}")
    
    # Backtest button
    st.markdown("## ▶️ Run Backtest")
    if st.button("Run Backtest on Sample Data"):
        # Placeholder - actual backtest logic would go here
        st.info("Run backtest would execute here...")
    
    # Config management
    st.markdown("## ⚙️ Configuration Files")
    st.write("Strategy:", dashboard.config[0].get('ema_fast', 'N/A'))
    if 'daily_loss_limit_usd' in dashboard.config[1]:
        st.write("Daily Loss Limit:", dashboard.config[1]['daily_loss_limit_usd'])
    
    # File upload
    st.markdown("### 📁 Upload OHLCV CSV Data")
    uploaded_file = st.file_uploader("Choose OHLCV CSV", type=["csv"])
    if uploaded_file is not None:
        uploaded_df = pd.read_csv(uploaded_file)
        st.success("File uploaded!")


class TradeXDashboard:
    """Interactive trading dashboard for MNQ-ORB-VWAP strategy."""
    
    def __init__(self, config_path: str = "config"):
        """Initialize dashboard with configuration."""
        self.config = load_config(config_path)
        self.strat_cfg = self.config[0]
        self.risk_cfg = self.config[1]
        self.exec_cfg = self.config[2]
    
    def _get_data(self) -> Tuple[pd.DataFrame, dict]:
        """Load or generate sample data."""
        idx = pd.date_range(
            "2026-01-05 09:30",
            periods=200,
            freq="5min",
            tz="America/New_York"
        )
        df = pd.DataFrame({
            "open": 100 + idx / 5,
            "high": 100 + idx / 5 + 0.5,
            "low": 100 + idx / 5 - 0.5,
            "close": 100 + idx / 5 + 0.4,
            "volume": [15000] * 200,
            "atr": [10.0] * 200,
            "vwap": [100.0] * 200,
            "ema_fast": [100.0] * 200,
            "ema_slow": [99.5] * 200,
            "ema_slow_slope": [0.5] * 200,
            "volume_ratio": [1.0] * 200,
        }, index=idx)
        return df, self.strat_cfg.copy()
    
    def generate_indicators(self, df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
        """Add technical indicators to DataFrame."""
        cfg["ema_fast"] = cfg.get("ema_fast", 9)
        cfg["ema_slow"] = cfg.get("ema_slow", 20)
        cfg["atr_period"] = cfg.get("atr_period", 14)
        cfg["volume_lookback"] = cfg.get("volume_lookback", 20)
        cfg["ema_slope_lookback"] = cfg.get("ema_slope_lookback", 3)
        cfg["bar_minutes"] = cfg.get("bar_minutes", 5)
        return add_indicators(df, cfg.copy())
    
    def generate_signals(self, df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
        """Generate trading signals."""
        cfg["ema_fast"] = cfg.get("ema_fast", 9)
        cfg["ema_slow"] = cfg.get("ema_slow", 20)
        cfg["atr_period"] = cfg.get("atr_period", 14)
        cfg["volume_lookback"] = cfg.get("volume_lookback", 20)
        cfg["ema_slope_lookback"] = cfg.get("ema_slope_lookback", 3)
        cfg["bar_minutes"] = cfg.get("bar_minutes", 5)
        return generate_signals(df, cfg.copy())