"""Unit tests for table service."""

import pytest

from app.db.data_tables import TYPE_MAP
from app.exceptions import InvalidArgumentsError
from app.services.table_service import create_table, update_schema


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


async def test_update_schema_add_single_column(db_queue, db_connection):
    """Test adding a single column to an existing table."""
    table_id = await create_table(
        db_queue, "t", [{"name": "a", "type": "string"}]
    )
    await update_schema(
        db_queue, table_id, [{"name": "b", "type": "number"}], []
    )
    info = db_connection.execute(
        f"PRAGMA table_info(data_table_{table_id})"
    ).fetchall()
    col_names = {row[1] for row in info}
    assert "col_b" in col_names


async def test_update_schema_add_multiple_columns(db_queue, db_connection):
    """Test adding multiple columns at once."""
    table_id = await create_table(
        db_queue, "t", [{"name": "a", "type": "string"}]
    )
    await update_schema(
        db_queue,
        table_id,
        [
            {"name": "b", "type": "number"},
            {"name": "c", "type": "boolean"},
        ],
        [],
    )
    info = db_connection.execute(
        f"PRAGMA table_info(data_table_{table_id})"
    ).fetchall()
    col_names = {row[1] for row in info}
    assert "col_b" in col_names
    assert "col_c" in col_names


async def test_update_schema_remove_column(db_queue, db_connection):
    """Test removing a column from a table."""
    table_id = await create_table(
        db_queue,
        "t",
        [{"name": "a", "type": "string"}, {"name": "b", "type": "number"}],
    )
    await update_schema(db_queue, table_id, [], ["b"])
    info = db_connection.execute(
        f"PRAGMA table_info(data_table_{table_id})"
    ).fetchall()
    col_names = {row[1] for row in info}
    assert "col_b" not in col_names
    assert "col_a" in col_names


async def test_update_schema_add_and_remove(db_queue, db_connection):
    """Test adding and removing columns in the same request."""
    table_id = await create_table(
        db_queue, "t", [{"name": "a", "type": "string"}]
    )
    await update_schema(
        db_queue, table_id, [{"name": "b", "type": "number"}], ["a"]
    )
    info = db_connection.execute(
        f"PRAGMA table_info(data_table_{table_id})"
    ).fetchall()
    col_names = {row[1] for row in info}
    assert "col_a" not in col_names
    assert "col_b" in col_names


async def test_update_schema_duplicate_add_names(db_queue):
    """Test that duplicate names in add_columns raises error."""
    table_id = await create_table(
        db_queue, "t", [{"name": "a", "type": "string"}]
    )
    with pytest.raises(InvalidArgumentsError, match="Duplicate"):
        await update_schema(
            db_queue,
            table_id,
            [
                {"name": "b", "type": "string"},
                {"name": "b", "type": "number"},
            ],
            [],
        )


async def test_update_schema_add_existing_column(db_queue):
    """Test that adding an existing column name raises error."""
    table_id = await create_table(
        db_queue, "t", [{"name": "a", "type": "string"}]
    )
    with pytest.raises(InvalidArgumentsError, match="already exists"):
        await update_schema(
            db_queue, table_id, [{"name": "a", "type": "string"}], []
        )


async def test_update_schema_remove_nonexistent_column(db_queue):
    """Test that removing a non-existent column raises error."""
    table_id = await create_table(
        db_queue, "t", [{"name": "a", "type": "string"}]
    )
    with pytest.raises(InvalidArgumentsError, match="does not exist"):
        await update_schema(db_queue, table_id, [], ["nonexistent"])


async def test_update_schema_column_limit(db_queue):
    """Test that exceeding column limit during schema update raises error."""
    cols = [{"name": f"c{i}", "type": "string"} for i in range(499)]
    table_id = await create_table(db_queue, "t", cols)
    with pytest.raises(InvalidArgumentsError, match="500"):
        await update_schema(
            db_queue,
            table_id,
            [
                {"name": "extra1", "type": "string"},
                {"name": "extra2", "type": "string"},
            ],
            [],
        )


async def test_update_schema_nonexistent_table(db_queue):
    """Test that updating schema of non-existent table raises error."""
    with pytest.raises(InvalidArgumentsError, match="does not exist"):
        await update_schema(
            db_queue, 999, [{"name": "a", "type": "string"}], []
        )
