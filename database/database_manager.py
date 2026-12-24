"""
Database manager for traffic snapshots.
Connects straight to the Neon Postgres database with psycopg, using the
DATABASE_URL connection string (kept in a GitHub Actions secret).
"""
import logging
from typing import Dict, List, Optional

import psycopg

logger = logging.getLogger(__name__)

INSERT_SQL = """
INSERT INTO traffic_snapshots
    (timestamp, point_name, latitude, longitude, current_speed,
     free_flow_speed, congestion_ratio, road_closure, confidence)
VALUES (%(timestamp)s, %(point_name)s, %(latitude)s, %(longitude)s, %(current_speed)s,
        %(free_flow_speed)s, %(congestion_ratio)s, %(road_closure)s, %(confidence)s)
"""


def open_connection(database_url: str, timeout: int = 30) -> Optional[psycopg.Connection]:
    """Open a connection, or return None and log why it failed.

    Neon suspends an idle database after a few minutes and wakes it on the next
    connection, so the generous timeout covers that first wake-up.
    """
    try:
        return psycopg.connect(database_url, connect_timeout=timeout)
    except Exception as e:
        logger.error(f"Failed to connect to the database: {e}")
        return None


class DatabaseManager:
    """Manages insert operations against the Neon database."""

    def __init__(self, database_url: str):
        """
        Args:
            database_url: Postgres connection string (postgresql://...neon.tech/neondb?sslmode=require)
        """
        self.database_url = database_url
        self.conn: Optional[psycopg.Connection] = None

    def connect(self) -> bool:
        """Open the connection. Returns True when the database answered."""
        self.conn = open_connection(self.database_url)
        if self.conn is None:
            return False
        logger.info("Database reachable")
        return True

    def close(self):
        """Close the connection if one is open."""
        if self.conn is not None:
            self.conn.close()
            self.conn = None

    def bulk_insert(self, snapshots: List[Dict]) -> int:
        """
        Insert multiple traffic snapshots in one transaction.

        Returns:
            int: Number of snapshots inserted (0 if the whole batch failed)
        """
        if not snapshots:
            return 0
        if self.conn is None and not self.connect():
            return 0

        rows = [
            {
                "timestamp": s.get("timestamp"),
                "point_name": s.get("point_name"),
                "latitude": s.get("latitude"),
                "longitude": s.get("longitude"),
                "current_speed": s.get("current_speed"),
                "free_flow_speed": s.get("free_flow_speed"),
                "congestion_ratio": s.get("congestion_ratio"),
                "road_closure": s.get("road_closure", 0),
                "confidence": s.get("confidence"),
            }
            for s in snapshots
        ]

        try:
            with self.conn.transaction():
                with self.conn.cursor() as cur:
                    cur.executemany(INSERT_SQL, rows)
            logger.info(f"Inserted {len(rows)} snapshots")
            return len(rows)
        except Exception as e:
            logger.error(f"Failed to bulk insert snapshots: {e}")
            return 0
