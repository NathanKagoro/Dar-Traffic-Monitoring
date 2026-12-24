"""
Database schema initialization.

Creates the traffic_snapshots table and its indexes if they are missing.
Safe to run more than once.
"""
import logging

from database.database_manager import open_connection

logger = logging.getLogger(__name__)

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS traffic_snapshots (
    id          BIGSERIAL PRIMARY KEY,
    timestamp   TEXT NOT NULL,
    point_name  TEXT NOT NULL,
    latitude    REAL NOT NULL,
    longitude   REAL NOT NULL,
    current_speed    REAL,
    free_flow_speed  REAL,
    congestion_ratio REAL,
    road_closure     INTEGER DEFAULT 0,
    confidence       REAL,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_traffic_timestamp  ON traffic_snapshots(timestamp);
CREATE INDEX IF NOT EXISTS idx_traffic_point_name ON traffic_snapshots(point_name);
"""


def init_database(database_url: str) -> bool:
    """
    Create the traffic_snapshots table if needed and confirm it can be read.

    Returns:
        bool: True if the table exists and is reachable
    """
    conn = open_connection(database_url)
    if conn is None:
        return False
    try:
        with conn:
            conn.execute(CREATE_TABLE_SQL)
            conn.execute("SELECT 1 FROM traffic_snapshots LIMIT 1")
        logger.info("traffic_snapshots table exists and is accessible")
        return True
    except Exception as e:
        logger.error(f"Failed to set up traffic_snapshots: {e}")
        return False
    finally:
        conn.close()
