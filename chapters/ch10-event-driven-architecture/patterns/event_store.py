"""
Event Store Implementation

This module implements an event store that persists all domain events.
It provides the foundation for event sourcing and audit trails.
"""

import json
import logging
from typing import List, Optional
from datetime import datetime, timezone
from dataclasses import dataclass, asdict
import sqlite3

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class StoredEvent:
    """Represents a stored event"""
    event_id: str
    event_type: str
    aggregate_id: str
    aggregate_type: str
    data: dict
    metadata: dict
    version: int
    timestamp: datetime
    sequence: int = None

    def to_dict(self) -> dict:
        """Convert to dictionary"""
        result = asdict(self)
        result['timestamp'] = self.timestamp.isoformat()
        return result


class EventStore:
    """Persistent event store using SQLite"""

    def __init__(self, db_path: str = "events.db"):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT UNIQUE NOT NULL,
                    event_type TEXT NOT NULL,
                    aggregate_id TEXT NOT NULL,
                    aggregate_type TEXT NOT NULL,
                    data TEXT NOT NULL,
                    metadata TEXT,
                    version INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_aggregate (aggregate_id),
                    INDEX idx_event_type (event_type),
                    INDEX idx_timestamp (timestamp)
                )
            """)
            conn.commit()

        logger.info(f"Event store initialized: {self.db_path}")

    def append(self, event: StoredEvent) -> int:
        """Append event to store"""

        data_json = json.dumps(event.data)
        metadata_json = json.dumps(event.metadata) if event.metadata else None

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    INSERT INTO events
                    (event_id, event_type, aggregate_id, aggregate_type, data, metadata, version, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    event.event_id,
                    event.event_type,
                    event.aggregate_id,
                    event.aggregate_type,
                    data_json,
                    metadata_json,
                    event.version,
                    event.timestamp.isoformat()
                ))

                conn.commit()

                logger.info(
                    f"Event stored: {event.event_type} "
                    f"({event.aggregate_id} v{event.version})"
                )

                return cursor.lastrowid

        except sqlite3.IntegrityError as e:
            logger.error(f"Event already exists: {e}")
            raise

    def get_events_for_aggregate(
        self,
        aggregate_id: str,
        from_version: int = 0
    ) -> List[StoredEvent]:
        """Get all events for an aggregate"""

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT * FROM events
                WHERE aggregate_id = ? AND version > ?
                ORDER BY version ASC
            """, (aggregate_id, from_version)).fetchall()

            return [self._row_to_event(row) for row in rows]

    def get_events_by_type(self, event_type: str) -> List[StoredEvent]:
        """Get all events of a specific type"""

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT * FROM events
                WHERE event_type = ?
                ORDER BY timestamp ASC
            """, (event_type,)).fetchall()

            return [self._row_to_event(row) for row in rows]

    def get_all_events(self) -> List[StoredEvent]:
        """Get all events"""

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT * FROM events
                ORDER BY sequence ASC
            """).fetchall()

            return [self._row_to_event(row) for row in rows]

    def get_events_after(self, sequence: int) -> List[StoredEvent]:
        """Get events after a specific sequence"""

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT * FROM events
                WHERE sequence > ?
                ORDER BY sequence ASC
            """, (sequence,)).fetchall()

            return [self._row_to_event(row) for row in rows]

    def get_aggregate_version(self, aggregate_id: str) -> int:
        """Get current version of an aggregate"""

        with sqlite3.connect(self.db_path) as conn:
            result = conn.execute("""
                SELECT MAX(version) FROM events
                WHERE aggregate_id = ?
            """, (aggregate_id,)).fetchone()

            return result[0] if result[0] else 0

    def _row_to_event(self, row: sqlite3.Row) -> StoredEvent:
        """Convert database row to event"""

        return StoredEvent(
            event_id=row['event_id'],
            event_type=row['event_type'],
            aggregate_id=row['aggregate_id'],
            aggregate_type=row['aggregate_type'],
            data=json.loads(row['data']),
            metadata=json.loads(row['metadata']) if row['metadata'] else {},
            version=row['version'],
            timestamp=datetime.fromisoformat(row['timestamp']),
            sequence=row['sequence']
        )

    def get_stats(self) -> dict:
        """Get event store statistics"""

        with sqlite3.connect(self.db_path) as conn:
            total_events = conn.execute(
                "SELECT COUNT(*) FROM events"
            ).fetchone()[0]

            event_types = conn.execute("""
                SELECT event_type, COUNT(*) as count
                FROM events
                GROUP BY event_type
            """).fetchall()

            return {
                "total_events": total_events,
                "event_types": {row[0]: row[1] for row in event_types}
            }


# Demo and testing
if __name__ == "__main__":
    print("=== Event Store Demo ===\n")

    store = EventStore(":memory:")  # Use in-memory DB for demo

    # Create and store events
    now = datetime.now(timezone.utc)

    events = [
        StoredEvent(
            event_id="evt-001",
            event_type="user.created",
            aggregate_id="user-123",
            aggregate_type="User",
            data={"email": "john@example.com", "name": "John Doe"},
            metadata={"source": "api", "ip": "192.168.1.1"},
            version=1,
            timestamp=now
        ),
        StoredEvent(
            event_id="evt-002",
            event_type="user.updated",
            aggregate_id="user-123",
            aggregate_type="User",
            data={"name": "John Smith"},
            metadata={"source": "api"},
            version=2,
            timestamp=now
        ),
        StoredEvent(
            event_id="evt-003",
            event_type="product.created",
            aggregate_id="product-456",
            aggregate_type="Product",
            data={"sku": "LAPTOP-001", "name": "Gaming Laptop", "price": 1299.99},
            metadata={"source": "admin"},
            version=1,
            timestamp=now
        )
    ]

    print("Storing events...\n")
    for event in events:
        store.append(event)

    # Retrieve events
    print("\n=== Retrieving Events ===\n")

    print("Events for user-123:")
    user_events = store.get_events_for_aggregate("user-123")
    for event in user_events:
        print(f"  - {event.event_type} (v{event.version})")

    print("\nAll user.created events:")
    created_events = store.get_events_by_type("user.created")
    for event in created_events:
        print(f"  - {event.aggregate_id}: {event.data}")

    print("\n=== Store Statistics ===")
    stats = store.get_stats()
    print(f"Total events: {stats['total_events']}")
    print(f"Event types: {stats['event_types']}")
