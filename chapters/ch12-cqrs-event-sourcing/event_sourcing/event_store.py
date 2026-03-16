"""
Event Store - Persistent Storage for Events

This module provides a PostgreSQL-backed event store for persisting
all domain events.
"""

import json
import logging
from typing import List, Optional
from datetime import datetime, timezone
import sqlite3

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EventStore:
    """Persistent event store using SQLite"""

    def __init__(self, db_path: str = "event_store.db"):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Initialize event store schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    aggregate_id TEXT NOT NULL,
                    aggregate_type TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    data TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(aggregate_id, version),
                    INDEX idx_aggregate_id (aggregate_id),
                    INDEX idx_event_type (event_type),
                    INDEX idx_timestamp (timestamp)
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS snapshots (
                    snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    aggregate_id TEXT UNIQUE NOT NULL,
                    aggregate_type TEXT NOT NULL,
                    state TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            conn.commit()

        logger.info(f"Event store initialized: {self.db_path}")

    def append_event(
        self,
        aggregate_id: str,
        aggregate_type: str,
        event_type: str,
        data: dict,
        version: int
    ) -> int:
        """Append event to store"""

        data_json = json.dumps(data)
        timestamp = datetime.now(timezone.utc).isoformat()

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    INSERT INTO events
                    (aggregate_id, aggregate_type, event_type, data, version, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (aggregate_id, aggregate_type, event_type, data_json, version, timestamp))

                conn.commit()
                logger.info(f"Event stored: {event_type} ({aggregate_id} v{version})")

                return cursor.lastrowid

        except sqlite3.IntegrityError as e:
            logger.error(f"Event already exists: {e}")
            raise

    def get_events(self, aggregate_id: str, from_version: int = 0) -> List[dict]:
        """Get all events for an aggregate"""

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT * FROM events
                WHERE aggregate_id = ? AND version > ?
                ORDER BY version ASC
            """, (aggregate_id, from_version)).fetchall()

            return [self._row_to_dict(row) for row in rows]

    def get_events_by_type(self, event_type: str) -> List[dict]:
        """Get events by type"""

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT * FROM events
                WHERE event_type = ?
                ORDER BY timestamp ASC
            """, (event_type,)).fetchall()

            return [self._row_to_dict(row) for row in rows]

    def save_snapshot(self, aggregate_id: str, aggregate_type: str, state: dict, version: int):
        """Save aggregate snapshot"""

        state_json = json.dumps(state)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO snapshots
                (aggregate_id, aggregate_type, state, version)
                VALUES (?, ?, ?, ?)
            """, (aggregate_id, aggregate_type, state_json, version))

            conn.commit()

        logger.info(f"Snapshot saved for {aggregate_id} (v{version})")

    def get_snapshot(self, aggregate_id: str) -> Optional[dict]:
        """Get latest snapshot for aggregate"""

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            row = conn.execute("""
                SELECT * FROM snapshots
                WHERE aggregate_id = ?
            """, (aggregate_id,)).fetchone()

            if row:
                return {
                    "aggregate_id": row["aggregate_id"],
                    "state": json.loads(row["state"]),
                    "version": row["version"]
                }

            return None

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        """Convert database row to dictionary"""
        return {
            "aggregate_id": row["aggregate_id"],
            "aggregate_type": row["aggregate_type"],
            "event_type": row["event_type"],
            "data": json.loads(row["data"]),
            "version": row["version"],
            "timestamp": row["timestamp"]
        }

    def get_stats(self) -> dict:
        """Get event store statistics"""

        with sqlite3.connect(self.db_path) as conn:
            total_events = conn.execute(
                "SELECT COUNT(*) FROM events"
            ).fetchone()[0]

            total_aggregates = conn.execute(
                "SELECT COUNT(DISTINCT aggregate_id) FROM events"
            ).fetchone()[0]

            total_snapshots = conn.execute(
                "SELECT COUNT(*) FROM snapshots"
            ).fetchone()[0]

            return {
                "total_events": total_events,
                "total_aggregates": total_aggregates,
                "total_snapshots": total_snapshots
            }
