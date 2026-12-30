"""
Observability module for MNQ strategy.

Provides:
- Structured logging
- Metrics collection
- Kill-switch API
- Health checks
- Monitoring integration
"""
from abc import ABC
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union

import json
import logging
from logging.handlers import RotatingFileHandler
from typing import Optional


@dataclass
class Metric:
    """Metric structure."""
    name: str
    value: float
    timestamp: datetime
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class HealthCheck:
    """Health check result."""
    status: str  # "healthy", "degraded", "unhealthy"
    message: str
    timestamp: datetime


class StructuredLogger:
    """Structured logger with file and metrics support."""
    
    def __init__(
        self,
        log_file: str = "logs/strategy.log",
        max_bytes: int = 10 * 1024 * 1024,  # 10MB
        backup_count: int = 5,
        level: str = "INFO"
    ):
        """
        Initialize structured logger.
        
        Args:
            log_file: Log file path
            max_bytes: Maximum log file size in bytes
            backup_count: Number of backup files to keep
            level: Log level
        """
        self.log_file = log_file
        self.max_bytes = max_bytes
        self.backup_count = backup_count
        self.level = level
        self._logger: Optional[logging.Logger] = None
        self._metrics: List[Metric] = []
        self._max_metrics = 10000
    
    def setup(self) -> None:
        """Setup logging infrastructure."""
        import os
        import sys
        
        # Create logs directory
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
        
        # Configure logger
        self._logger = logging.getLogger("mnq_strategy")
        self._logger.setLevel(getattr(logging, self.level.upper()))
        
        # File handler with rotation
        file_handler = RotatingFileHandler(
            self.log_file,
            maxBytes=self.max_bytes,
            backupCount=self.backup_count
        )
        file_handler.setLevel(getattr(logging, self.level.upper()))
        
        # Format
        formatter = logging.Formatter(
            '[%(asctime)s] %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        
        self._logger.addHandler(file_handler)
    
    def log(self, level: str, message: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Log a message.
        
        Args:
            level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            message: Log message
            metadata: Optional metadata dict
        """
        if self._logger is None:
            self.setup()
        
        self._logger.log(
            getattr(logging, level.upper()),
            message,
            extra={"metadata": metadata or {}}
        )
    
    def log_structured(
        self,
        level: str,
        message: str,
        metadata: Dict[str, Any]
    ) -> None:
        """
        Log structured message.
        
        Args:
            level: Log level
            message: Log message
            metadata: Metadata dict
        """
        if self._logger is None:
            self.setup()
        
        self._logger.log(
            getattr(logging, level.upper()),
            f"{message} | {json.dumps(metadata)}",
            extra={"metadata": metadata}
        )
    
    def record_metric(self, name: str, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """
        Record a metric.
        
        Args:
            name: Metric name
            value: Metric value
            labels: Optional labels dict
        """
        metric = Metric(
            name=name,
            value=value,
            timestamp=datetime.now(),
            labels=labels or {}
        )
        self._metrics.append(metric)
        
        # Keep only last 10000 metrics
        if len(self._metrics) > self._max_metrics:
            self._metrics = self._metrics[-self._max_metrics:]
    
    def get_metrics(self) -> List[Dict[str, Any]]:
        """
        Get metrics.
        
        Returns:
            List of metric dicts
        """
        return [
            {
                "name": m.name,
                "value": m.value,
                "timestamp": m.timestamp.isoformat(),
                "labels": m.labels
            }
            for m in self._metrics
        ]
    
    def get_last_n_metrics(self, n: int = 100) -> List[Dict[str, Any]]:
        """
        Get last N metrics.
        
        Args:
            n: Number of metrics to return
            
        Returns:
            List of metric dicts
        """
        return self.get_metrics()[-n:]
    
    def close(self) -> None:
        """Close logger resources."""
        if self._logger:
            self._logger.handlers.clear()
            self._logger = None


class KillSwitch:
    """Kill switch for strategy execution."""
    
    def __init__(
        self,
        api_url: str = "http://localhost:8080/api/kill-switch",
        api_secret: str = "your-secret-key-here"
    ):
        """
        Initialize kill switch.
        
        Args:
            api_url: API URL for kill switch
            api_secret: API secret key
        """
        self.api_url = api_url
        self.api_secret = api_secret
        self._is_enabled: bool = True
        self._last_check: Optional[datetime] = None
    
    def is_enabled(self) -> bool:
        """
        Check if kill switch is enabled.
        
        Returns:
            True if enabled
        """
        return self._is_enabled
    
    def enable(self) -> None:
        """Enable kill switch."""
        self._is_enabled = True
        self._last_check = datetime.now()
    
    def disable(self) -> None:
        """Disable kill switch."""
        self._is_enabled = False
        self._last_check = datetime.now()
    
    def check_status(self) -> Dict[str, Any]:
        """
        Check kill switch status.
        
        Returns:
            Status dict
        """
        return {
            "enabled": self._is_enabled,
            "last_check": self._last_check.isoformat() if self._last_check else None
        }
    
    def send_heartbeat(self) -> bool:
        """
        Send heartbeat to kill switch API.
        
        Returns:
            True if heartbeat sent successfully
        """
        import requests
        
        try:
            response = requests.post(
                self.api_url,
                json={"status": "healthy"},
                headers={"Authorization": f"Bearer {self.api_secret}"},
                timeout=5
            )
            return response.status_code == 200
        except Exception as e:
            print(f"Failed to send heartbeat: {e}")
            return False
    
    def send_heartbeat_interval(self, interval: int = 60) -> None:
        """
        Schedule periodic heartbeat.
        
        Args:
            interval: Heartbeat interval in seconds
        """
        import threading
        import time
        
        def heartbeat_loop():
            while self._is_enabled:
                time.sleep(interval)
                self.send_heartbeat()
        
        # Start heartbeat thread
        threading.Thread(target=heartbeat_loop, daemon=True).start()


class HealthChecker:
    """Health checker for strategy."""
    
    def __init__(
        self,
        strategy_running: bool = True,
        data_fresh: bool = True,
        risk_enabled: bool = True,
        kill_switch_enabled: bool = True
    ):
        """
        Initialize health checker.
        
        Args:
            strategy_running: Is strategy running
            data_fresh: Is data fresh
            risk_enabled: Is risk enabled
            kill_switch_enabled: Is kill switch enabled
        """
        self.strategy_running = strategy_running
        self.data_fresh = data_fresh
        self.risk_enabled = risk_enabled
        self.kill_switch_enabled = kill_switch_enabled
    
    def check(self) -> HealthCheck:
        """
        Perform health check.
        
        Returns:
            HealthCheck result
        """
        # Check strategy running
        if not self.strategy_running:
            return HealthCheck(
                status="unhealthy",
                message="Strategy is not running",
                timestamp=datetime.now()
            )
        
        # Check data freshness
        if not self.data_fresh:
            return HealthCheck(
                status="degraded",
                message="Data is not fresh",
                timestamp=datetime.now()
            )
        
        # Check risk enabled
        if not self.risk_enabled:
            return HealthCheck(
                status="degraded",
                message="Risk controls are disabled",
                timestamp=datetime.now()
            )
        
        # Check kill switch
        if self.kill_switch_enabled:
            return HealthCheck(
                status="healthy",
                message="All systems operational",
                timestamp=datetime.now()
            )
        
        return HealthCheck(
            status="healthy",
            message="All systems operational",
            timestamp=datetime.now()
        )
