"""
Dead Letter Queue Pattern

This pattern handles messages that fail processing by moving them to a
separate dead letter queue for later investigation and reprocessing.
"""

import json
import logging
from typing import List, Optional, Callable
from datetime import datetime, timezone
import sqlite3

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DeadLetterQueue:
    """Dead letter queue implementation"""

    def __init__(self, db_path: str = "dlq.db"):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Initialize database for dead letter queue"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS dead_letter_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id TEXT UNIQUE NOT NULL,
                    topic TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    error_message TEXT,
                    error_count INTEGER DEFAULT 1,
                    last_error_at TEXT NOT NULL,
                    original_timestamp TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    resolved BOOLEAN DEFAULT 0,
                    resolved_at TEXT,
                    resolution_notes TEXT,
                    INDEX idx_topic (topic),
                    INDEX idx_resolved (resolved),
                    INDEX idx_created_at (created_at)
                )
            """)
            conn.commit()

        logger.info(f"Dead Letter Queue initialized: {self.db_path}")

    def send_to_dlq(
        self,
        message_id: str,
        topic: str,
        payload: dict,
        error_message: str,
        original_timestamp: datetime = None
    ) -> bool:
        """Send message to dead letter queue"""

        if original_timestamp is None:
            original_timestamp = datetime.now(timezone.utc)

        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO dead_letter_queue
                    (message_id, topic, payload, error_message, original_timestamp, last_error_at, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    message_id,
                    topic,
                    json.dumps(payload),
                    error_message,
                    original_timestamp.isoformat(),
                    datetime.now(timezone.utc).isoformat(),
                    datetime.now(timezone.utc).isoformat()
                ))

                conn.commit()

                logger.warning(f"Message sent to DLQ: {message_id}")
                return True

        except sqlite3.IntegrityError:
            # Message already in DLQ, increment error count
            return self.increment_error_count(message_id, error_message)

        except Exception as e:
            logger.error(f"Failed to send message to DLQ: {e}")
            return False

    def increment_error_count(
        self,
        message_id: str,
        error_message: str
    ) -> bool:
        """Increment error count for a message"""

        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE dead_letter_queue
                    SET error_count = error_count + 1,
                        error_message = ?,
                        last_error_at = ?
                    WHERE message_id = ?
                """, (
                    error_message,
                    datetime.now(timezone.utc).isoformat(),
                    message_id
                ))

                conn.commit()

                logger.warning(f"Error count incremented for: {message_id}")
                return True

        except Exception as e:
            logger.error(f"Failed to increment error count: {e}")
            return False

    def get_dlq_messages(
        self,
        topic: Optional[str] = None,
        unresolved_only: bool = True,
        limit: int = 100
    ) -> List[dict]:
        """Get messages from dead letter queue"""

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            if topic:
                query = """
                    SELECT * FROM dead_letter_queue
                    WHERE topic = ? AND resolved = ?
                    ORDER BY last_error_at DESC
                    LIMIT ?
                """
                params = (topic, 0 if unresolved_only else None, limit)
            else:
                query = """
                    SELECT * FROM dead_letter_queue
                    WHERE resolved = ?
                    ORDER BY last_error_at DESC
                    LIMIT ?
                """
                params = (0 if unresolved_only else None, limit)

            rows = conn.execute(query, params).fetchall()

            return [dict(row) for row in rows]

    def retry_message(
        self,
        message_id: str,
        retry_handler: Callable
    ) -> bool:
        """Retry processing a dead letter message"""

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            row = conn.execute("""
                SELECT * FROM dead_letter_queue
                WHERE message_id = ?
            """, (message_id,)).fetchone()

            if not row:
                logger.error(f"Message not found: {message_id}")
                return False

            message = dict(row)

            try:
                payload = json.loads(message["payload"])

                # Call retry handler
                if retry_handler(payload):
                    # Mark as resolved
                    self.resolve_message(message_id, "Retry successful")
                    logger.info(f"Message retry successful: {message_id}")
                    return True
                else:
                    # Retry failed, increment error count
                    self.increment_error_count(message_id, "Retry failed")
                    logger.warning(f"Message retry failed: {message_id}")
                    return False

            except Exception as e:
                logger.error(f"Error retrying message {message_id}: {e}")
                self.increment_error_count(message_id, str(e))
                return False

    def resolve_message(
        self,
        message_id: str,
        resolution_notes: str
    ) -> bool:
        """Mark a message as resolved"""

        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    UPDATE dead_letter_queue
                    SET resolved = 1,
                        resolved_at = ?,
                        resolution_notes = ?
                    WHERE message_id = ?
                """, (
                    datetime.now(timezone.utc).isoformat(),
                    resolution_notes,
                    message_id
                ))

                conn.commit()

                logger.info(f"Message marked as resolved: {message_id}")
                return True

        except Exception as e:
            logger.error(f"Failed to resolve message: {e}")
            return False

    def get_stats(self) -> dict:
        """Get DLQ statistics"""

        with sqlite3.connect(self.db_path) as conn:
            total = conn.execute(
                "SELECT COUNT(*) FROM dead_letter_queue"
            ).fetchone()[0]

            unresolved = conn.execute(
                "SELECT COUNT(*) FROM dead_letter_queue WHERE resolved = 0"
            ).fetchone()[0]

            by_topic = {}
            topics = conn.execute(
                "SELECT DISTINCT topic FROM dead_letter_queue"
            ).fetchall()

            for (topic,) in topics:
                count = conn.execute(
                    "SELECT COUNT(*) FROM dead_letter_queue WHERE topic = ? AND resolved = 0",
                    (topic,)
                ).fetchone()[0]

                by_topic[topic] = count

            return {
                "total_messages": total,
                "unresolved_messages": unresolved,
                "by_topic": by_topic
            }


# Demo and testing
if __name__ == "__main__":
    print("=== Dead Letter Queue Pattern Demo ===\n")

    dlq = DeadLetterQueue(":memory:")

    # Simulate messages that failed processing
    print("Sending failed messages to DLQ:\n")

    messages = [
        {
            "message_id": "msg-001",
            "topic": "user-events",
            "payload": {"email": "invalid", "name": "John"},
            "error": "Invalid email format"
        },
        {
            "message_id": "msg-002",
            "topic": "order-events",
            "payload": {"order_id": "order-123", "amount": -50},
            "error": "Invalid amount"
        },
        {
            "message_id": "msg-003",
            "topic": "user-events",
            "payload": {"email": "bob@example.com", "name": "Bob"},
            "error": "Database connection failed"
        }
    ]

    for msg in messages:
        dlq.send_to_dlq(
            msg["message_id"],
            msg["topic"],
            msg["payload"],
            msg["error"]
        )

    # Check DLQ contents
    print("\n=== DLQ Contents ===\n")

    dlq_messages = dlq.get_dlq_messages()
    for msg in dlq_messages:
        print(f"Message: {msg['message_id']}")
        print(f"  Topic: {msg['topic']}")
        print(f"  Error: {msg['error_message']}")
        print(f"  Errors: {msg['error_count']}\n")

    # Retry a message
    print("=== Retrying Message ===\n")

    def retry_handler(payload):
        """Mock retry handler"""
        # Check if payload is now valid
        if "email" in payload and "@" in payload["email"]:
            print(f"Successfully processed: {payload}")
            return True
        else:
            print(f"Processing failed: {payload}")
            return False

    # First retry will fail
    dlq.retry_message("msg-001", retry_handler)

    # Fix the payload and try again
    dlq.resolve_message("msg-001", "Manual fix applied - email corrected")

    # Check final stats
    print("\n=== Final Statistics ===")
    stats = dlq.get_stats()
    print(f"Total messages in DLQ: {stats['total_messages']}")
    print(f"Unresolved messages: {stats['unresolved_messages']}")
    print(f"By topic: {stats['by_topic']}")
