"""Pydantic request and response models for the Dynamic Table API."""

import re
from typing import Any

from pydantic import BaseModel, RootModel, field_validator

COLUMN_NAME_PATTERN = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


class ColumnDefinition(BaseModel):
    """A column definition with name and type.

    Attributes:
        name: Column name matching ^[a-zA-Z_][a-zA-Z0-9_]*$.
        type: Column type, one of 'string', 'number', 'boolean'.
    """

    name: str
    type: str

    @field_validator("name")
    @classmethod
    def validate_column_name(cls, v: str) -> str:
        """Validate that the column name matches the allowed pattern."""
        if not COLUMN_NAME_PATTERN.match(v):
            raise ValueError(
                f"Column name '{v}' must match pattern ^[a-zA-Z_][a-zA-Z0-9_]*$"
            )
        return v


class CreateTableRequest(BaseModel):
    """Request body for POST /tables.

    Attributes:
        name: The table name.
        columns: List of column definitions.
    """

    name: str
    columns: list[ColumnDefinition]


class CreateTableResponse(BaseModel):
    """Response body for POST /tables.

    Attributes:
        table_id: The ID of the newly created table.
    """

    table_id: int


class UpdateSchemaRequest(BaseModel):
    """Request body for PATCH /tables/{table_id}/schema.

    Attributes:
        add_columns: Columns to add to the table.
        remove_columns: Column names to remove from the table.
    """

    add_columns: list[ColumnDefinition] = []
    remove_columns: list[str] = []


class StatusResponse(BaseModel):
    """Generic status response.

    Attributes:
        status: A status message string.
    """

    status: str


class InsertRowRequest(RootModel[dict[str, Any]]):
    """Request body for POST /tables/{table_id}/rows.

    A dict mapping column names to values.
    """

    pass


class InsertRowResponse(BaseModel):
    """Response body for POST /tables/{table_id}/rows.

    Attributes:
        row_id: The ID of the newly inserted row.
    """

    row_id: int


class GetRowsResponse(BaseModel):
    """Response body for GET /tables/{table_id}/rows.

    Attributes:
        rows: List of row dicts with column names as keys.
    """

    rows: list[dict[str, Any]]
