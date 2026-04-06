# Dynamic Table Management REST API Implementation Plan

## Reference
This implementation plan is based on: [architecture/in_development/dynamic-table-api/DESIGN.md](/home/svdh/code/tmp/test_6_apr_2026/architecture/in_development/dynamic-table-api/DESIGN.md)

## Status Overview
- **Overall Status**: Completed
- **Current Phase**: All phases complete
- **Current Step**: All steps complete
- **Completed Steps**: 10 / 10
- **Last Updated**: 2026-04-06

## How to Use This Plan

### Before Starting: Review Verification Assertions

**IMPORTANT**: Each step includes Verification Assertions that define how to validate successful implementation. Before starting, please:

1. **Review the assertions** for each step
2. **Modify them** if needed to match your environment, testing framework, or requirements
3. **Add more assertions** if you identify additional validation criteria
4. **Ensure they're executable** in your development environment

The implementation agent will run these assertions before marking each step complete, so accurate assertions are critical for smooth progress.

### Starting Implementation

> **Note**: Implementation of this plan should be performed by the **step-implementation agent** located at `.claude/agents/design/implement/step-implementation/AGENT.md`. This specialized agent handles step-by-step implementation with proper validation, testing, and progress tracking.

When you're ready to begin implementation, say:
```
start architecture/in_development/dynamic-table-api/PLAN.md
```

Claude will:
1. Read this implementation plan
2. **Ask your commit preference**:
   - **Automatic commits** (recommended): Commits created automatically after each step
   - **Manual review**: You'll be prompted to review changes before each commit
3. Identify the next step to work on (first Not Started step with satisfied dependencies)
4. Update the step status to In Progress
5. Add the started date
6. Begin implementing according to the step's specifications
7. Write tests as specified in the testing requirements
8. **Run all Verification Assertions** for the step
9. **ONLY IF all assertions pass**: Create git commit (automatically or with your review)
10. Mark the step as Completed
11. Update the status overview and proceed to next step

**Note**: Automatic commits provide better safety and history tracking. Manual review is useful if you want to inspect changes before committing.

**Assertion Failures**: If any assertion fails, the implementation agent will:
- Report which assertion(s) failed and why
- Attempt to fix the issue
- Re-run the assertions
- Only proceed when all assertions pass

### Resuming Implementation
If you need to resume work later, say:
```
resume architecture/in_development/dynamic-table-api/PLAN.md
```

Claude will:
1. Read this implementation plan
2. Check for any In Progress steps and continue with those
3. If no in-progress steps, identify the next Not Started step
4. Continue implementation from where you left off

### Manual Step Selection
To work on a specific step out of order:
```
implement step X.Y from architecture/in_development/dynamic-table-api/PLAN.md
```

Claude will check dependencies and warn if prerequisites aren't met.

## Overview

Implement a REST API that allows users to dynamically create tables with custom schemas, modify those schemas, and perform CRUD operations on row data, all backed by SQLite. The implementation uses FastAPI for the web framework, raw `sqlite3` for database access (no ORM), and an asyncio queue to serialize all database operations.

The plan follows a bottom-up approach: database layer first, then services, then API routes, with tests written alongside each step.

## Code Style & Conventions

- **Language**: Python 3.12+
- **Package Manager**: uv
- **Naming**: snake_case for functions, variables, and file names. PascalCase for classes.
- **Type Hints**: Use type hints on all function signatures.
- **Formatting**: PEP 8, enforced by `ruff format`.
- **Linting**: `ruff` for linting.
- **Imports**: Standard library first, then third-party, then local. Absolute imports from the `app` package.
- **Docstrings**: Google-style docstrings for public functions.
- **SQL Safety**: Always use parameterized queries for values. Always use `col_` prefix for column names and `data_table_` prefix for table names in SQL identifiers. Validate column names against `^[a-zA-Z_][a-zA-Z0-9_]*$`.

## Boundaries

### Always (no approval needed)
- Always validate column types against the allowed set (`string`, `number`, `boolean`) before any schema operation
- Always validate column name uniqueness within a table before creation
- Always validate value types against column definitions before insert or update
- Always use parameterized queries for user-provided values
- Always use the `col_` prefix for user column names in SQL and `data_table_` prefix for table names
- Always wrap multi-step database operations in transactions
- Always validate column names against the regex `^[a-zA-Z_][a-zA-Z0-9_]*$`
- Always run tests before committing

### Ask First (requires human approval)
- Ask before adding new column types beyond string/number/boolean
- Ask before adding authentication or authorization
- Ask before changing the database schema for metadata tables
- Ask before adding new API endpoints beyond the specified ones
- Ask before adding any new dependencies beyond FastAPI and uvicorn

### Never
- Never interpolate user input directly into SQL strings
- Never allow deletion or modification of the `__row_id__` column
- Never expose internal column name prefixes (`col_`) or table name prefixes (`data_table_`) in API responses
- Never allow table or column names that do not match `^[a-zA-Z_][a-zA-Z0-9_]*$`
- Never commit the SQLite database file to version control
- Never store secrets or credentials in source code

## Dependency Visualization

This chart shows the dependencies between implementation steps and their relative complexity.

```mermaid
graph TD
    subgraph Phase1["Phase 1: Foundation"]
        step1_1["Step 1.1: Project Setup & Dependencies<br/>(Small)"]:::small
        step1_2["Step 1.2: Database Connection & Queue<br/>(Medium)"]:::medium
        step1_3["Step 1.3: Metadata Schema & Operations<br/>(Medium)"]:::medium
    end

    subgraph Phase2["Phase 2: Table Management"]
        step2_1["Step 2.1: Exception Classes & Pydantic Models<br/>(Small)"]:::small
        step2_2["Step 2.2: Table Service & POST /tables Endpoint<br/>(Large)"]:::large
    end

    subgraph Phase3["Phase 3: Row CRUD"]
        step3_1["Step 3.1: Data Table DDL & Row DML Operations<br/>(Medium)"]:::medium
        step3_2["Step 3.2: Row Service & Row Endpoints<br/>(Large)"]:::large
    end

    subgraph Phase4["Phase 4: Schema Modification"]
        step4_1["Step 4.1: PATCH /tables Schema Endpoint<br/>(Large)"]:::large
    end

    subgraph Phase5["Phase 5: Polish & Comprehensive Testing"]
        step5_1["Step 5.1: Integration Tests<br/>(Medium)"]:::medium
        step5_2["Step 5.2: Final Polish & Edge Cases<br/>(Small)"]:::small
    end

    step1_1 --> step1_2
    step1_2 --> step1_3
    step1_3 --> step2_1
    step2_1 --> step2_2
    step2_2 --> step3_1
    step3_1 --> step3_2
    step3_2 --> step4_1
    step4_1 --> step5_1
    step5_1 --> step5_2

    classDef small fill:#90EE90,stroke:#333,stroke-width:2px
    classDef medium fill:#FFD700,stroke:#333,stroke-width:2px
    classDef large fill:#FFA500,stroke:#333,stroke-width:2px
```

**Legend**:
- Green = Small (50-200 lines, 1-3 files)
- Yellow = Medium (200-500 lines, 3-7 files)
- Orange = Large (500-1000 lines, 7-15 files)
- Arrows show dependencies (prerequisite -> dependent step)

## Implementation Sequence

### Phase 1: Foundation
**Phase Status**: Not Started

Set up the project structure, dependencies, database connection management, and metadata schema. This phase validates that SQLite works correctly with WAL mode and the async queue pattern.

---

#### Step 1.1: Project Setup and Dependencies
**Status**: ✅ Completed
**Started**: 2026-04-06
**Completed**: 2026-04-06
**PR/Commit**: 242b42a

**Objective**: Set up the project dependencies (FastAPI, uvicorn, pytest, httpx, ruff) and create the package directory structure with `__init__.py` files.

**Scope**:
- Update `pyproject.toml` with all required dependencies
- Create directory structure: `app/`, `app/api/`, `app/services/`, `app/db/`, `tests/`, `tests/unit/`, `tests/integration/`
- Add `__init__.py` files to all packages
- Add `.gitignore` entry for `*.db` SQLite files
- Verify dependencies install correctly

**Implementation Details**:
- Add FastAPI, uvicorn as main dependencies
- Add pytest, httpx, ruff as dev dependencies (use `[project.optional-dependencies]` or `[dependency-groups]` depending on uv convention)
- Use `uv` to install all dependencies
- The `main.py` at project root will later become the FastAPI entry point

**Verification Assertions**:

```
# Assertion 1: Dependencies install without errors
cd /home/svdh/code/tmp/test_6_apr_2026 && uv sync
Expected: Exit code 0, all dependencies installed

# Assertion 2: FastAPI can be imported
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "import fastapi; print(fastapi.__version__)"
Expected: Exit code 0, prints a version number

# Assertion 3: Package structure exists
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "import app; import app.api; import app.services; import app.db"
Expected: Exit code 0, no import errors

# Assertion 4: Pytest can be run (even with no tests yet)
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest --co -q 2>&1 || true
Expected: Exit code 0 or 5 (no tests collected), pytest itself runs without error

# Assertion 5: Ruff is available
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run ruff check app/ --quiet
Expected: Exit code 0, no linting errors
```

**Testing Requirements**:
- No tests for this step; the step validates that the toolchain works
- Verify `uv sync` succeeds
- Verify `uv run pytest` can execute

**Success Criteria**:
- All packages import without errors
- `uv sync` installs dependencies
- Directory structure matches the design document's project structure

**Estimated Size**: Small

**Dependencies**: None

**Implementation Notes**:

---

#### Step 1.2: Database Connection Management and Async Queue
**Status**: ✅ Completed
**Started**: 2026-04-06
**Completed**: 2026-04-06
**PR/Commit**: 1949de2

**Objective**: Implement SQLite connection management with WAL mode and the `DatabaseQueue` class that serializes all database operations through an asyncio queue.

**Scope**:
- Create `app/db/connection.py`: SQLite connection factory with WAL mode, `isolation_level=None`
- Create `app/db/queue.py`: `DatabaseQueue` class with asyncio queue-based operation serializer
- Unit tests for `DatabaseQueue` proving operations serialize correctly

**Implementation Details**:
- `connection.py` should provide a function that creates a `sqlite3.Connection` with WAL mode enabled (`PRAGMA journal_mode=WAL`) and `isolation_level=None` for explicit transaction control
- `DatabaseQueue` class:
  - `__init__`: Creates `asyncio.Queue` and holds the connection
  - `start()`: Spawns background `asyncio.Task` that reads from the queue
  - `stop()`: Cancels the worker task
  - `async execute(fn, *args)`: Submits a callable to the queue, returns result via `asyncio.Future`
  - The worker executes callables synchronously against the connection, sets results on futures
- **Pitfall**: Ensure `isolation_level=None` is set so Python's sqlite3 module does not interfere with explicit transaction management
- **Pitfall**: WAL mode must be set immediately after connection creation

**Verification Assertions**:

```
# Assertion 1: Connection module can be imported
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "from app.db.connection import create_connection"
Expected: Exit code 0, no import errors

# Assertion 2: Queue module can be imported
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "from app.db.queue import DatabaseQueue"
Expected: Exit code 0, no import errors

# Assertion 3: Connection uses WAL mode
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from app.db.connection import create_connection
conn = create_connection(':memory:')
result = conn.execute('PRAGMA journal_mode').fetchone()
print(result[0])
assert result[0] == 'memory' or result[0] == 'wal', f'Expected wal, got {result[0]}'
print('OK')
"
Expected: Exit code 0, prints "OK" (in-memory DB returns "memory" for journal_mode, which is acceptable)

# Assertion 4: DatabaseQueue serializes operations correctly
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
import asyncio
from app.db.queue import DatabaseQueue
from app.db.connection import create_connection

async def test():
    conn = create_connection(':memory:')
    q = DatabaseQueue(conn)
    await q.start()
    result = await q.execute(lambda c: c.execute('SELECT 1').fetchone()[0])
    assert result == 1, f'Expected 1, got {result}'
    await q.stop()
    print('OK')

asyncio.run(test())
"
Expected: Exit code 0, prints "OK"

# Assertion 5: Unit tests pass
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest tests/unit/test_db_queue.py -v
Expected: All tests pass, exit code 0

# Assertion 6: Ruff passes
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run ruff check app/db/ --quiet
Expected: Exit code 0, no lint errors
```

**Testing Requirements**:
- Unit test: `tests/unit/test_db_queue.py`
  - Test that `DatabaseQueue.execute` runs a callable and returns the result
  - Test that multiple concurrent `execute` calls are serialized (FIFO order)
  - Test that exceptions in callables are propagated to the caller
  - Test start/stop lifecycle

**Success Criteria**:
- `DatabaseQueue` can execute arbitrary callables against the connection
- Operations are serialized (no concurrent access to SQLite)
- Exceptions propagate correctly

**Estimated Size**: Medium

**Dependencies**: Requires Step 1.1

**Implementation Notes**:

---

#### Step 1.3: Metadata Schema and Operations
**Status**: ✅ Completed
**Started**: 2026-04-06
**Completed**: 2026-04-06
**PR/Commit**: c7af69d

**Objective**: Implement the metadata tables (`user_tables`, `user_columns`, `user_tables_to_columns`) and the functions to initialize them and perform CRUD operations on metadata.

**Scope**:
- Create `app/db/metadata.py`:
  - `initialize_metadata(conn)`: Creates the three metadata tables if they don't exist
  - `insert_table(conn, name) -> int`: Inserts into `user_tables`, returns table_id
  - `get_table_by_id(conn, table_id) -> dict | None`: Fetches table by ID
  - `get_table_by_name(conn, name) -> dict | None`: Fetches table by name
  - `insert_column(conn, name, type_) -> int`: Inserts into `user_columns`, returns column_id
  - `link_column_to_table(conn, table_id, column_id)`: Inserts into junction table
  - `unlink_column_from_table(conn, table_id, column_id)`: Deletes from junction table
  - `get_columns_for_table(conn, table_id) -> list[dict]`: Returns column definitions for a table
- Unit tests for all metadata operations

**Implementation Details**:
- All functions take a `sqlite3.Connection` as the first argument (allows testing with in-memory DB)
- Use `cursor.lastrowid` to get auto-incremented IDs after INSERT
- The `initialize_metadata` function should be idempotent (uses `CREATE TABLE IF NOT EXISTS`)
- Column type is stored as the user-facing type (`string`, `number`, `boolean`), not the SQLite type
- `get_columns_for_table` joins `user_columns` with `user_tables_to_columns`

**Verification Assertions**:

```
# Assertion 1: Metadata module can be imported
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "from app.db.metadata import initialize_metadata, insert_table, get_table_by_id, get_columns_for_table"
Expected: Exit code 0, no import errors

# Assertion 2: Metadata tables can be initialized
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
import sqlite3
from app.db.metadata import initialize_metadata
conn = sqlite3.connect(':memory:')
initialize_metadata(conn)
tables = conn.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()
names = {t[0] for t in tables}
assert 'user_tables' in names
assert 'user_columns' in names
assert 'user_tables_to_columns' in names
print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 3: Can insert and retrieve a table
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
import sqlite3
from app.db.metadata import initialize_metadata, insert_table, get_table_by_id
conn = sqlite3.connect(':memory:')
initialize_metadata(conn)
table_id = insert_table(conn, 'test_table')
assert table_id == 1
result = get_table_by_id(conn, table_id)
assert result is not None
assert result['name'] == 'test_table'
print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 4: Unit tests pass
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest tests/unit/test_metadata.py -v
Expected: All tests pass, exit code 0

# Assertion 5: Ruff passes
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run ruff check app/db/metadata.py --quiet
Expected: Exit code 0, no lint errors
```

**Testing Requirements**:
- Unit test: `tests/unit/test_metadata.py`
  - Test `initialize_metadata` creates all three tables
  - Test `insert_table` returns auto-incremented ID
  - Test `get_table_by_id` and `get_table_by_name` for existing and non-existing records
  - Test `insert_column` and `link_column_to_table`
  - Test `get_columns_for_table` returns correct columns with their types
  - Test `unlink_column_from_table` removes the link
  - Test that duplicate table names raise IntegrityError

**Success Criteria**:
- All metadata CRUD operations work against in-memory SQLite
- Schema initialization is idempotent
- Foreign key relationships are correct

**Estimated Size**: Medium

**Dependencies**: Requires Step 1.1

**Implementation Notes**:

---

### Phase 2: Table Management
**Phase Status**: Not Started

Implement the table creation endpoint with all validation, Pydantic models, and error handling.

---

#### Step 2.1: Exception Classes and Pydantic Models
**Status**: ✅ Completed
**Started**: 2026-04-06
**Completed**: 2026-04-06
**PR/Commit**: e9800ed

**Objective**: Create the custom exception class and all Pydantic request/response models used by the API.

**Scope**:
- Create `app/exceptions.py`: `InvalidArgumentsError` exception class
- Create `app/api/models.py`: All Pydantic models:
  - `ColumnDefinition` (name: str, type: str)
  - `CreateTableRequest` (name: str, columns: list[ColumnDefinition])
  - `CreateTableResponse` (table_id: int)
  - `UpdateSchemaRequest` (add_columns: list[ColumnDefinition], remove_columns: list[str])
  - `StatusResponse` (status: str)
  - `InsertRowRequest` (root model: dict[str, Any])
  - `InsertRowResponse` (row_id: int)
  - `GetRowsResponse` (rows: list[dict[str, Any]])

**Implementation Details**:
- `InvalidArgumentsError` stores a `message` attribute, used by the exception handler to form the 400 response
- Pydantic models should use appropriate field validators where needed
- `UpdateSchemaRequest` should default both fields to empty lists
- Column name validation regex `^[a-zA-Z_][a-zA-Z0-9_]*$` should be enforced in `ColumnDefinition`

**Verification Assertions**:

```
# Assertion 1: Exception class works
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from app.exceptions import InvalidArgumentsError
e = InvalidArgumentsError('test error')
assert e.message == 'test error'
print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 2: Pydantic models can be instantiated
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from app.api.models import CreateTableRequest, ColumnDefinition, CreateTableResponse
req = CreateTableRequest(name='test', columns=[ColumnDefinition(name='col1', type='string')])
assert req.name == 'test'
resp = CreateTableResponse(table_id=1)
assert resp.table_id == 1
print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 3: Column name validation rejects invalid names
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from pydantic import ValidationError
from app.api.models import ColumnDefinition
try:
    ColumnDefinition(name='invalid-name', type='string')
    assert False, 'Should have raised'
except ValidationError:
    print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 4: Ruff passes
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run ruff check app/exceptions.py app/api/models.py --quiet
Expected: Exit code 0, no lint errors
```

**Testing Requirements**:
- Pydantic validation is self-testing via the assertions above
- No separate unit test file needed for models (they are validated during integration tests)

**Success Criteria**:
- All models serialize/deserialize correctly
- Column name regex validation works on the Pydantic model
- Exception class stores and exposes the message

**Estimated Size**: Small

**Dependencies**: Requires Step 1.1

**Implementation Notes**:

---

#### Step 2.2: Table Service and POST /tables Endpoint
**Status**: ✅ Completed
**Started**: 2026-04-06
**Completed**: 2026-04-06
**PR/Commit**: 0ba6e4a

**Objective**: Implement the table creation business logic in the service layer, the FastAPI application setup with lifespan, the exception handler, and the `POST /tables` endpoint.

**Scope**:
- Create `app/db/data_tables.py` (partial): `create_data_table(conn, table_id, columns)` function that executes `CREATE TABLE` DDL
- Create `app/services/table_service.py`: `create_table(db_queue, name, columns)` function with all validation
- Create `app/api/routes.py` (partial): `POST /tables` route
- Update `main.py`: FastAPI app instance with lifespan (initializes DB, starts queue), exception handler, includes routes
- Create `tests/conftest.py`: Shared test fixtures (in-memory DB, test client)
- Unit tests for table service
- Basic integration test for `POST /tables`

**Implementation Details**:
- **FastAPI lifespan**: Create connection, initialize metadata, create `DatabaseQueue`, start it. On shutdown, stop the queue.
- **Exception handler**: Register `InvalidArgumentsError` handler that returns `JSONResponse(status_code=400, content={"detail": exc.message})`
- **Table service validation** (all must happen before any DB writes):
  - Check no table with same name exists
  - Check no duplicate column names in request
  - Check all column types are valid (`string`, `number`, `boolean`)
  - Check column count does not exceed 500
- **Data table creation**: Build `CREATE TABLE data_table_{id} (__row_id__ INTEGER UNIQUE NOT NULL, col_{name} {mapped_type}, ...)` DDL
- **Type mapping**: `string` -> `TEXT`, `number` -> `REAL`, `boolean` -> `INTEGER`
- **Transaction**: Wrap all metadata inserts + DDL in a single transaction
- **Pitfall**: Table names are NOT used in SQL identifiers; only `data_table_{table_id}` is used
- **Pitfall**: Column names must use `col_` prefix in the data table

**Verification Assertions**:

```
# Assertion 1: FastAPI app starts without error
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from main import app
from fastapi.testclient import TestClient
client = TestClient(app)
print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 2: POST /tables creates a table successfully
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from main import app
from fastapi.testclient import TestClient
client = TestClient(app)
response = client.post('/tables', json={
    'name': 'test_table',
    'columns': [
        {'name': 'col1', 'type': 'string'},
        {'name': 'col2', 'type': 'number'}
    ]
})
assert response.status_code == 201, f'Expected 201, got {response.status_code}: {response.text}'
data = response.json()
assert 'table_id' in data
print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 3: Duplicate table name returns 400
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from main import app
from fastapi.testclient import TestClient
client = TestClient(app)
client.post('/tables', json={'name': 'dup', 'columns': [{'name': 'c', 'type': 'string'}]})
resp = client.post('/tables', json={'name': 'dup', 'columns': [{'name': 'c', 'type': 'string'}]})
assert resp.status_code == 400
assert 'already exists' in resp.json()['detail']
print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 4: Invalid column type returns 400
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from main import app
from fastapi.testclient import TestClient
client = TestClient(app)
resp = client.post('/tables', json={'name': 't', 'columns': [{'name': 'c', 'type': 'invalid'}]})
assert resp.status_code == 400 or resp.status_code == 422
print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 5: Unit tests pass
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest tests/unit/test_table_service.py -v
Expected: All tests pass, exit code 0

# Assertion 6: Ruff passes on all source files
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run ruff check app/ main.py --quiet
Expected: Exit code 0, no lint errors
```

**Testing Requirements**:
- Unit test: `tests/unit/test_table_service.py`
  - Test successful table creation
  - Test duplicate table name raises `InvalidArgumentsError`
  - Test duplicate column names in request raises error
  - Test invalid column type raises error
  - Test column limit (500) enforcement
- Integration test (basic, in `tests/conftest.py` fixtures for now):
  - `POST /tables` returns 201 with `table_id`
  - `POST /tables` with duplicate name returns 400

**Success Criteria**:
- `POST /tables` creates table and returns `table_id`
- All validation errors return 400 with correct messages
- Metadata tables and data table are created in a transaction
- FastAPI app starts and shuts down cleanly

**Estimated Size**: Large

**Dependencies**: Requires Steps 1.2, 1.3, 2.1

**Implementation Notes**:

---

### Phase 3: Row CRUD
**Phase Status**: Not Started

Implement row data operations: insert, get (with filtering/pagination), update, and delete.

---

#### Step 3.1: Data Table Row Operations (Database Layer)
**Status**: ✅ Completed
**Started**: 2026-04-06
**Completed**: 2026-04-06
**PR/Commit**: 16a5994

**Objective**: Implement the database-layer functions for row CRUD operations on data tables: insert, select (with filtering/pagination), update, and delete.

**Scope**:
- Extend `app/db/data_tables.py`:
  - `insert_row(conn, table_id, columns, values, row_id) -> None`: INSERT with parameterized query
  - `get_rows(conn, table_id, columns, filters, offset, limit) -> list[dict]`: SELECT with optional WHERE, LIMIT, OFFSET
  - `update_row(conn, table_id, row_id, columns, values) -> int`: UPDATE, returns rows affected
  - `delete_row(conn, table_id, row_id) -> int`: DELETE, returns rows affected
- Unit tests for all data table operations

**Implementation Details**:
- All SQL identifiers (table name, column names) use the prefixed form (`data_table_{id}`, `col_{name}`)
- All user values go through parameterized queries (never interpolated)
- `get_rows`: Build SELECT dynamically from column list, add WHERE clauses for filters, append LIMIT/OFFSET
- `insert_row`: Build INSERT with `__row_id__` and all provided columns
- `update_row`: Build UPDATE SET for provided columns only, WHERE `__row_id__ = ?`
- `delete_row`: DELETE WHERE `__row_id__ = ?`
- Return row count from UPDATE/DELETE so service layer can detect "row not found"
- **Pitfall**: Boolean values must be stored as 0/1 integers, not Python True/False (sqlite3 may handle this, but be explicit)
- **Pitfall**: When reading booleans back, convert INTEGER 0/1 to Python bool

**Verification Assertions**:

```
# Assertion 1: Data tables module can be imported
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "from app.db.data_tables import create_data_table, insert_row, get_rows, update_row, delete_row"
Expected: Exit code 0, no import errors

# Assertion 2: Can insert and retrieve a row
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
import sqlite3
from app.db.data_tables import create_data_table, insert_row, get_rows
conn = sqlite3.connect(':memory:')
create_data_table(conn, 1, [('name', 'TEXT'), ('age', 'REAL')])
insert_row(conn, 1, ['name', 'age'], ['Alice', 30.0], 12345)
rows = get_rows(conn, 1, ['name', 'age'], {}, 0, 100)
assert len(rows) == 1
assert rows[0]['__row_id__'] == 12345
print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 3: Unit tests pass
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest tests/unit/test_data_tables.py -v
Expected: All tests pass, exit code 0

# Assertion 4: Ruff passes
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run ruff check app/db/data_tables.py --quiet
Expected: Exit code 0, no lint errors
```

**Testing Requirements**:
- Unit test: `tests/unit/test_data_tables.py`
  - Test `create_data_table` creates table with correct columns
  - Test `insert_row` inserts data and `get_rows` retrieves it
  - Test `get_rows` with filters
  - Test `get_rows` with offset and limit
  - Test `update_row` modifies specific columns
  - Test `delete_row` removes the row
  - Test `update_row` returns 0 for non-existent row
  - Test `delete_row` returns 0 for non-existent row

**Success Criteria**:
- All CRUD operations work against in-memory SQLite
- Parameterized queries are used for all values
- Filtering and pagination work correctly

**Estimated Size**: Medium

**Dependencies**: Requires Step 2.2 (for `create_data_table` function)

**Implementation Notes**:

---

#### Step 3.2: Row Service and Row Endpoints
**Status**: ✅ Completed
**Started**: 2026-04-06
**Completed**: 2026-04-06
**PR/Commit**: 5995a21

**Objective**: Implement the row service with type validation and all row CRUD API endpoints: POST, GET, PUT, DELETE.

**Scope**:
- Create `app/services/row_service.py`:
  - `insert_row(db_queue, table_id, data)`: Validate columns and types, generate random row_id, insert with retry
  - `get_rows(db_queue, table_id, filters, offset, limit)`: Validate table exists, coerce filter types, fetch rows, strip `col_` prefix
  - `update_row(db_queue, table_id, row_id, data)`: Validate columns and types, update
  - `delete_row(db_queue, table_id, row_id)`: Validate table and row exist, delete
- Extend `app/api/routes.py`:
  - `POST /tables/{table_id}/rows`
  - `GET /tables/{table_id}/rows`
  - `PUT /tables/{table_id}/rows/{row_id}`
  - `DELETE /tables/{table_id}/rows/{row_id}`
- Unit tests for row service
- Basic integration tests for row endpoints

**Implementation Details**:
- **Type validation**: Check each value against its column's declared type:
  - `string`: value must be `str`
  - `number`: value must be `int` or `float`
  - `boolean`: value must be `bool`
- **Random row_id**: Use `random.randint(1, 2**31 - 1)`. Retry up to 3 times on UNIQUE constraint violation.
- **GET endpoint**: Accept `offset`, `limit` as query params. All other query params are treated as filters. Validate filter column names exist in the table.
- **Response mapping**: Strip `col_` prefix from column names, convert boolean integers back to Python bool, include `row_id` from `__row_id__`
- **Pitfall**: Boolean column values read from SQLite are integers (0/1) - must convert to `bool` in response
- **Pitfall**: Number values from SQLite REAL are always float - this is acceptable per design doc (e.g., `30` becomes `30.0`)

**Verification Assertions**:

```
# Assertion 1: Row service can be imported
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "from app.services.row_service import insert_row, get_rows, update_row, delete_row"
Expected: Exit code 0, no import errors

# Assertion 2: Full CRUD flow via API
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from main import app
from fastapi.testclient import TestClient
client = TestClient(app)

# Create table
resp = client.post('/tables', json={'name': 'people', 'columns': [
    {'name': 'name', 'type': 'string'},
    {'name': 'age', 'type': 'number'},
    {'name': 'active', 'type': 'boolean'}
]})
table_id = resp.json()['table_id']

# Insert row
resp = client.post(f'/tables/{table_id}/rows', json={'name': 'Alice', 'age': 30, 'active': True})
assert resp.status_code == 201, f'Insert failed: {resp.text}'
row_id = resp.json()['row_id']

# Get rows
resp = client.get(f'/tables/{table_id}/rows')
assert resp.status_code == 200
rows = resp.json()['rows']
assert len(rows) == 1
assert rows[0]['name'] == 'Alice'
assert rows[0]['active'] is True  # Must be bool, not int

# Update row
resp = client.put(f'/tables/{table_id}/rows/{row_id}', json={'name': 'Alice Updated'})
assert resp.status_code == 200

# Verify update
resp = client.get(f'/tables/{table_id}/rows')
assert resp.json()['rows'][0]['name'] == 'Alice Updated'

# Delete row
resp = client.delete(f'/tables/{table_id}/rows/{row_id}')
assert resp.status_code == 200

# Verify deletion
resp = client.get(f'/tables/{table_id}/rows')
assert len(resp.json()['rows']) == 0

print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 3: Type validation returns 400
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from main import app
from fastapi.testclient import TestClient
client = TestClient(app)
resp = client.post('/tables', json={'name': 'typed', 'columns': [{'name': 'age', 'type': 'number'}]})
table_id = resp.json()['table_id']
resp = client.post(f'/tables/{table_id}/rows', json={'age': 'not_a_number'})
assert resp.status_code == 400
assert 'Invalid type' in resp.json()['detail']
print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 4: Unit tests pass
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest tests/unit/test_row_service.py -v
Expected: All tests pass, exit code 0

# Assertion 5: Ruff passes
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run ruff check app/ --quiet
Expected: Exit code 0, no lint errors
```

**Testing Requirements**:
- Unit test: `tests/unit/test_row_service.py`
  - Test insert with valid data
  - Test insert with invalid column name raises error
  - Test insert with wrong type raises error
  - Test get rows returns correct data with `col_` prefix stripped
  - Test get rows with filters
  - Test get rows with pagination
  - Test update with valid data
  - Test update non-existent row raises error
  - Test delete existing row
  - Test delete non-existent row raises error
  - Test boolean values roundtrip correctly (True -> 1 -> True)

**Success Criteria**:
- All four row endpoints work end-to-end
- Type validation catches mismatches
- Boolean values are returned as `true`/`false` in JSON (not 0/1)
- Filtering and pagination work
- Random row_id generation works with retry

**Estimated Size**: Large

**Dependencies**: Requires Steps 2.2, 3.1

**Implementation Notes**:

---

### Phase 4: Schema Modification
**Phase Status**: Not Started

Implement the most complex endpoint: modifying table schemas by adding and removing columns.

---

#### Step 4.1: PATCH /tables/{table_id}/schema Endpoint
**Status**: ✅ Completed
**Started**: 2026-04-06
**Completed**: 2026-04-06
**PR/Commit**: 4558596

**Objective**: Implement the schema modification endpoint that adds and removes columns from existing user tables.

**Scope**:
- Extend `app/services/table_service.py`: `update_schema(db_queue, table_id, add_columns, remove_columns)` with full validation
- Extend `app/db/data_tables.py`: `add_column(conn, table_id, col_name, col_type)` and `drop_column(conn, table_id, col_name)` functions
- Extend `app/api/routes.py`: `PATCH /tables/{table_id}/schema` route
- Unit and integration tests

**Implementation Details**:
- **Validation** (all before any DB modification):
  - Table with `table_id` must exist
  - Names in `add_columns` must not duplicate each other
  - Names in `add_columns` must not already exist in the table
  - Names in `remove_columns` must exist in the table
  - Column types in `add_columns` must be valid
  - Resulting column count must not exceed 500
- **Add columns**: For each column in `add_columns`:
  - Insert into `user_columns` and `user_tables_to_columns`
  - `ALTER TABLE data_table_{id} ADD COLUMN col_{name} {type}`
- **Remove columns**: For each column in `remove_columns`:
  - Delete from `user_tables_to_columns`
  - `ALTER TABLE data_table_{id} DROP COLUMN col_{name}`
- **Transaction**: All metadata changes and DDL in a single transaction
- **Pitfall**: SQLite `DROP COLUMN` requires 3.35.0+; Python 3.12 bundles 3.39+ so this is safe
- **Pitfall**: Existing rows will have NULL for newly added columns - this is expected behavior

**Verification Assertions**:

```
# Assertion 1: Schema update works end-to-end
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from main import app
from fastapi.testclient import TestClient
client = TestClient(app)

# Create table
resp = client.post('/tables', json={'name': 'schema_test', 'columns': [
    {'name': 'name', 'type': 'string'},
    {'name': 'age', 'type': 'number'}
]})
table_id = resp.json()['table_id']

# Insert a row before schema change
client.post(f'/tables/{table_id}/rows', json={'name': 'Alice', 'age': 30})

# Add column
resp = client.patch(f'/tables/{table_id}/schema', json={
    'add_columns': [{'name': 'email', 'type': 'string'}],
    'remove_columns': []
})
assert resp.status_code == 200, f'Add column failed: {resp.text}'

# Verify old row has null for new column
resp = client.get(f'/tables/{table_id}/rows')
rows = resp.json()['rows']
assert rows[0]['email'] is None

# Remove column
resp = client.patch(f'/tables/{table_id}/schema', json={
    'add_columns': [],
    'remove_columns': ['age']
})
assert resp.status_code == 200

# Verify column removed
resp = client.get(f'/tables/{table_id}/rows')
row = resp.json()['rows'][0]
assert 'age' not in row
assert 'name' in row

print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 2: Validation errors return 400
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from main import app
from fastapi.testclient import TestClient
client = TestClient(app)
resp = client.post('/tables', json={'name': 'val_test', 'columns': [{'name': 'a', 'type': 'string'}]})
table_id = resp.json()['table_id']

# Add duplicate column
resp = client.patch(f'/tables/{table_id}/schema', json={
    'add_columns': [{'name': 'a', 'type': 'string'}],
    'remove_columns': []
})
assert resp.status_code == 400
assert 'already exists' in resp.json()['detail']

# Remove non-existent column
resp = client.patch(f'/tables/{table_id}/schema', json={
    'add_columns': [],
    'remove_columns': ['nonexistent']
})
assert resp.status_code == 400
assert 'does not exist' in resp.json()['detail']

print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 3: Column limit enforcement
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from main import app
from fastapi.testclient import TestClient
client = TestClient(app)

# Create table with 499 columns
cols = [{'name': f'c{i}', 'type': 'string'} for i in range(499)]
resp = client.post('/tables', json={'name': 'limit_test', 'columns': cols})
table_id = resp.json()['table_id']

# Adding 2 more should fail (would be 501)
resp = client.patch(f'/tables/{table_id}/schema', json={
    'add_columns': [{'name': 'extra1', 'type': 'string'}, {'name': 'extra2', 'type': 'string'}],
    'remove_columns': []
})
assert resp.status_code == 400
assert '500' in resp.json()['detail']

print('OK')
"
Expected: Exit code 0, prints "OK"

# Assertion 4: Unit tests pass
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest tests/unit/test_table_service.py -v
Expected: All tests pass (including new schema update tests), exit code 0

# Assertion 5: Ruff passes
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run ruff check app/ --quiet
Expected: Exit code 0, no lint errors
```

**Testing Requirements**:
- Unit test additions to `tests/unit/test_table_service.py`:
  - Test add single column
  - Test add multiple columns
  - Test remove column
  - Test add and remove in same request
  - Test duplicate column name in add raises error
  - Test add existing column name raises error
  - Test remove non-existent column raises error
  - Test column count limit enforcement
  - Test non-existent table_id raises error
- Integration test:
  - Full flow: create table -> insert row -> add column -> verify null for old row -> insert new row with new column -> query

**Success Criteria**:
- Add and remove columns work correctly
- All validation errors return 400 with correct messages
- Existing data is preserved when columns are added (NULL for new columns)
- Column limit of 500 is enforced

**Estimated Size**: Large

**Dependencies**: Requires Steps 2.2, 3.2

**Implementation Notes**:

---

### Phase 5: Polish and Comprehensive Testing
**Phase Status**: Not Started

Comprehensive integration tests, edge case handling, and final code quality polish.

---

#### Step 5.1: Comprehensive Integration Tests
**Status**: ✅ Completed
**Started**: 2026-04-06
**Completed**: 2026-04-06
**PR/Commit**: 7e574d7

**Objective**: Write comprehensive integration tests that exercise all API endpoints end-to-end, covering all error conditions, edge cases, and multi-step workflows.

**Scope**:
- Create `tests/integration/test_api.py`: Full integration test suite
- Cover all error scenarios from the design document's error table
- Test multi-step workflows (create -> modify schema -> insert -> query -> update -> delete)
- Test pagination and filtering edge cases

**Implementation Details**:
- Use FastAPI `TestClient` with dependency injection for in-memory DB
- Each test should be independent (fresh database state)
- Test all error messages match the patterns in the design document
- Test edge cases:
  - Empty column list on create
  - Insert with no columns provided
  - Filter on non-existent column
  - Pagination beyond available rows (offset > total)
  - Update with empty body
  - Very long column names (within regex limit)
  - Table with 500 columns (boundary)

**Verification Assertions**:

```
# Assertion 1: All integration tests pass
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest tests/integration/test_api.py -v
Expected: All tests pass, exit code 0

# Assertion 2: All tests pass together
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest tests/ -v
Expected: All tests pass, exit code 0

# Assertion 3: Test coverage is reasonable
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest tests/ --tb=short -q
Expected: Exit code 0, all tests pass
```

**Testing Requirements**:
- Integration tests covering:
  - `POST /tables`: success, duplicate name, duplicate columns, invalid types, empty columns, 500 column limit
  - `PATCH /tables/{id}/schema`: add columns, remove columns, both, all error conditions
  - `POST /tables/{id}/rows`: success, invalid column, wrong type for each type, non-existent table
  - `GET /tables/{id}/rows`: no filters, with filters, with pagination, non-existent table, filter type coercion
  - `PUT /tables/{id}/rows/{row_id}`: success, partial update, non-existent row, non-existent table, wrong types
  - `DELETE /tables/{id}/rows/{row_id}`: success, non-existent row, non-existent table
  - Multi-step: create -> insert -> add column -> query (new column is null) -> insert with new column -> query

**Success Criteria**:
- All error conditions from the design document are covered
- All happy paths are tested
- Multi-step workflows pass

**Estimated Size**: Medium

**Dependencies**: Requires Step 4.1

**Implementation Notes**:

---

#### Step 5.2: Final Polish and Edge Cases
**Status**: ✅ Completed
**Started**: 2026-04-06
**Completed**: 2026-04-06
**PR/Commit**: f5d2ad2

**Objective**: Final code quality pass - ensure consistent formatting, linting, docstrings, and handle any remaining edge cases.

**Scope**:
- Run `ruff format` on all source files
- Run `ruff check` and fix any remaining lint issues
- Add Google-style docstrings to all public functions
- Verify all error messages match the design document patterns exactly
- Add `.gitignore` entries for SQLite files and `__pycache__`
- Ensure `main.py` can start the server with `uvicorn`

**Implementation Details**:
- Review each error message against the design document's error table
- Ensure all functions have type hints
- Verify `main.py` works as `uvicorn main:app --reload`
- Check that no internal prefixes (`col_`, `data_table_`) leak into API responses

**Verification Assertions**:

```
# Assertion 1: Ruff format produces no changes
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run ruff format --check app/ main.py tests/
Expected: Exit code 0, no formatting changes needed

# Assertion 2: Ruff check passes
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run ruff check app/ main.py tests/ --quiet
Expected: Exit code 0, no lint errors

# Assertion 3: All tests pass
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run pytest tests/ -v
Expected: All tests pass, exit code 0

# Assertion 4: Server can start (quick smoke test)
cd /home/svdh/code/tmp/test_6_apr_2026 && timeout 3 uv run uvicorn main:app --host 127.0.0.1 --port 18923 2>&1 || true
Expected: Output contains "Uvicorn running" or "Started server" (exits due to timeout, which is expected)

# Assertion 5: No internal prefixes in API responses
cd /home/svdh/code/tmp/test_6_apr_2026 && uv run python -c "
from main import app
from fastapi.testclient import TestClient
import json
client = TestClient(app)
client.post('/tables', json={'name': 'leak_test', 'columns': [{'name': 'x', 'type': 'string'}]})
client.post('/tables/1/rows', json={'x': 'hello'})
resp = client.get('/tables/1/rows')
text = json.dumps(resp.json())
assert 'col_' not in text, f'Internal prefix leaked: {text}'
assert 'data_table_' not in text, f'Internal prefix leaked: {text}'
print('OK')
"
Expected: Exit code 0, prints "OK"
```

**Testing Requirements**:
- All existing tests continue to pass
- Formatting and linting clean
- Manual smoke test: `uvicorn main:app` starts without errors

**Success Criteria**:
- Code is consistently formatted
- No lint errors
- All public functions have docstrings
- Server starts and serves requests
- All tests pass

**Estimated Size**: Small

**Dependencies**: Requires Step 5.1

**Implementation Notes**:

---

## Testing Strategy

### Overall Approach
Tests are written incrementally alongside each step, not deferred to the end.

- **Unit tests** (`tests/unit/`): Test service and database layer functions with real in-memory SQLite. These are the primary tests, written in every step.
- **Integration tests** (`tests/integration/`): Test API endpoints end-to-end using FastAPI TestClient. A comprehensive suite is created in Phase 5 after all endpoints are implemented.
- **Test database**: All tests use in-memory SQLite (`:memory:`) via dependency injection, so no test database file is needed.

### Test Fixtures (`tests/conftest.py`)
- `db_connection`: Creates a fresh in-memory SQLite connection with metadata initialized
- `db_queue`: Creates a `DatabaseQueue` wrapping the test connection
- `test_client`: Creates a FastAPI `TestClient` with the test database injected

### Key Testing Concerns
- Boolean roundtrip: `True` -> INSERT as `1` -> SELECT as `1` -> return as `True`
- Number precision: integers stored as REAL come back as float
- NULL values for columns added after row insertion
- Column name prefix stripping in responses
- Filter type coercion (string query params to correct types)

## Rollout Considerations

- **No feature flags needed**: This is a new API, no backward compatibility concerns
- **Database file**: Created on first run, location configurable via environment variable or default path
- **Deployment**: Run with `uvicorn main:app --host 0.0.0.0 --port 8000`
- **No migration needed**: Metadata tables are created on startup if they don't exist

## Implementation Log

### 2026-04-06
- Implementation plan created

## Future Enhancements

Features mentioned in the design document but deferred:
- Table deletion endpoint (requires CASCADE cleanup of metadata)
- Column indexing for user-defined columns
- Authentication and authorization
- Additional column types
- Integer-preserving number formatting in responses
