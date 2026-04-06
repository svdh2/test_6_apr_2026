"""API route definitions for the Dynamic Table API."""

from typing import Any

from fastapi import APIRouter, Query, Request
from starlette.responses import JSONResponse

from app.api.models import (
    CreateTableRequest,
    CreateTableResponse,
    GetRowsResponse,
    InsertRowResponse,
    StatusResponse,
    UpdateSchemaRequest,
)
from app.services.row_service import (
    delete_row,
    get_rows,
    insert_row,
    update_row,
)
from app.services.table_service import create_table, update_schema

router = APIRouter()


@router.post("/tables", response_model=CreateTableResponse, status_code=201)
async def post_tables(request: Request, body: CreateTableRequest) -> JSONResponse:
    """Create a new table with the given schema.

    Args:
        request: The FastAPI request (used to access app state).
        body: The table creation request body.

    Returns:
        JSON response with the new table_id.
    """
    db_queue = request.app.state.db_queue
    table_id = await create_table(
        db_queue,
        body.name,
        [{"name": c.name, "type": c.type} for c in body.columns],
    )
    return JSONResponse(
        status_code=201,
        content={"table_id": table_id},
    )


@router.post(
    "/tables/{table_id}/rows",
    response_model=InsertRowResponse,
    status_code=201,
)
async def post_rows(
    request: Request,
    table_id: int,
    body: dict[str, Any],
) -> JSONResponse:
    """Insert a row into a table.

    Args:
        request: The FastAPI request.
        table_id: The table ID from the URL path.
        body: Dict mapping column names to values.

    Returns:
        JSON response with the new row_id.
    """
    db_queue = request.app.state.db_queue
    row_id = await insert_row(db_queue, table_id, body)
    return JSONResponse(
        status_code=201,
        content={"row_id": row_id},
    )


@router.get(
    "/tables/{table_id}/rows",
    response_model=GetRowsResponse,
)
async def get_table_rows(
    request: Request,
    table_id: int,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1),
) -> dict[str, Any]:
    """Get rows from a table with optional filtering and pagination.

    All query parameters other than offset and limit are treated as filters.

    Args:
        request: The FastAPI request.
        table_id: The table ID from the URL path.
        offset: Number of rows to skip.
        limit: Maximum number of rows to return.

    Returns:
        Dict with 'rows' key containing list of row dicts.
    """
    db_queue = request.app.state.db_queue

    # Extract filter params (everything except offset, limit)
    filters: dict[str, str] = {}
    for key, value in request.query_params.items():
        if key not in ("offset", "limit"):
            filters[key] = value

    rows = await get_rows(db_queue, table_id, filters, offset, limit)
    return {"rows": rows}


@router.put(
    "/tables/{table_id}/rows/{row_id}",
    response_model=StatusResponse,
)
async def put_row(
    request: Request,
    table_id: int,
    row_id: int,
    body: dict[str, Any],
) -> dict[str, str]:
    """Update a row in a table.

    Args:
        request: The FastAPI request.
        table_id: The table ID from the URL path.
        row_id: The row ID from the URL path.
        body: Dict mapping column names to new values.

    Returns:
        Status response.
    """
    db_queue = request.app.state.db_queue
    await update_row(db_queue, table_id, row_id, body)
    return {"status": "updated"}


@router.delete(
    "/tables/{table_id}/rows/{row_id}",
    response_model=StatusResponse,
)
async def delete_table_row(
    request: Request,
    table_id: int,
    row_id: int,
) -> dict[str, str]:
    """Delete a row from a table.

    Args:
        request: The FastAPI request.
        table_id: The table ID from the URL path.
        row_id: The row ID from the URL path.

    Returns:
        Status response.
    """
    db_queue = request.app.state.db_queue
    await delete_row(db_queue, table_id, row_id)
    return {"status": "deleted"}


@router.patch(
    "/tables/{table_id}/schema",
    response_model=StatusResponse,
)
async def patch_table_schema(
    request: Request,
    table_id: int,
    body: UpdateSchemaRequest,
) -> dict[str, str]:
    """Modify a table's schema by adding and/or removing columns.

    Args:
        request: The FastAPI request.
        table_id: The table ID from the URL path.
        body: The schema update request body.

    Returns:
        Status response.
    """
    db_queue = request.app.state.db_queue
    await update_schema(
        db_queue,
        table_id,
        [{"name": c.name, "type": c.type} for c in body.add_columns],
        body.remove_columns,
    )
    return {"status": "updated"}
