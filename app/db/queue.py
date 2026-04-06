"""Async database queue that serializes all database operations."""

import asyncio
import sqlite3
from typing import Any, Callable


class DatabaseQueue:
    """Serializes database operations through an asyncio queue.

    All database operations are submitted as callables and executed
    sequentially by a background worker task, ensuring no concurrent
    access to the SQLite connection.
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        """Initialize the database queue.

        Args:
            conn: The SQLite connection to use for all operations.
        """
        self._conn = conn
        self._queue: asyncio.Queue[tuple[Callable[..., Any], asyncio.Future[Any]]] = (
            asyncio.Queue()
        )
        self._worker_task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Start the background worker that processes queued operations."""
        self._worker_task = asyncio.create_task(self._worker())

    async def stop(self) -> None:
        """Stop the background worker task."""
        if self._worker_task is not None:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
            self._worker_task = None

    async def execute(self, fn: Callable[..., Any], *args: Any) -> Any:
        """Submit a callable for execution against the database connection.

        The callable receives the connection as its first argument,
        followed by any additional positional arguments.

        Args:
            fn: A callable that takes a sqlite3.Connection as first arg.
            *args: Additional arguments to pass to the callable.

        Returns:
            The return value of the callable.

        Raises:
            Exception: Any exception raised by the callable is propagated.
        """
        loop = asyncio.get_running_loop()
        future: asyncio.Future[Any] = loop.create_future()
        await self._queue.put((lambda c, f=fn, a=args: f(c, *a), future))
        return await future

    async def _worker(self) -> None:
        """Background worker that processes operations from the queue."""
        while True:
            fn, future = await self._queue.get()
            try:
                result = fn(self._conn)
                future.set_result(result)
            except Exception as exc:
                future.set_exception(exc)
