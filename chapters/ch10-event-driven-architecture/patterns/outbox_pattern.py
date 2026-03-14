"""
Transactional Outbox Pattern

This pattern ensures reliable event publishing by storing events in the
same transaction as the business data. A separate process publishes
events from the outbox to message brokers.
"""

import json
import logging
from typing import List, Optional
from datetime import datetime, timezone
import sqlite3

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OutboxEvent:
    """Event stored in outbox table"""

    def __init__(
        self,
        event_id: str,
        event_type: str,
        payload: dict,
        topic: str = None,
        aggregate_id: str = None
    ):
        self.event_id = event_id
        self.event_type = event_type
        self.payload = payload
        self.topic = topic or event_type.replace(".", "-")
        self.aggregate_id = aggregate_id or "default"
        self.created_at = datetime.now(timezone.utc)
        self.published = False
        self.published_at: Optional[datetime] = None


class OutboxPattern:
    """Implementation of transactional outbox pattern"""

    def __init__(self, db_path: str = "outbox.db"):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Initialize database with outbox table"""
        with sqlite3.connect(self.db_path) as conn:
            # Outbox table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS outbox (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT UNIQUE NOT NULL,
                    event_type TEXT NOT NULL,
                    aggregate_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    published BOOLEAN DEFAULT 0,
                    created_at TEXT NOT NULL,
                    published_at TEXT,
                    INDEX idx_published (published),
                    INDEX idx_event_type (event_type),
                    INDEX idx_created_at (created_at)
                )
            """)

            # Business data table (example)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    name TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

            conn.commit()

        logger.info(f"Outbox database initialized: {self.db_path}")

    def create_user_and_emit_event(
        self,
        email: str,
        name: str,
        event_id: str
    ) -> bool:
        """
        Create user and emit event in a single transaction.

        This demonstrates the outbox pattern where business data
        and events are written in the same transaction.
        """

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Insert user (business data)
                cursor.execute("""
                    INSERT INTO users (email, name, created_at)
                    VALUES (?, ?, ?)
                """, (email, name, datetime.now(timezone.utc).isoformat()))

                # Insert outbox event
                event_payload = {
                    "email": email,
                    "name": name

                }

                cursor.execute("""
                    INSERT INTO outbox (event_id, event_type, aggregate_id, payload, topic, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    event_id,
                    "user.created",
                    email,
                    json.dumps(event_payload),
                    "user-created",
                    datetime.now(timezone.utc).isoformat()
                ))

                conn.commit()

                logger.info(f"User and event created in single transaction: {email}")
                return True

        except Exception as e:
            logger.error(f"Transaction failed: {e}")
            return False

    def get_unpublished_events(self, limit: int = 100) -> List[dict]:
        """Get unpublished events from outbox"""

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT * FROM outbox
                WHERE published = 0
                ORDER BY created_at ASC
                LIMIT ?
            """, (limit,)).fetchall()

            return [dict(row) for row in rows]

    def mark_event_published(self, event_id: str) -> bool:
        """Mark event as published"""

        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE outbox
                    SET published = 1, published_at = ?
                    WHERE event_id = ?
                """, (datetime.now(timezone.utc).isoformat(), event_id))

                conn.commit()

                logger.info(f"Event marked as published: {event_id}")
                return True

        except Exception as e:
            logger.error(f"Failed to update event: {e}")
            return False

    def mark_events_published(self, event_ids: List[str]) -> bool:
        """Mark multiple events as published"""

        try:
            with sqlite3.connect(self.db_path) as conn:
                now = datetime.now(timezone.utc).isoformat()

                for event_id in event_ids:
                    conn.execute("""
                        UPDATE outbox
                        SET published = 1, published_at = ?
                        WHERE event_id = ?
                    """, (now, event_id))

                conn.commit()

                logger.info(f"Marked {len(event_ids)} events as published")
                return True

        except Exception as e:
            logger.error(f"Failed to update events: {e}")
            return False

    def publish_pending_events(self, publisher_fn) -> int:
        """
        Publish pending events to message broker.

        The publisher_fn should accept (event_dict) and return True if successful.
        """

        events = self.get_unpublished_events()

        if not events:
            logger.info("No pending events to publish")
            return 0

        published_count = 0

        for event in events:
            try:
                # Call publisher function
                if publisher_fn(event):
                    self.mark_event_published(event["event_id"])
                    published_count += 1
                else:
                    logger.warning(f"Failed to publish event: {event['event_id']}")

            except Exception as e:
                logger.error(f"Error publishing event {event['event_id']}: {e}")

        logger.info(f"Published {published_count}/{len(events)} events")
        return published_count

    def get_stats(self) -> dict:
        """Get outbox statistics"""

        with sqlite3.connect(self.db_path) as conn:
            total = conn.execute(
                "SELECT COUNT(*) FROM outbox"
            ).fetchone()[0]

            published = conn.execute(
                "SELECT COUNT(*) FROM outbox WHERE published = 1"
            ).fetchone()[0]

            pending = total - published

            return {
                "total_events": total,
                "published_events": published,
                "pending_events": pending
            }


# Demo publisher function
def demo_publisher(event: dict) -> bool:
    """Mock publisher for demo"""
    print(f"  Publishing: {event['event_type']} to {event['topic']}")
    return True


# Demo and testing
if __name__ == "__main__":
    print("=== Transactional Outbox Pattern Demo ===\n")

    outbox = OutboxPattern(":memory:")

    # Create users and emit events (transactional)
    print("Creating users and emitting events in transactions:\n")

    outbox.create_user_and_emit_event("john@example.com", "John Doe", "evt-001")
    outbox.create_user_and_emit_event("jane@example.com", "Jane Smith", "evt-002")
    outbox.create_user_and_emit_event("bob@example.com", "Bob Johnson", "evt-003")

    # Check pending events
    print("\n=== Publishing Pending Events ===\n")

    stats = outbox.get_stats()
    print(f"Pending events: {stats['pending_events']}\n")

    # Publish events
    published = outbox.publish_pending_events(demo_publisher)

    # Check final stats
    print("\n=== Final Statistics ===")
    stats = outbox.get_stats()
    print(f"Total events: {stats['total_events']}")
    print(f"Published: {stats['published_events']}")
    print(f"Pending: {stats['pending_events']}")
