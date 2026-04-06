"""Unit tests for data table DDL and DML operations."""

import sqlite3

import pytest

from app.db.data_tables import (
    create_data_table,
    delete_row,
    get_rows,
    insert_row,
    update_row,
)


@pytest.fixture
def conn():
    """Create a fresh in-memory SQLite connection with a test data table."""
    c = sqlite3.connect(":memory:")
    create_data_table(c, 1, [("name", "TEXT"), ("age", "REAL"), ("active", "INTEGER")])
    return c


def test_create_data_table_creates_correct_columns(conn):
    """Test that create_data_table creates a table with the correct columns."""
    info = conn.execute("PRAGMA table_info(data_table_1)").fetchall()
    col_names = {row[1] for row in info}
    assert "__row_id__" in col_names
    assert "col_name" in col_names
    assert "col_age" in col_names
    assert "col_active" in col_names


def test_insert_row_and_get_rows(conn):
    """Test inserting a row and retrieving it."""
    insert_row(conn, 1, ["name", "age", "active"], ["Alice", 30.0, 1], 12345)
    rows = get_rows(conn, 1, ["name", "age", "active"], {}, 0, 100)
    assert len(rows) == 1
    assert rows[0]["__row_id__"] == 12345
    assert rows[0]["name"] == "Alice"
    assert rows[0]["age"] == 30.0
    assert rows[0]["active"] == 1


def test_get_rows_with_filters(conn):
    """Test get_rows with filter conditions."""
    insert_row(conn, 1, ["name", "age"], ["Alice", 30.0], 1)
    insert_row(conn, 1, ["name", "age"], ["Bob", 25.0], 2)

    rows = get_rows(conn, 1, ["name", "age"], {"name": "Alice"}, 0, 100)
    assert len(rows) == 1
    assert rows[0]["name"] == "Alice"


def test_get_rows_with_offset_and_limit(conn):
    """Test get_rows with pagination."""
    for i in range(5):
        insert_row(conn, 1, ["name"], [f"person_{i}"], i + 1)

    rows = get_rows(conn, 1, ["name"], {}, 2, 2)
    assert len(rows) == 2


def test_update_row_modifies_columns(conn):
    """Test that update_row modifies specific columns."""
    insert_row(conn, 1, ["name", "age"], ["Alice", 30.0], 1)

    affected = update_row(conn, 1, 1, ["name"], ["Alice Updated"])
    assert affected == 1

    rows = get_rows(conn, 1, ["name", "age"], {}, 0, 100)
    assert rows[0]["name"] == "Alice Updated"
    assert rows[0]["age"] == 30.0  # Unchanged


def test_update_row_nonexistent_returns_zero(conn):
    """Test that updating a non-existent row returns 0."""
    affected = update_row(conn, 1, 999, ["name"], ["Nobody"])
    assert affected == 0


def test_delete_row_removes_row(conn):
    """Test that delete_row removes the specified row."""
    insert_row(conn, 1, ["name"], ["Alice"], 1)
    affected = delete_row(conn, 1, 1)
    assert affected == 1

    rows = get_rows(conn, 1, ["name"], {}, 0, 100)
    assert len(rows) == 0


def test_delete_row_nonexistent_returns_zero(conn):
    """Test that deleting a non-existent row returns 0."""
    affected = delete_row(conn, 1, 999)
    assert affected == 0
