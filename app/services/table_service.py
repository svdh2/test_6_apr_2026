"""Business logic for table management."""

import sqlite3

from app.db.data_tables import TYPE_MAP, add_column, create_data_table, drop_column
from app.db.metadata import (
    get_columns_for_table,
    get_table_by_id,
    get_table_by_name,
    insert_column,
    insert_table,
    link_column_to_table,
    unlink_column_from_table,
)
from app.db.queue import DatabaseQueue
from app.exceptions import InvalidArgumentsError

VALID_TYPES = {"string", "number", "boolean"}
MAX_COLUMNS = 500


async def create_table(
    db_queue: DatabaseQueue,
    name: str,
    columns: list[dict],
) -> int:
    """Create a new user table with the given columns.

    Validates the request, creates metadata entries, and creates the
    actual data table in a single transaction.

    Args:
        db_queue: The database queue for serialized access.
        name: The table name.
        columns: List of dicts with 'name' and 'type' keys.

    Returns:
        The new table ID.

    Raises:
        InvalidArgumentsError: If validation fails.
    """

    def _create(conn: sqlite3.Connection) -> int:
        # Validate: no duplicate table name
        if get_table_by_name(conn, name) is not None:
            raise InvalidArgumentsError(
                f"Table '{name}' already exists"
            )

        # Validate: no duplicate column names
        col_names = [c["name"] for c in columns]
        if len(col_names) != len(set(col_names)):
            raise InvalidArgumentsError(
                "Duplicate column names in request"
            )

        # Validate: all column types are valid
        for col in columns:
            if col["type"] not in VALID_TYPES:
                raise InvalidArgumentsError(
                    f"Invalid column type '{col['type']}'. "
                    f"Allowed types: {', '.join(sorted(VALID_TYPES))}"
                )

        # Validate: column count
        if len(columns) > MAX_COLUMNS:
            raise InvalidArgumentsError(
                f"Column count exceeds maximum of {MAX_COLUMNS}"
            )

        # Execute in a transaction
        conn.execute("BEGIN")
        try:
            # Create metadata entries
            table_id = insert_table(conn, name)

            for col in columns:
                col_id = insert_column(conn, col["name"], col["type"])
                link_column_to_table(conn, table_id, col_id)

            # Create the actual data table
            sql_columns = [
                (col["name"], TYPE_MAP[col["type"]]) for col in columns
            ]
            create_data_table(conn, table_id, sql_columns)

            conn.execute("COMMIT")
            return table_id
        except Exception:
            conn.execute("ROLLBACK")
            raise

    return await db_queue.execute(_create)


async def update_schema(
    db_queue: DatabaseQueue,
    table_id: int,
    add_columns: list[dict],
    remove_columns: list[str],
) -> None:
    """Update the schema of an existing table.

    Adds and/or removes columns with full validation, all within
    a single transaction.

    Args:
        db_queue: The database queue for serialized access.
        table_id: The table ID to modify.
        add_columns: List of dicts with 'name' and 'type' keys for columns to add.
        remove_columns: List of column names to remove.

    Raises:
        InvalidArgumentsError: If validation fails.
    """

    def _update(conn: sqlite3.Connection) -> None:
        # Validate table exists
        table = get_table_by_id(conn, table_id)
        if table is None:
            raise InvalidArgumentsError(
                f"Table with id {table_id} does not exist"
            )

        existing_columns = get_columns_for_table(conn, table_id)
        existing_names = {c["name"] for c in existing_columns}
        existing_by_name = {c["name"]: c for c in existing_columns}

        # Validate: no duplicate names in add_columns
        add_names = [c["name"] for c in add_columns]
        if len(add_names) != len(set(add_names)):
            raise InvalidArgumentsError(
                "Duplicate column names in add_columns"
            )

        # Validate: add_columns names don't already exist
        for col in add_columns:
            if col["name"] in existing_names:
                raise InvalidArgumentsError(
                    f"Column '{col['name']}' already exists in table"
                )

        # Validate: remove_columns names exist
        for col_name in remove_columns:
            if col_name not in existing_names:
                raise InvalidArgumentsError(
                    f"Column '{col_name}' does not exist in table"
                )

        # Validate: all column types are valid
        for col in add_columns:
            if col["type"] not in VALID_TYPES:
                raise InvalidArgumentsError(
                    f"Invalid column type '{col['type']}'. "
                    f"Allowed types: {', '.join(sorted(VALID_TYPES))}"
                )

        # Validate: resulting column count
        resulting_count = (
            len(existing_columns) + len(add_columns) - len(remove_columns)
        )
        if resulting_count > MAX_COLUMNS:
            raise InvalidArgumentsError(
                f"Column count would exceed maximum of {MAX_COLUMNS}"
            )

        # Execute in a transaction
        conn.execute("BEGIN")
        try:
            # Add columns
            for col in add_columns:
                col_id = insert_column(conn, col["name"], col["type"])
                link_column_to_table(conn, table_id, col_id)
                add_column(conn, table_id, col["name"], TYPE_MAP[col["type"]])

            # Remove columns
            for col_name in remove_columns:
                col_meta = existing_by_name[col_name]
                unlink_column_from_table(conn, table_id, col_meta["id"])
                drop_column(conn, table_id, col_name)

            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise

    await db_queue.execute(_update)
