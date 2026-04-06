"""DDL and DML operations for user data tables."""

import sqlite3
from typing import Any

TYPE_MAP = {
    "string": "TEXT",
    "number": "REAL",
    "boolean": "INTEGER",
}


def create_data_table(
    conn: sqlite3.Connection,
    table_id: int,
    columns: list[tuple[str, str]],
) -> None:
    """Create a data table with the given columns.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID used to form the table name (data_table_{id}).
        columns: List of (column_name, sql_type) tuples. Column names are
            user-facing names (the col_ prefix is added automatically).
    """
    col_defs = ", ".join(f"col_{name} {sql_type}" for name, sql_type in columns)
    table_name = f"data_table_{table_id}"
    if col_defs:
        ddl = f"CREATE TABLE {table_name} (__row_id__ INTEGER UNIQUE NOT NULL, {col_defs})"
    else:
        ddl = f"CREATE TABLE {table_name} (__row_id__ INTEGER UNIQUE NOT NULL)"
    conn.execute(ddl)


def insert_row(
    conn: sqlite3.Connection,
    table_id: int,
    columns: list[str],
    values: list[Any],
    row_id: int,
) -> None:
    """Insert a row into a data table.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID.
        columns: List of user-facing column names.
        values: List of values corresponding to columns.
        row_id: The unique row ID to assign.
    """
    table_name = f"data_table_{table_id}"
    col_names = ["__row_id__"] + [f"col_{c}" for c in columns]
    placeholders = ", ".join(["?"] * len(col_names))
    col_str = ", ".join(col_names)
    sql = f"INSERT INTO {table_name} ({col_str}) VALUES ({placeholders})"
    conn.execute(sql, [row_id] + values)


def get_rows(
    conn: sqlite3.Connection,
    table_id: int,
    columns: list[str],
    filters: dict[str, Any],
    offset: int,
    limit: int,
) -> list[dict[str, Any]]:
    """Select rows from a data table with optional filtering and pagination.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID.
        columns: List of user-facing column names to select.
        filters: Dict of column_name -> value for WHERE clause.
        offset: Number of rows to skip.
        limit: Maximum number of rows to return.

    Returns:
        List of dicts with '__row_id__' and user-facing column names as keys.
    """
    table_name = f"data_table_{table_id}"
    select_cols = ["__row_id__"] + [f"col_{c}" for c in columns]
    sql = f"SELECT {', '.join(select_cols)} FROM {table_name}"

    params: list[Any] = []
    if filters:
        where_clauses = []
        for col_name, val in filters.items():
            where_clauses.append(f"col_{col_name} = ?")
            params.append(val)
        sql += " WHERE " + " AND ".join(where_clauses)

    sql += " LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor = conn.execute(sql, params)
    rows = cursor.fetchall()

    result = []
    for row in rows:
        row_dict: dict[str, Any] = {"__row_id__": row[0]}
        for i, col_name in enumerate(columns):
            row_dict[col_name] = row[i + 1]
        result.append(row_dict)

    return result


def update_row(
    conn: sqlite3.Connection,
    table_id: int,
    row_id: int,
    columns: list[str],
    values: list[Any],
) -> int:
    """Update a row in a data table.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID.
        row_id: The row ID to update.
        columns: List of user-facing column names to update.
        values: List of new values corresponding to columns.

    Returns:
        Number of rows affected (0 if row not found).
    """
    table_name = f"data_table_{table_id}"
    set_clauses = [f"col_{c} = ?" for c in columns]
    sql = f"UPDATE {table_name} SET {', '.join(set_clauses)} WHERE __row_id__ = ?"
    cursor = conn.execute(sql, values + [row_id])
    return cursor.rowcount


def delete_row(
    conn: sqlite3.Connection,
    table_id: int,
    row_id: int,
) -> int:
    """Delete a row from a data table.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID.
        row_id: The row ID to delete.

    Returns:
        Number of rows affected (0 if row not found).
    """
    table_name = f"data_table_{table_id}"
    sql = f"DELETE FROM {table_name} WHERE __row_id__ = ?"
    cursor = conn.execute(sql, [row_id])
    return cursor.rowcount


def add_column(
    conn: sqlite3.Connection,
    table_id: int,
    col_name: str,
    col_type: str,
) -> None:
    """Add a column to an existing data table.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID.
        col_name: The user-facing column name.
        col_type: The SQL type for the column.
    """
    table_name = f"data_table_{table_id}"
    sql = f"ALTER TABLE {table_name} ADD COLUMN col_{col_name} {col_type}"
    conn.execute(sql)


def drop_column(
    conn: sqlite3.Connection,
    table_id: int,
    col_name: str,
) -> None:
    """Drop a column from an existing data table.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID.
        col_name: The user-facing column name.
    """
    table_name = f"data_table_{table_id}"
    sql = f"ALTER TABLE {table_name} DROP COLUMN col_{col_name}"
    conn.execute(sql)
