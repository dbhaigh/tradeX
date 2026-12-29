"""
Persistent state management for NinjaTrader 8 execution.

Provides:
- Append-only event journal
- State reconciliation between restarts
- Signal and order tracking
- Risk decision logging
- Fill reconciliation
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd


@dataclass
class StateRecord:
    """State record for reconciliation."""
    timestamp: datetime
    event_type: str
    data: Dict[str, Any]
    checksum: str = ""


class StateManager:
    """Persistent state manager for NT8 strategy."""
    
    def __init__(
        self,
        state_file: str = "data/state_journal.json",
        state_snapshot_file: str = "data/state_snapshot.json"
    ):
        """
        Initialize state manager.
        
        Args:
            state_file: Path to state journal file
            state_snapshot_file: Path to state snapshot file
        """
        self.state_file = state_file
        self.state_snapshot_file = state_snapshot_file
        self._state_journal: List[Dict[str, Any]] = []
        self._last_state: Dict[str, Any] = {}
        self._load_state_journal()
    
    def _load_state_journal(self) -> None:
        """Load state journal from file."""
        import json
        try:
            with open(self.state_file, 'r') as f:
                self._state_journal = json.load(f)
        except FileNotFoundError:
            self._state_journal = []
    
    def _save_state_journal(self) -> None:
        """Save state journal to file."""
        import json
        with open(self.state_file, 'w') as f:
            json.dump(self._state_journal, f, indent=2, default=str)
    
    def _compute_checksum(self, state: Dict[str, Any]) -> str:
        """Compute checksum for state record."""
        import hashlib
        state_str = json.dumps(state, sort_keys=True)
        return hashlib.md5(state_str.encode()).hexdigest()
    
    def update_state(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update state and record in journal.
        
        Args:
            current_state: Current state dict
            
        Returns:
            Dict with reconciliation results
        """
        # Compute checksum
        checksum = self._compute_checksum(current_state)
        
        # Check for changes
        state_changed = False
        if self._last_state:
            if json.dumps(current_state, sort_keys=True) != json.dumps(self._last_state, sort_keys=True):
                state_changed = True
        
        # Record state change
        state_record = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "state_update",
            "data": current_state,
            "checksum": checksum,
            "changed": state_changed
        }
        
        self._state_journal.append(state_record)
        self._save_state_journal()
        
        # Save snapshot
        self._save_snapshot(current_state)
        
        self._last_state = current_state
        
        return {
            "state": current_state,
            "checksum": checksum,
            "state_changed": state_changed,
            "journal_size": len(self._state_journal)
        }
    
    def _save_snapshot(self, state: Dict[str, Any]) -> None:
        """Save state snapshot."""
        import json
        with open(self.state_snapshot_file, 'w') as f:
            json.dump(state, f, indent=2, default=str)
    
    def reconcile_state(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Reconcile current state with journal.
        
        Args:
            current_state: Current state dict
            
        Returns:
            Dict with reconciliation results
        """
        # Compute checksum
        current_checksum = self._compute_checksum(current_state)
        
        # Find last state in journal
        last_journal_state = None
        last_checksum = None
        for event in reversed(self._state_journal):
            if event["event_type"] == "state_update":
                last_journal_state = event["data"]
                last_checksum = event["checksum"]
                break
        
        # Compare states
        state_match = False
        if last_journal_state:
            state_match = json.dumps(current_state, sort_keys=True) == json.dumps(last_journal_state, sort_keys=True)
            # Also compare checksums
            checksum_match = current_checksum == last_checksum
        
        return {
            "current_checksum": current_checksum,
            "last_journal_checksum": last_checksum,
            "state_match": state_match,
            "checksum_match": checksum_match,
            "journal_size": len(self._state_journal)
        }
    
    def get_last_state(self) -> Optional[Dict[str, Any]]:
        """Get last recorded state."""
        for event in reversed(self._state_journal):
            if event["event_type"] == "state_update":
                return event["data"]
        return None
    
    def get_trades_history(self) -> List[Dict[str, Any]]:
        """
        Get trades history from journal.
        
        Returns:
            List of trade events
        """
        return [e for e in self._state_journal if e["event_type"] == "fill"]
    
    def get_risk_decisions(self) -> List[Dict[str, Any]]:
        """
        Get risk decisions from journal.
        
        Returns:
            List of risk decision events
        """
        return [e for e in self._state_journal if e["event_type"] == "risk_decision"]
    
    def get_signals_history(self) -> List[Dict[str, Any]]:
        """
        Get signals history from journal.
        
        Returns:
            List of signal events
        """
        return [e for e in self._state_journal if e["event_type"] == "signal"]
    
    def get_order_states(self) -> List[Dict[str, Any]]:
        """
        Get order states from journal.
        
        Returns:
            List of order state events
        """
        return [e for e in self._state_journal if e["event_type"] == "order_state"]
    
    def load_state_snapshot(self) -> None:
        """Load state from snapshot file."""
        import json
        try:
            with open(self.state_snapshot_file, 'r') as f:
                self._last_state = json.load(f)
        except FileNotFoundError:
            self._last_state = {}
