"""
Aggregate Base Class for Event Sourcing

Aggregates represent entities that maintain consistency boundaries
and rebuild state from events.
"""

import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from abc import ABC, abstractmethod
from datetime import datetime, timezone

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class Event:
    """Base event for aggregates"""
    event_type: str
    aggregate_id: str
    aggregate_type: str
    data: Dict[str, Any]
    version: int = 1
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "event_type": self.event_type,
            "aggregate_id": self.aggregate_id,
            "aggregate_type": self.aggregate_type,
            "data": self.data,
            "version": self.version,
            "timestamp": self.timestamp.isoformat()
        }


class AggregateRoot(ABC):
    """
    Base class for aggregates.

    Aggregates:
    - Maintain their own state
    - Validate business rules
    - Generate domain events
    - Rebuild from event history
    """

    def __init__(self, aggregate_id: str, aggregate_type: str):
        self.id = aggregate_id
        self.type = aggregate_type
        self.version = 0
        self.uncommitted_events: List[Event] = []
        self.applied_events: List[Event] = []

    def apply_event(self, event: Event):
        """Apply event to aggregate state"""

        # Call handler method based on event type
        handler_name = f"_on_{event.event_type.lower()}"

        if hasattr(self, handler_name):
            handler = getattr(self, handler_name)
            handler(event)

            self.applied_events.append(event)
            self.version = event.version

            logger.debug(f"Applied event: {event.event_type} (v{self.version})")
        else:
            logger.warning(f"No handler for event: {event.event_type}")

    def record_event(self, event: Event):
        """Record a new event"""

        event.version = self.version + 1
        self.apply_event(event)
        self.uncommitted_events.append(event)

        logger.info(f"Event recorded: {event.event_type} (v{event.version})")

    def get_uncommitted_events(self) -> List[Event]:
        """Get events that haven't been saved yet"""
        return self.uncommitted_events.copy()

    def mark_events_as_committed(self):
        """Mark all uncommitted events as committed"""
        self.uncommitted_events.clear()

    def load_from_history(self, events: List[Event]):
        """Rebuild aggregate from event history"""

        logger.info(f"Loading aggregate from {len(events)} events")

        for event in events:
            self.apply_event(event)

        self.uncommitted_events.clear()

    def to_dict(self) -> Dict[str, Any]:
        """Convert aggregate to dictionary"""
        return {
            "id": self.id,
            "type": self.type,
            "version": self.version,
            "events": len(self.applied_events),
            "uncommitted": len(self.uncommitted_events)
        }

    @abstractmethod
    def get_state(self) -> Dict[str, Any]:
        """Get current state of aggregate"""
        pass
