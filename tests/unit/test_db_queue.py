"""Unit tests for DatabaseQueue."""

import asyncio

import pytest

from app.db.connection import create_connection
from app.db.queue import DatabaseQueue


@pytest.fixture
def conn():
    """Create a fresh in-memory SQLite connection."""
    return create_connection(":memory:")


@pytest.mark.asyncio
async def test_execute_returns_result(conn):
    """Test that execute runs a callable and returns the result."""
    q = DatabaseQueue(conn)
    await q.start()
    try:
        result = await q.execute(lambda c: c.execute("SELECT 1").fetchone()[0])
        assert result == 1
    finally:
        await q.stop()


@pytest.mark.asyncio
async def test_execute_multiple_operations_serialized(conn):
    """Test that multiple concurrent execute calls are serialized in FIFO order."""
    q = DatabaseQueue(conn)
    await q.start()
    try:
        conn.execute("CREATE TABLE test_order (val INTEGER)")
        results = []

        async def insert_value(v):
            await q.execute(
                lambda c, v=v: c.execute("INSERT INTO test_order VALUES (?)", (v,))
            )
            results.append(v)

        # Launch multiple concurrent operations
        await asyncio.gather(*[insert_value(i) for i in range(10)])

        # Verify all values were inserted
        rows = conn.execute("SELECT val FROM test_order ORDER BY rowid").fetchall()
        assert len(rows) == 10
        assert [r[0] for r in rows] == list(range(10))
    finally:
        await q.stop()


@pytest.mark.asyncio
async def test_execute_propagates_exceptions(conn):
    """Test that exceptions in callables are propagated to the caller."""
    q = DatabaseQueue(conn)
    await q.start()
    try:
        with pytest.raises(ValueError, match="test error"):
            await q.execute(lambda c: (_ for _ in ()).throw(ValueError("test error")))
    finally:
        await q.stop()


@pytest.mark.asyncio
async def test_start_stop_lifecycle(conn):
    """Test that the queue can be started and stopped cleanly."""
    q = DatabaseQueue(conn)
    await q.start()
    assert q._worker_task is not None
    await q.stop()
    assert q._worker_task is None


@pytest.mark.asyncio
async def test_stop_without_start(conn):
    """Test that stopping without starting does not error."""
    q = DatabaseQueue(conn)
    await q.stop()  # Should not raise


@pytest.mark.asyncio
async def test_execute_with_additional_args(conn):
    """Test that execute passes additional arguments to the callable."""
    q = DatabaseQueue(conn)
    await q.start()
    try:

        def my_fn(c, a, b):
            return a + b

        result = await q.execute(my_fn, 3, 4)
        assert result == 7
    finally:
        await q.stop()
