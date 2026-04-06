"""Unit tests for table service."""

import pytest

from app.db.data_tables import TYPE_MAP
from app.exceptions import InvalidArgumentsError
from app.services.table_service import create_table


async def test_create_table_success(db_queue):
    """Test successful table creation."""
    table_id = await create_table(
        db_queue,
        "people",
        [
            {"name": "name", "type": "string"},
            {"name": "age", "type": "number"},
        ],
    )
    assert table_id == 1


async def test_create_table_duplicate_name(db_queue):
    """Test that duplicate table name raises InvalidArgumentsError."""
    await create_table(db_queue, "dup", [{"name": "c", "type": "string"}])
    with pytest.raises(InvalidArgumentsError, match="already exists"):
        await create_table(db_queue, "dup", [{"name": "c", "type": "string"}])


async def test_create_table_duplicate_columns(db_queue):
    """Test that duplicate column names in request raise error."""
    with pytest.raises(InvalidArgumentsError, match="Duplicate column names"):
        await create_table(
            db_queue,
            "t",
            [
                {"name": "c", "type": "string"},
                {"name": "c", "type": "number"},
            ],
        )


async def test_create_table_invalid_type(db_queue):
    """Test that invalid column type raises error."""
    with pytest.raises(InvalidArgumentsError, match="Invalid column type"):
        await create_table(
            db_queue,
            "t",
            [{"name": "c", "type": "invalid"}],
        )


async def test_create_table_column_limit(db_queue):
    """Test that exceeding 500 columns raises error."""
    columns = [{"name": f"c{i}", "type": "string"} for i in range(501)]
    with pytest.raises(InvalidArgumentsError, match="500"):
        await create_table(db_queue, "big", columns)


async def test_create_table_creates_data_table(db_queue, db_connection):
    """Test that the actual data table is created in SQLite."""
    table_id = await create_table(
        db_queue,
        "test_table",
        [
            {"name": "name", "type": "string"},
            {"name": "active", "type": "boolean"},
        ],
    )
    # Verify the data table exists
    tables = db_connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (f"data_table_{table_id}",),
    ).fetchall()
    assert len(tables) == 1

    # Verify columns exist
    info = db_connection.execute(
        f"PRAGMA table_info(data_table_{table_id})"
    ).fetchall()
    col_names = {row[1] for row in info}
    assert "__row_id__" in col_names
    assert "col_name" in col_names
    assert "col_active" in col_names
