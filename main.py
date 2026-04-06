"""FastAPI application entry point for the Dynamic Table API."""

import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.db.connection import create_connection
from app.db.metadata import initialize_metadata
from app.db.queue import DatabaseQueue
from app.exceptions import InvalidArgumentsError


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Manage application lifecycle: init DB and start queue on startup, stop on shutdown."""
    db_path = os.environ.get("DB_PATH", "data.db")
    conn = create_connection(db_path)
    initialize_metadata(conn)
    db_queue = DatabaseQueue(conn)
    await db_queue.start()
    app.state.db_queue = db_queue
    app.state.db_conn = conn
    yield
    await db_queue.stop()
    conn.close()


app = FastAPI(title="Dynamic Table API", lifespan=lifespan)


@app.exception_handler(InvalidArgumentsError)
async def invalid_arguments_handler(
    request: object, exc: InvalidArgumentsError
) -> JSONResponse:
    """Handle InvalidArgumentsError by returning a 400 response."""
    return JSONResponse(
        status_code=400,
        content={"detail": exc.message},
    )


app.include_router(router)
