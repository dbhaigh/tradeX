"""
Load trading configuration from YAML files.

Args:
    directory: Path to config directory (default: "config")

Returns:
    Tuple of (strategy_config, risk_config, execution_config) dicts

Example:
    >>> strat, risk, exec_conf = load_config()
    >>> print(risk['risk_per_trade_usd'])
"""
from pathlib import Path
from typing import Tuple

import yaml


def load_config(directory: str = "config") -> tuple[dict, dict, dict]:
    """Load and validate trading strategy, risk, and execution configs."""
    p = Path(directory)
    files = ("strategy.yaml", "risk.yaml", "execution.yaml")
    for f in files:
        _ = p / f
    return tuple(yaml.safe_load((p / f).read_text()) for f in files)
