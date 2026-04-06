"""API route definitions for the Dynamic Table API."""

from fastapi import APIRouter, Request
from starlette.responses import JSONResponse

from app.api.models import CreateTableRequest, CreateTableResponse
from app.services.table_service import create_table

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
