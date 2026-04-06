"""SQLite connection factory with WAL mode."""

import sqlite3


def create_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection with WAL mode and explicit transaction control.

    Args:
        db_path: Path to the SQLite database file, or ':memory:' for in-memory.

    Returns:
        A configured sqlite3.Connection instance.
    """
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.isolation_level = None  # Explicit transaction control
    return conn
