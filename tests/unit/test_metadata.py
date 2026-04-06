"""Unit tests for metadata schema and operations."""

import sqlite3

import pytest

from app.db.metadata import (
    get_columns_for_table,
    get_table_by_id,
    get_table_by_name,
    initialize_metadata,
    insert_column,
    insert_table,
    link_column_to_table,
    unlink_column_from_table,
)


@pytest.fixture
def conn():
    """Create a fresh in-memory SQLite connection with metadata initialized."""
    c = sqlite3.connect(":memory:")
    initialize_metadata(c)
    return c


def test_initialize_metadata_creates_tables(conn):
    """Test that initialize_metadata creates all three tables."""
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    names = {t[0] for t in tables}
    assert "user_tables" in names
    assert "user_columns" in names
    assert "user_tables_to_columns" in names


def test_initialize_metadata_is_idempotent(conn):
    """Test that calling initialize_metadata twice does not error."""
    initialize_metadata(conn)  # Second call should not raise


def test_insert_table_returns_id(conn):
    """Test that insert_table returns an auto-incremented ID."""
    table_id = insert_table(conn, "test_table")
    assert table_id == 1
    table_id2 = insert_table(conn, "test_table_2")
    assert table_id2 == 2


def test_get_table_by_id_existing(conn):
    """Test fetching an existing table by ID."""
    table_id = insert_table(conn, "my_table")
    result = get_table_by_id(conn, table_id)
    assert result is not None
    assert result["id"] == table_id
    assert result["name"] == "my_table"


def test_get_table_by_id_nonexistent(conn):
    """Test fetching a non-existent table by ID returns None."""
    result = get_table_by_id(conn, 999)
    assert result is None


def test_get_table_by_name_existing(conn):
    """Test fetching an existing table by name."""
    insert_table(conn, "my_table")
    result = get_table_by_name(conn, "my_table")
    assert result is not None
    assert result["name"] == "my_table"


def test_get_table_by_name_nonexistent(conn):
    """Test fetching a non-existent table by name returns None."""
    result = get_table_by_name(conn, "nonexistent")
    assert result is None


def test_insert_column_returns_id(conn):
    """Test that insert_column returns an auto-incremented ID."""
    col_id = insert_column(conn, "name", "string")
    assert col_id == 1
    col_id2 = insert_column(conn, "age", "number")
    assert col_id2 == 2


def test_link_and_get_columns_for_table(conn):
    """Test linking columns to a table and retrieving them."""
    table_id = insert_table(conn, "people")
    col1_id = insert_column(conn, "name", "string")
    col2_id = insert_column(conn, "age", "number")
    link_column_to_table(conn, table_id, col1_id)
    link_column_to_table(conn, table_id, col2_id)

    columns = get_columns_for_table(conn, table_id)
    assert len(columns) == 2
    names = {c["name"] for c in columns}
    assert names == {"name", "age"}
    types = {c["name"]: c["type"] for c in columns}
    assert types["name"] == "string"
    assert types["age"] == "number"


def test_unlink_column_from_table(conn):
    """Test that unlinking a column removes it from the table's columns."""
    table_id = insert_table(conn, "people")
    col_id = insert_column(conn, "name", "string")
    link_column_to_table(conn, table_id, col_id)

    # Verify it's linked
    assert len(get_columns_for_table(conn, table_id)) == 1

    # Unlink
    unlink_column_from_table(conn, table_id, col_id)

    # Verify it's gone
    assert len(get_columns_for_table(conn, table_id)) == 0


def test_get_columns_for_table_empty(conn):
    """Test that getting columns for a table with no columns returns empty list."""
    table_id = insert_table(conn, "empty_table")
    columns = get_columns_for_table(conn, table_id)
    assert columns == []


def test_duplicate_table_name_raises_integrity_error(conn):
    """Test that inserting a duplicate table name raises IntegrityError."""
    insert_table(conn, "dup_table")
    with pytest.raises(sqlite3.IntegrityError):
        insert_table(conn, "dup_table")
