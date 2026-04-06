"""Unit tests for row service."""

import pytest

from app.db.data_tables import TYPE_MAP, create_data_table
from app.db.metadata import (
    insert_column,
    insert_table,
    link_column_to_table,
)
from app.exceptions import InvalidArgumentsError
from app.services.row_service import (
    delete_row,
    get_rows,
    insert_row,
    update_row,
)


@pytest.fixture
def setup_table(db_connection, db_queue):
    """Set up a test table with columns in both metadata and data layer."""

    def _setup(columns):
        table_id = insert_table(db_connection, "test_table")
        for col in columns:
            col_id = insert_column(db_connection, col["name"], col["type"])
            link_column_to_table(db_connection, table_id, col_id)
        sql_cols = [(c["name"], TYPE_MAP[c["type"]]) for c in columns]
        create_data_table(db_connection, table_id, sql_cols)
        return table_id

    return _setup


async def test_insert_row_with_valid_data(db_queue, setup_table):
    """Test inserting a row with valid data."""
    table_id = setup_table(
        [
            {"name": "name", "type": "string"},
            {"name": "age", "type": "number"},
        ]
    )
    row_id = await insert_row(db_queue, table_id, {"name": "Alice", "age": 30})
    assert isinstance(row_id, int)
    assert row_id > 0


async def test_insert_row_invalid_column(db_queue, setup_table):
    """Test that inserting with a non-existent column raises error."""
    table_id = setup_table([{"name": "name", "type": "string"}])
    with pytest.raises(InvalidArgumentsError, match="does not exist"):
        await insert_row(db_queue, table_id, {"nonexistent": "value"})


async def test_insert_row_wrong_type(db_queue, setup_table):
    """Test that inserting with wrong type raises error."""
    table_id = setup_table([{"name": "age", "type": "number"}])
    with pytest.raises(InvalidArgumentsError, match="Invalid type"):
        await insert_row(db_queue, table_id, {"age": "not_a_number"})


async def test_get_rows_returns_correct_data(db_queue, setup_table):
    """Test that get_rows returns correctly formatted data."""
    table_id = setup_table(
        [
            {"name": "name", "type": "string"},
            {"name": "age", "type": "number"},
        ]
    )
    await insert_row(db_queue, table_id, {"name": "Alice", "age": 30})
    rows = await get_rows(db_queue, table_id, {}, 0, 100)
    assert len(rows) == 1
    assert rows[0]["name"] == "Alice"
    assert "row_id" in rows[0]
    # col_ prefix should be stripped
    assert all(not k.startswith("col_") for k in rows[0])


async def test_get_rows_with_filters(db_queue, setup_table):
    """Test get_rows with filter parameters."""
    table_id = setup_table([{"name": "name", "type": "string"}])
    await insert_row(db_queue, table_id, {"name": "Alice"})
    await insert_row(db_queue, table_id, {"name": "Bob"})

    rows = await get_rows(db_queue, table_id, {"name": "Alice"}, 0, 100)
    assert len(rows) == 1
    assert rows[0]["name"] == "Alice"


async def test_get_rows_with_pagination(db_queue, setup_table):
    """Test get_rows with offset and limit."""
    table_id = setup_table([{"name": "name", "type": "string"}])
    for i in range(5):
        await insert_row(db_queue, table_id, {"name": f"person_{i}"})

    rows = await get_rows(db_queue, table_id, {}, 2, 2)
    assert len(rows) == 2


async def test_update_row_with_valid_data(db_queue, setup_table):
    """Test updating a row with valid data."""
    table_id = setup_table([{"name": "name", "type": "string"}])
    row_id = await insert_row(db_queue, table_id, {"name": "Alice"})
    await update_row(db_queue, table_id, row_id, {"name": "Alice Updated"})

    rows = await get_rows(db_queue, table_id, {}, 0, 100)
    assert rows[0]["name"] == "Alice Updated"


async def test_update_nonexistent_row(db_queue, setup_table):
    """Test that updating a non-existent row raises error."""
    table_id = setup_table([{"name": "name", "type": "string"}])
    with pytest.raises(InvalidArgumentsError, match="does not exist"):
        await update_row(db_queue, table_id, 999, {"name": "Nobody"})


async def test_delete_existing_row(db_queue, setup_table):
    """Test deleting an existing row."""
    table_id = setup_table([{"name": "name", "type": "string"}])
    row_id = await insert_row(db_queue, table_id, {"name": "Alice"})
    await delete_row(db_queue, table_id, row_id)

    rows = await get_rows(db_queue, table_id, {}, 0, 100)
    assert len(rows) == 0


async def test_delete_nonexistent_row(db_queue, setup_table):
    """Test that deleting a non-existent row raises error."""
    table_id = setup_table([{"name": "name", "type": "string"}])
    with pytest.raises(InvalidArgumentsError, match="does not exist"):
        await delete_row(db_queue, table_id, 999)


async def test_boolean_roundtrip(db_queue, setup_table):
    """Test that boolean values roundtrip correctly (True -> 1 -> True)."""
    table_id = setup_table([{"name": "active", "type": "boolean"}])
    row_id = await insert_row(db_queue, table_id, {"active": True})

    rows = await get_rows(db_queue, table_id, {}, 0, 100)
    assert rows[0]["active"] is True

    await update_row(db_queue, table_id, row_id, {"active": False})
    rows = await get_rows(db_queue, table_id, {}, 0, 100)
    assert rows[0]["active"] is False
