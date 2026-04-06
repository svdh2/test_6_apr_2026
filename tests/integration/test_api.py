"""Comprehensive integration tests for the Dynamic Table API."""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture
def client():
    """Create a fresh test client with a temporary database."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    os.environ["DB_PATH"] = db_path
    try:
        with TestClient(app) as c:
            yield c
    finally:
        os.environ.pop("DB_PATH", None)
        try:
            os.unlink(db_path)
        except OSError:
            pass


# ============================================================
# POST /tables
# ============================================================


class TestPostTables:
    """Tests for the POST /tables endpoint."""

    def test_create_table_success(self, client):
        """Test successful table creation returns 201 with table_id."""
        resp = client.post(
            "/tables",
            json={
                "name": "people",
                "columns": [
                    {"name": "name", "type": "string"},
                    {"name": "age", "type": "number"},
                ],
            },
        )
        assert resp.status_code == 201
        assert "table_id" in resp.json()

    def test_create_table_duplicate_name(self, client):
        """Test duplicate table name returns 400."""
        client.post(
            "/tables",
            json={"name": "dup", "columns": [{"name": "c", "type": "string"}]},
        )
        resp = client.post(
            "/tables",
            json={"name": "dup", "columns": [{"name": "c", "type": "string"}]},
        )
        assert resp.status_code == 400
        assert "already exists" in resp.json()["detail"]

    def test_create_table_duplicate_columns(self, client):
        """Test duplicate column names in request returns 400."""
        resp = client.post(
            "/tables",
            json={
                "name": "t",
                "columns": [
                    {"name": "c", "type": "string"},
                    {"name": "c", "type": "number"},
                ],
            },
        )
        assert resp.status_code == 400
        assert "Duplicate" in resp.json()["detail"]

    def test_create_table_invalid_type(self, client):
        """Test invalid column type returns 400."""
        resp = client.post(
            "/tables",
            json={"name": "t", "columns": [{"name": "c", "type": "invalid"}]},
        )
        assert resp.status_code == 400

    def test_create_table_invalid_column_name(self, client):
        """Test invalid column name (with special chars) returns 422."""
        resp = client.post(
            "/tables",
            json={
                "name": "t",
                "columns": [{"name": "bad-name", "type": "string"}],
            },
        )
        assert resp.status_code == 422

    def test_create_table_empty_columns(self, client):
        """Test creating a table with empty columns list succeeds."""
        resp = client.post(
            "/tables", json={"name": "empty", "columns": []}
        )
        # Empty columns is allowed (no validation says otherwise)
        assert resp.status_code == 201

    def test_create_table_column_limit(self, client):
        """Test that 500 columns works but 501 fails."""
        cols_500 = [{"name": f"c{i}", "type": "string"} for i in range(500)]
        resp = client.post(
            "/tables", json={"name": "limit_ok", "columns": cols_500}
        )
        assert resp.status_code == 201

        cols_501 = [{"name": f"c{i}", "type": "string"} for i in range(501)]
        resp = client.post(
            "/tables", json={"name": "limit_fail", "columns": cols_501}
        )
        assert resp.status_code == 400
        assert "500" in resp.json()["detail"]

    def test_create_table_all_column_types(self, client):
        """Test creating a table with all three column types."""
        resp = client.post(
            "/tables",
            json={
                "name": "all_types",
                "columns": [
                    {"name": "s", "type": "string"},
                    {"name": "n", "type": "number"},
                    {"name": "b", "type": "boolean"},
                ],
            },
        )
        assert resp.status_code == 201


# ============================================================
# PATCH /tables/{table_id}/schema
# ============================================================


class TestPatchSchema:
    """Tests for the PATCH /tables/{table_id}/schema endpoint."""

    def _create_table(self, client, name="test", columns=None):
        if columns is None:
            columns = [{"name": "a", "type": "string"}]
        resp = client.post("/tables", json={"name": name, "columns": columns})
        return resp.json()["table_id"]

    def test_add_columns(self, client):
        """Test adding columns to an existing table."""
        table_id = self._create_table(client)
        resp = client.patch(
            f"/tables/{table_id}/schema",
            json={
                "add_columns": [{"name": "b", "type": "number"}],
                "remove_columns": [],
            },
        )
        assert resp.status_code == 200

    def test_remove_columns(self, client):
        """Test removing columns from a table."""
        table_id = self._create_table(
            client,
            columns=[
                {"name": "a", "type": "string"},
                {"name": "b", "type": "number"},
            ],
        )
        resp = client.patch(
            f"/tables/{table_id}/schema",
            json={"add_columns": [], "remove_columns": ["b"]},
        )
        assert resp.status_code == 200

    def test_add_and_remove_combined(self, client):
        """Test adding and removing columns in a single request."""
        table_id = self._create_table(client)
        resp = client.patch(
            f"/tables/{table_id}/schema",
            json={
                "add_columns": [{"name": "b", "type": "number"}],
                "remove_columns": ["a"],
            },
        )
        assert resp.status_code == 200

    def test_add_existing_column_fails(self, client):
        """Test that adding a column with existing name returns 400."""
        table_id = self._create_table(client)
        resp = client.patch(
            f"/tables/{table_id}/schema",
            json={
                "add_columns": [{"name": "a", "type": "string"}],
                "remove_columns": [],
            },
        )
        assert resp.status_code == 400
        assert "already exists" in resp.json()["detail"]

    def test_remove_nonexistent_column_fails(self, client):
        """Test that removing a non-existent column returns 400."""
        table_id = self._create_table(client)
        resp = client.patch(
            f"/tables/{table_id}/schema",
            json={"add_columns": [], "remove_columns": ["nonexistent"]},
        )
        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]

    def test_nonexistent_table_fails(self, client):
        """Test that schema update on non-existent table returns 400."""
        resp = client.patch(
            "/tables/999/schema",
            json={
                "add_columns": [{"name": "a", "type": "string"}],
                "remove_columns": [],
            },
        )
        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]


# ============================================================
# POST /tables/{table_id}/rows
# ============================================================


class TestPostRows:
    """Tests for the POST /tables/{table_id}/rows endpoint."""

    def _create_table(self, client, columns=None):
        if columns is None:
            columns = [
                {"name": "name", "type": "string"},
                {"name": "age", "type": "number"},
            ]
        resp = client.post(
            "/tables", json={"name": "test", "columns": columns}
        )
        return resp.json()["table_id"]

    def test_insert_row_success(self, client):
        """Test successful row insertion returns 201 with row_id."""
        table_id = self._create_table(client)
        resp = client.post(
            f"/tables/{table_id}/rows", json={"name": "Alice", "age": 30}
        )
        assert resp.status_code == 201
        assert "row_id" in resp.json()

    def test_insert_row_invalid_column(self, client):
        """Test inserting with non-existent column returns 400."""
        table_id = self._create_table(client)
        resp = client.post(
            f"/tables/{table_id}/rows", json={"nonexistent": "value"}
        )
        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]

    def test_insert_row_wrong_string_type(self, client):
        """Test wrong type for string column returns 400."""
        table_id = self._create_table(client)
        resp = client.post(
            f"/tables/{table_id}/rows", json={"name": 123, "age": 30}
        )
        assert resp.status_code == 400
        assert "Invalid type" in resp.json()["detail"]

    def test_insert_row_wrong_number_type(self, client):
        """Test wrong type for number column returns 400."""
        table_id = self._create_table(client)
        resp = client.post(
            f"/tables/{table_id}/rows", json={"name": "Alice", "age": "thirty"}
        )
        assert resp.status_code == 400
        assert "Invalid type" in resp.json()["detail"]

    def test_insert_row_wrong_boolean_type(self, client):
        """Test wrong type for boolean column returns 400."""
        table_id = self._create_table(
            client,
            columns=[{"name": "active", "type": "boolean"}],
        )
        resp = client.post(
            f"/tables/{table_id}/rows", json={"active": "yes"}
        )
        assert resp.status_code == 400
        assert "Invalid type" in resp.json()["detail"]

    def test_insert_row_nonexistent_table(self, client):
        """Test inserting into non-existent table returns 400."""
        resp = client.post("/tables/999/rows", json={"name": "Alice"})
        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]

    def test_insert_row_boolean_stored_as_int(self, client):
        """Test that boolean True is not rejected as 'number' type."""
        table_id = self._create_table(
            client, columns=[{"name": "age", "type": "number"}]
        )
        # Python bool is a subclass of int, so we must reject it for number columns
        resp = client.post(
            f"/tables/{table_id}/rows", json={"age": True}
        )
        assert resp.status_code == 400


# ============================================================
# GET /tables/{table_id}/rows
# ============================================================


class TestGetRows:
    """Tests for the GET /tables/{table_id}/rows endpoint."""

    def _setup(self, client):
        resp = client.post(
            "/tables",
            json={
                "name": "people",
                "columns": [
                    {"name": "name", "type": "string"},
                    {"name": "age", "type": "number"},
                    {"name": "active", "type": "boolean"},
                ],
            },
        )
        table_id = resp.json()["table_id"]
        client.post(
            f"/tables/{table_id}/rows",
            json={"name": "Alice", "age": 30, "active": True},
        )
        client.post(
            f"/tables/{table_id}/rows",
            json={"name": "Bob", "age": 25, "active": False},
        )
        return table_id

    def test_get_rows_no_filters(self, client):
        """Test getting all rows without filters."""
        table_id = self._setup(client)
        resp = client.get(f"/tables/{table_id}/rows")
        assert resp.status_code == 200
        rows = resp.json()["rows"]
        assert len(rows) == 2

    def test_get_rows_with_string_filter(self, client):
        """Test filtering rows by string column."""
        table_id = self._setup(client)
        resp = client.get(f"/tables/{table_id}/rows?name=Alice")
        assert resp.status_code == 200
        rows = resp.json()["rows"]
        assert len(rows) == 1
        assert rows[0]["name"] == "Alice"

    def test_get_rows_with_pagination(self, client):
        """Test pagination with offset and limit."""
        table_id = self._setup(client)
        resp = client.get(f"/tables/{table_id}/rows?offset=0&limit=1")
        assert resp.status_code == 200
        rows = resp.json()["rows"]
        assert len(rows) == 1

    def test_get_rows_offset_beyond_total(self, client):
        """Test that offset beyond total rows returns empty list."""
        table_id = self._setup(client)
        resp = client.get(f"/tables/{table_id}/rows?offset=100")
        assert resp.status_code == 200
        assert len(resp.json()["rows"]) == 0

    def test_get_rows_nonexistent_table(self, client):
        """Test getting rows from non-existent table returns 400."""
        resp = client.get("/tables/999/rows")
        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]

    def test_get_rows_boolean_values_are_bool(self, client):
        """Test that boolean column values are returned as true/false."""
        table_id = self._setup(client)
        resp = client.get(f"/tables/{table_id}/rows")
        rows = resp.json()["rows"]
        for row in rows:
            assert isinstance(row["active"], bool)

    def test_get_rows_no_internal_prefixes(self, client):
        """Test that no col_ or data_table_ prefixes leak into responses."""
        table_id = self._setup(client)
        resp = client.get(f"/tables/{table_id}/rows")
        import json

        text = json.dumps(resp.json())
        assert "col_" not in text
        assert "data_table_" not in text

    def test_get_rows_filter_nonexistent_column(self, client):
        """Test filtering on non-existent column returns 400."""
        table_id = self._setup(client)
        resp = client.get(f"/tables/{table_id}/rows?nonexistent=value")
        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]


# ============================================================
# PUT /tables/{table_id}/rows/{row_id}
# ============================================================


class TestPutRows:
    """Tests for the PUT /tables/{table_id}/rows/{row_id} endpoint."""

    def _setup(self, client):
        resp = client.post(
            "/tables",
            json={
                "name": "people",
                "columns": [
                    {"name": "name", "type": "string"},
                    {"name": "age", "type": "number"},
                ],
            },
        )
        table_id = resp.json()["table_id"]
        resp = client.post(
            f"/tables/{table_id}/rows",
            json={"name": "Alice", "age": 30},
        )
        row_id = resp.json()["row_id"]
        return table_id, row_id

    def test_update_row_success(self, client):
        """Test successful partial row update."""
        table_id, row_id = self._setup(client)
        resp = client.put(
            f"/tables/{table_id}/rows/{row_id}",
            json={"name": "Alice Updated"},
        )
        assert resp.status_code == 200

        # Verify the update
        resp = client.get(f"/tables/{table_id}/rows")
        assert resp.json()["rows"][0]["name"] == "Alice Updated"
        assert resp.json()["rows"][0]["age"] == 30.0  # Unchanged

    def test_update_nonexistent_row(self, client):
        """Test updating non-existent row returns 400."""
        table_id, _ = self._setup(client)
        resp = client.put(
            f"/tables/{table_id}/rows/99999",
            json={"name": "Nobody"},
        )
        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]

    def test_update_nonexistent_table(self, client):
        """Test updating row in non-existent table returns 400."""
        resp = client.put("/tables/999/rows/1", json={"name": "Nobody"})
        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]

    def test_update_wrong_type(self, client):
        """Test updating with wrong type returns 400."""
        table_id, row_id = self._setup(client)
        resp = client.put(
            f"/tables/{table_id}/rows/{row_id}",
            json={"age": "not_a_number"},
        )
        assert resp.status_code == 400
        assert "Invalid type" in resp.json()["detail"]


# ============================================================
# DELETE /tables/{table_id}/rows/{row_id}
# ============================================================


class TestDeleteRows:
    """Tests for the DELETE /tables/{table_id}/rows/{row_id} endpoint."""

    def _setup(self, client):
        resp = client.post(
            "/tables",
            json={
                "name": "people",
                "columns": [{"name": "name", "type": "string"}],
            },
        )
        table_id = resp.json()["table_id"]
        resp = client.post(
            f"/tables/{table_id}/rows", json={"name": "Alice"}
        )
        row_id = resp.json()["row_id"]
        return table_id, row_id

    def test_delete_row_success(self, client):
        """Test successful row deletion."""
        table_id, row_id = self._setup(client)
        resp = client.delete(f"/tables/{table_id}/rows/{row_id}")
        assert resp.status_code == 200

        # Verify deletion
        resp = client.get(f"/tables/{table_id}/rows")
        assert len(resp.json()["rows"]) == 0

    def test_delete_nonexistent_row(self, client):
        """Test deleting non-existent row returns 400."""
        table_id, _ = self._setup(client)
        resp = client.delete(f"/tables/{table_id}/rows/99999")
        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]

    def test_delete_nonexistent_table(self, client):
        """Test deleting row from non-existent table returns 400."""
        resp = client.delete("/tables/999/rows/1")
        assert resp.status_code == 400
        assert "does not exist" in resp.json()["detail"]


# ============================================================
# Multi-step workflows
# ============================================================


class TestMultiStepWorkflows:
    """Tests for complex multi-step workflows."""

    def test_create_insert_add_column_query(self, client):
        """Test: create -> insert -> add column -> query (new col is null) -> insert with new col -> query."""
        # Create table
        resp = client.post(
            "/tables",
            json={
                "name": "workflow",
                "columns": [{"name": "name", "type": "string"}],
            },
        )
        table_id = resp.json()["table_id"]

        # Insert row before schema change
        resp = client.post(
            f"/tables/{table_id}/rows", json={"name": "Alice"}
        )
        assert resp.status_code == 201

        # Add column
        resp = client.patch(
            f"/tables/{table_id}/schema",
            json={
                "add_columns": [{"name": "email", "type": "string"}],
                "remove_columns": [],
            },
        )
        assert resp.status_code == 200

        # Query - old row should have null for new column
        resp = client.get(f"/tables/{table_id}/rows")
        rows = resp.json()["rows"]
        assert rows[0]["email"] is None
        assert rows[0]["name"] == "Alice"

        # Insert new row with new column
        resp = client.post(
            f"/tables/{table_id}/rows",
            json={"name": "Bob", "email": "bob@example.com"},
        )
        assert resp.status_code == 201

        # Query all rows
        resp = client.get(f"/tables/{table_id}/rows")
        rows = resp.json()["rows"]
        assert len(rows) == 2

    def test_full_crud_lifecycle(self, client):
        """Test complete CRUD lifecycle: create -> insert -> update -> delete."""
        # Create
        resp = client.post(
            "/tables",
            json={
                "name": "lifecycle",
                "columns": [
                    {"name": "name", "type": "string"},
                    {"name": "score", "type": "number"},
                    {"name": "active", "type": "boolean"},
                ],
            },
        )
        table_id = resp.json()["table_id"]

        # Insert
        resp = client.post(
            f"/tables/{table_id}/rows",
            json={"name": "Alice", "score": 95.5, "active": True},
        )
        row_id = resp.json()["row_id"]

        # Read
        resp = client.get(f"/tables/{table_id}/rows")
        rows = resp.json()["rows"]
        assert len(rows) == 1
        assert rows[0]["name"] == "Alice"
        assert rows[0]["score"] == 95.5
        assert rows[0]["active"] is True

        # Update
        resp = client.put(
            f"/tables/{table_id}/rows/{row_id}",
            json={"score": 98.0, "active": False},
        )
        assert resp.status_code == 200

        # Read after update
        resp = client.get(f"/tables/{table_id}/rows")
        row = resp.json()["rows"][0]
        assert row["name"] == "Alice"  # Unchanged
        assert row["score"] == 98.0
        assert row["active"] is False

        # Delete
        resp = client.delete(f"/tables/{table_id}/rows/{row_id}")
        assert resp.status_code == 200

        # Read after delete
        resp = client.get(f"/tables/{table_id}/rows")
        assert len(resp.json()["rows"]) == 0

    def test_schema_modify_then_crud(self, client):
        """Test: create -> modify schema -> insert -> query -> update -> delete."""
        # Create table
        resp = client.post(
            "/tables",
            json={
                "name": "evolving",
                "columns": [
                    {"name": "name", "type": "string"},
                    {"name": "temp", "type": "string"},
                ],
            },
        )
        table_id = resp.json()["table_id"]

        # Modify schema: add age, remove temp
        resp = client.patch(
            f"/tables/{table_id}/schema",
            json={
                "add_columns": [{"name": "age", "type": "number"}],
                "remove_columns": ["temp"],
            },
        )
        assert resp.status_code == 200

        # Insert with new schema
        resp = client.post(
            f"/tables/{table_id}/rows",
            json={"name": "Alice", "age": 30},
        )
        assert resp.status_code == 201
        row_id = resp.json()["row_id"]

        # Query
        resp = client.get(f"/tables/{table_id}/rows")
        row = resp.json()["rows"][0]
        assert "temp" not in row
        assert row["name"] == "Alice"
        assert row["age"] == 30.0

        # Update
        client.put(
            f"/tables/{table_id}/rows/{row_id}",
            json={"age": 31},
        )

        # Delete
        client.delete(f"/tables/{table_id}/rows/{row_id}")
        resp = client.get(f"/tables/{table_id}/rows")
        assert len(resp.json()["rows"]) == 0
