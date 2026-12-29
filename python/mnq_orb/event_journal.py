"""
Event journal for persistent state reconciliation.

Provides:
- Append-only event journal
- State reconciliation
- Trade history tracking
- Risk decision logging
- Order state tracking
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union

import pandas as pd


@dataclass
class JournalEvent:
    """Journal event structure."""
    timestamp: datetime
    event_type: str
    data: Dict[str, Any]


class EventJournal:
    """Persistent event journal for state reconciliation."""
    
    def __init__(self, journal_path: str = "data/event_journal.json"):
        """
        Initialize event journal.
        
        Args:
            journal_path: Path to journal file
        """
        self.journal_path = journal_path
        self._journal: List[Dict[str, Any]] = []
        self._load_journal()
    
    def _load_journal(self) -> None:
        """Load journal from file."""
        import json
        try:
            with open(self.journal_path, 'r') as f:
                self._journal = json.load(f)
        except FileNotFoundError:
            self._journal = []
    
    def _save_journal(self) -> None:
        """Save journal to file."""
        import json
        with open(self.journal_path, 'w') as f:
            json.dump(self._journal, f, indent=2, default=str)
    
    def append_event(
        self,
        event_type: str,
        timestamp: Union[datetime, pd.Timestamp],
        data: Dict[str, Any]
    ) -> None:
        """
        Append event to journal.
        
        Args:
            event_type: Event type (e.g., "signal", "order", "fill", "risk_decision")
            timestamp: Event timestamp
            data: Event data dict
        """
        event = {
            "timestamp": timestamp.isoformat() if isinstance(timestamp, pd.Timestamp) else timestamp.isoformat(),
            "event_type": event_type,
            "data": data
        }
        self._journal.append(event)
        self._save_journal()
    
    def get_events_by_type(self, event_type: str) -> List[Dict[str, Any]]:
        """
        Get events by type.
        
        Args:
            event_type: Event type to filter by
            
        Returns:
            List of events
        """
        return [e for e in self._journal if e["event_type"] == event_type]
    
    def get_trades_history(self) -> List[Dict[str, Any]]:
        """
        Get trades history from journal.
        
        Returns:
            List of trade events
        """
        return self.get_events_by_type("fill")
    
    def get_risk_decisions(self) -> List[Dict[str, Any]]:
        """
        Get risk decisions from journal.
        
        Returns:
            List of risk decision events
        """
        return self.get_events_by_type("risk_decision")
    
    def get_signals_history(self) -> List[Dict[str, Any]]:
        """
        Get signals history from journal.
        
        Returns:
            List of signal events
        """
        return self.get_events_by_type("signal")
    
    def get_order_states(self) -> List[Dict[str, Any]]:
        """
        Get order states from journal.
        
        Returns:
            List of order state events
        """
        return self.get_events_by_type("order_state")
    
    def reconcile_state(self, current_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Reconcile journal state with current state.
        
        Args:
            current_state: Current state dict
            
        Returns:
            Dict with reconciliation results
        """
        import json
        import hashlib
        
        # Generate hash of current state
        state_hash = hashlib.md5(
            json.dumps(current_state, sort_keys=True).encode()
        ).hexdigest()
        
        # Find last state in journal
        last_journal_state = None
        for event in reversed(self._journal):
            if event["event_type"] in ["state_update", "reconcile_complete"]:
                last_journal_state = event["data"].get("state")
                break
        
        # Compare states
        state_match = False
        if last_journal_state:
            state_match = json.dumps(current_state, sort_keys=True) == json.dumps(last_journal_state, sort_keys=True)
        
        return {
            "state_hash": state_hash,
            "last_journal_state": last_journal_state,
            "state_match": state_match,
            "journal_size": len(self._journal)
        }
