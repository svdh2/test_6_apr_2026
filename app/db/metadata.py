"""Metadata schema and CRUD operations for user tables and columns."""

import sqlite3


def initialize_metadata(conn: sqlite3.Connection) -> None:
    """Create metadata tables if they don't exist.

    Creates user_tables, user_columns, and user_tables_to_columns tables.
    This function is idempotent.

    Args:
        conn: SQLite connection to use.
    """
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_tables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_columns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_tables_to_columns (
            table_id INTEGER NOT NULL,
            column_id INTEGER NOT NULL,
            PRIMARY KEY (table_id, column_id),
            FOREIGN KEY (table_id) REFERENCES user_tables(id),
            FOREIGN KEY (column_id) REFERENCES user_columns(id)
        )
        """
    )


def insert_table(conn: sqlite3.Connection, name: str) -> int:
    """Insert a new table record into user_tables.

    Args:
        conn: SQLite connection to use.
        name: The name of the table.

    Returns:
        The auto-incremented table ID.

    Raises:
        sqlite3.IntegrityError: If a table with the same name already exists.
    """
    cursor = conn.execute(
        "INSERT INTO user_tables (name) VALUES (?)", (name,)
    )
    return cursor.lastrowid  # type: ignore[return-value]


def get_table_by_id(conn: sqlite3.Connection, table_id: int) -> dict | None:
    """Fetch a table record by its ID.

    Args:
        conn: SQLite connection to use.
        table_id: The ID of the table to fetch.

    Returns:
        A dict with 'id' and 'name' keys, or None if not found.
    """
    row = conn.execute(
        "SELECT id, name FROM user_tables WHERE id = ?", (table_id,)
    ).fetchone()
    if row is None:
        return None
    return {"id": row[0], "name": row[1]}


def get_table_by_name(conn: sqlite3.Connection, name: str) -> dict | None:
    """Fetch a table record by its name.

    Args:
        conn: SQLite connection to use.
        name: The name of the table to fetch.

    Returns:
        A dict with 'id' and 'name' keys, or None if not found.
    """
    row = conn.execute(
        "SELECT id, name FROM user_tables WHERE name = ?", (name,)
    ).fetchone()
    if row is None:
        return None
    return {"id": row[0], "name": row[1]}


def insert_column(conn: sqlite3.Connection, name: str, type_: str) -> int:
    """Insert a new column record into user_columns.

    Args:
        conn: SQLite connection to use.
        name: The column name.
        type_: The column type (string, number, boolean).

    Returns:
        The auto-incremented column ID.
    """
    cursor = conn.execute(
        "INSERT INTO user_columns (name, type) VALUES (?, ?)", (name, type_)
    )
    return cursor.lastrowid  # type: ignore[return-value]


def link_column_to_table(
    conn: sqlite3.Connection, table_id: int, column_id: int
) -> None:
    """Link a column to a table in the junction table.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID.
        column_id: The column ID.
    """
    conn.execute(
        "INSERT INTO user_tables_to_columns (table_id, column_id) VALUES (?, ?)",
        (table_id, column_id),
    )


def unlink_column_from_table(
    conn: sqlite3.Connection, table_id: int, column_id: int
) -> None:
    """Remove the link between a column and a table.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID.
        column_id: The column ID.
    """
    conn.execute(
        "DELETE FROM user_tables_to_columns WHERE table_id = ? AND column_id = ?",
        (table_id, column_id),
    )


def get_columns_for_table(
    conn: sqlite3.Connection, table_id: int
) -> list[dict]:
    """Get all column definitions for a table.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID.

    Returns:
        A list of dicts with 'id', 'name', and 'type' keys.
    """
    rows = conn.execute(
        """
        SELECT uc.id, uc.name, uc.type
        FROM user_columns uc
        JOIN user_tables_to_columns utc ON uc.id = utc.column_id
        WHERE utc.table_id = ?
        """,
        (table_id,),
    ).fetchall()
    return [{"id": row[0], "name": row[1], "type": row[2]} for row in rows]
