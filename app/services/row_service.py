"""Business logic for row CRUD operations."""

import random
import sqlite3
from typing import Any

from app.db.data_tables import (
    delete_row as db_delete_row,
    get_rows as db_get_rows,
    insert_row as db_insert_row,
    update_row as db_update_row,
)
from app.db.metadata import get_columns_for_table, get_table_by_id
from app.db.queue import DatabaseQueue
from app.exceptions import InvalidArgumentsError

# Reverse type map for boolean detection
BOOLEAN_COLUMNS_TYPE = "boolean"


def _validate_table_exists(
    conn: sqlite3.Connection, table_id: int
) -> dict:
    """Validate that a table exists and return its metadata.

    Args:
        conn: SQLite connection.
        table_id: The table ID.

    Returns:
        The table metadata dict.

    Raises:
        InvalidArgumentsError: If table does not exist.
    """
    table = get_table_by_id(conn, table_id)
    if table is None:
        raise InvalidArgumentsError(f"Table with id {table_id} does not exist")
    return table


def _get_column_map(
    conn: sqlite3.Connection, table_id: int
) -> dict[str, dict]:
    """Get a mapping of column names to their metadata.

    Args:
        conn: SQLite connection.
        table_id: The table ID.

    Returns:
        Dict mapping column name to {'id': int, 'name': str, 'type': str}.
    """
    columns = get_columns_for_table(conn, table_id)
    return {col["name"]: col for col in columns}


def _validate_value_type(col_name: str, col_type: str, value: Any) -> Any:
    """Validate and convert a value to the correct type for storage.

    Args:
        col_name: The column name (for error messages).
        col_type: The column type (string, number, boolean).
        value: The value to validate.

    Returns:
        The value, possibly converted for storage.

    Raises:
        InvalidArgumentsError: If value type doesn't match column type.
    """
    if col_type == "string":
        if not isinstance(value, str):
            raise InvalidArgumentsError(
                f"Invalid type for column '{col_name}': expected string, got {type(value).__name__}"
            )
        return value
    elif col_type == "number":
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise InvalidArgumentsError(
                f"Invalid type for column '{col_name}': expected number, got {type(value).__name__}"
            )
        return value
    elif col_type == "boolean":
        if not isinstance(value, bool):
            raise InvalidArgumentsError(
                f"Invalid type for column '{col_name}': expected boolean, got {type(value).__name__}"
            )
        return 1 if value else 0
    else:
        raise InvalidArgumentsError(f"Unknown column type '{col_type}'")


def _format_row(
    row: dict[str, Any], column_map: dict[str, dict]
) -> dict[str, Any]:
    """Format a row for API response: strip col_ prefix, convert booleans.

    Args:
        row: Raw row dict from database layer.
        column_map: Column name to metadata mapping.

    Returns:
        Formatted row dict with user-facing column names.
    """
    formatted: dict[str, Any] = {"row_id": row["__row_id__"]}
    for col_name, col_meta in column_map.items():
        value = row.get(col_name)
        if col_meta["type"] == BOOLEAN_COLUMNS_TYPE and value is not None:
            value = bool(value)
        formatted[col_name] = value
    return formatted


async def insert_row(
    db_queue: DatabaseQueue,
    table_id: int,
    data: dict[str, Any],
) -> int:
    """Insert a row into a table.

    Args:
        db_queue: The database queue.
        table_id: The table ID.
        data: Dict mapping column names to values.

    Returns:
        The generated row ID.

    Raises:
        InvalidArgumentsError: If validation fails.
    """

    def _insert(conn: sqlite3.Connection) -> int:
        _validate_table_exists(conn, table_id)
        column_map = _get_column_map(conn, table_id)

        # Validate columns exist and types match
        columns = []
        values = []
        for col_name, value in data.items():
            if col_name not in column_map:
                raise InvalidArgumentsError(
                    f"Column '{col_name}' does not exist in table {table_id}"
                )
            col_type = column_map[col_name]["type"]
            converted = _validate_value_type(col_name, col_type, value)
            columns.append(col_name)
            values.append(converted)

        # Generate random row_id with retry on collision
        max_retries = 3
        for attempt in range(max_retries):
            row_id = random.randint(1, 2**31 - 1)
            try:
                db_insert_row(conn, table_id, columns, values, row_id)
                return row_id
            except sqlite3.IntegrityError:
                if attempt == max_retries - 1:
                    raise InvalidArgumentsError(
                        "Failed to generate unique row_id after retries"
                    )
        # Should not reach here
        raise InvalidArgumentsError("Failed to generate unique row_id")

    return await db_queue.execute(_insert)


async def get_rows(
    db_queue: DatabaseQueue,
    table_id: int,
    filters: dict[str, str],
    offset: int,
    limit: int,
) -> list[dict[str, Any]]:
    """Get rows from a table with optional filtering and pagination.

    Args:
        db_queue: The database queue.
        table_id: The table ID.
        filters: Dict of column_name -> string_value for filtering.
        offset: Number of rows to skip.
        limit: Maximum number of rows to return.

    Returns:
        List of formatted row dicts.

    Raises:
        InvalidArgumentsError: If validation fails.
    """

    def _get(conn: sqlite3.Connection) -> list[dict[str, Any]]:
        _validate_table_exists(conn, table_id)
        column_map = _get_column_map(conn, table_id)
        col_names = list(column_map.keys())

        # Validate and coerce filter values
        coerced_filters: dict[str, Any] = {}
        for col_name, str_value in filters.items():
            if col_name not in column_map:
                raise InvalidArgumentsError(
                    f"Filter column '{col_name}' does not exist in table {table_id}"
                )
            col_type = column_map[col_name]["type"]
            coerced_filters[col_name] = _coerce_filter_value(
                col_name, col_type, str_value
            )

        raw_rows = db_get_rows(
            conn, table_id, col_names, coerced_filters, offset, limit
        )
        return [_format_row(row, column_map) for row in raw_rows]

    return await db_queue.execute(_get)


def _coerce_filter_value(col_name: str, col_type: str, value: str) -> Any:
    """Coerce a string filter value to the correct type.

    Args:
        col_name: Column name (for error messages).
        col_type: The column type.
        value: The string value from query params.

    Returns:
        The coerced value.

    Raises:
        InvalidArgumentsError: If coercion fails.
    """
    if col_type == "string":
        return value
    elif col_type == "number":
        try:
            return float(value)
        except ValueError:
            raise InvalidArgumentsError(
                f"Invalid filter value for column '{col_name}': "
                f"expected number, got '{value}'"
            )
    elif col_type == "boolean":
        lower = value.lower()
        if lower in ("true", "1"):
            return 1
        elif lower in ("false", "0"):
            return 0
        else:
            raise InvalidArgumentsError(
                f"Invalid filter value for column '{col_name}': "
                f"expected boolean, got '{value}'"
            )
    return value


async def update_row(
    db_queue: DatabaseQueue,
    table_id: int,
    row_id: int,
    data: dict[str, Any],
) -> None:
    """Update a row in a table.

    Args:
        db_queue: The database queue.
        table_id: The table ID.
        row_id: The row ID to update.
        data: Dict mapping column names to new values.

    Raises:
        InvalidArgumentsError: If validation fails or row not found.
    """

    def _update(conn: sqlite3.Connection) -> None:
        _validate_table_exists(conn, table_id)
        column_map = _get_column_map(conn, table_id)

        columns = []
        values = []
        for col_name, value in data.items():
            if col_name not in column_map:
                raise InvalidArgumentsError(
                    f"Column '{col_name}' does not exist in table {table_id}"
                )
            col_type = column_map[col_name]["type"]
            converted = _validate_value_type(col_name, col_type, value)
            columns.append(col_name)
            values.append(converted)

        affected = db_update_row(conn, table_id, row_id, columns, values)
        if affected == 0:
            raise InvalidArgumentsError(
                f"Row {row_id} does not exist in table {table_id}"
            )

    await db_queue.execute(_update)


async def delete_row(
    db_queue: DatabaseQueue,
    table_id: int,
    row_id: int,
) -> None:
    """Delete a row from a table.

    Args:
        db_queue: The database queue.
        table_id: The table ID.
        row_id: The row ID to delete.

    Raises:
        InvalidArgumentsError: If table or row not found.
    """

    def _delete(conn: sqlite3.Connection) -> None:
        _validate_table_exists(conn, table_id)
        affected = db_delete_row(conn, table_id, row_id)
        if affected == 0:
            raise InvalidArgumentsError(
                f"Row {row_id} does not exist in table {table_id}"
            )

    await db_queue.execute(_delete)
