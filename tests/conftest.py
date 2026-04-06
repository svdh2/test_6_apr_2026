"""Shared test fixtures for the Dynamic Table API."""

import sqlite3
from collections.abc import AsyncGenerator, Generator

import pytest
from fastapi.testclient import TestClient

from app.db.connection import create_connection
from app.db.metadata import initialize_metadata
from app.db.queue import DatabaseQueue
from main import app


@pytest.fixture
def db_connection() -> Generator[sqlite3.Connection]:
    """Create a fresh in-memory SQLite connection with metadata initialized."""
    conn = create_connection(":memory:")
    initialize_metadata(conn)
    yield conn
    conn.close()


@pytest.fixture
async def db_queue(
    db_connection: sqlite3.Connection,
) -> AsyncGenerator[DatabaseQueue]:
    """Create a DatabaseQueue wrapping the test connection."""
    q = DatabaseQueue(db_connection)
    await q.start()
    yield q
    await q.stop()


@pytest.fixture
def test_client() -> Generator[TestClient]:
    """Create a FastAPI TestClient with an in-memory test database."""
    with TestClient(app) as client:
        yield client
