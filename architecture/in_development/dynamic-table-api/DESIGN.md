# Dynamic Table Management REST API Design Document

## Glossary

- **User Table**: A table created dynamically via the API by a user, as opposed to the internal metadata tables. Stored as a real SQLite table in the `data` schema.
- **Meta Table**: One of the internal SQLite tables (`user_tables`, `user_columns`, `user_tables_to_columns`) that track user table definitions.
- **Column Type**: One of the three supported data types: `string`, `number`, `boolean`.
- **Row ID**: A randomly generated integer that uniquely identifies a row within a user table. Stored in the `__row_id__` column.
- **Table ID**: A unique identifier assigned to a user table when it is created via `POST /tables`.

## Design Summary

> This summary provides a quick reference for implementation agents. See full sections for details.

- **Purpose**: A REST API that allows users to dynamically create tables with custom schemas, modify those schemas, and perform CRUD operations on row data, all backed by SQLite.
- **Key Components**:
  - **REST API Layer** (FastAPI): Handles HTTP routing, request validation, and response formatting
  - **Table Service**: Business logic for table creation, schema modification, and validation
  - **Row Service**: Business logic for row CRUD operations and type validation
  - **Database Layer**: SQLite access via the `sqlite3` standard library module, managing both metadata and data tables
- **Critical Interfaces**:
  - `POST /tables` - Create a new user table with column definitions
  - `PATCH /tables/{table_id}/schema` - Add or remove columns from an existing table
  - `GET /tables/{table_id}/rows` - Retrieve rows with optional filtering and pagination
  - `POST /tables/{table_id}/rows` - Insert a new row
  - `PUT /tables/{table_id}/rows/{row_id}` - Update an existing row
  - `DELETE /tables/{table_id}/rows/{row_id}` - Delete a row
- **Data Flow**: HTTP requests are received by FastAPI, validated by Pydantic models, routed to the appropriate service (Table Service or Row Service), which applies business logic and validation, then calls the Database Layer to execute SQL against the SQLite database. The database has two logical schemas: `metadata` (tracking table and column definitions) and `data` (the actual user-created tables).
- **Key Decisions**:
  - Use FastAPI for the web framework (lightweight, automatic OpenAPI docs, Pydantic validation)
  - Use `sqlite3` standard library (no ORM) because user tables are dynamic and ORM mapping adds unnecessary complexity
  - Table IDs are auto-incrementing integers from the `user_tables` primary key
  - Row IDs are random integers generated server-side on insert
  - Data tables are named with a prefix `data_table_{table_id}` to avoid SQL injection and naming conflicts
  - Column names in data tables are prefixed with `col_` to avoid conflicts with `__row_id__` and SQLite reserved words
  - SQLite column type mapping: `string` -> `TEXT`, `number` -> `REAL`, `boolean` -> `INTEGER` (0/1)
- **Boundaries**:
  - Always validate column types and uniqueness before any schema operation
  - Never allow raw user input in SQL identifiers (always use prefixed/sanitized names)
  - Never allow deletion of the `__row_id__` column
- **Known Risks**:
  - SQLite `ALTER TABLE` only supports `ADD COLUMN`; removing columns requires table rebuild (supported in SQLite 3.35.0+, Python 3.12 bundles 3.39+)
  - Concurrent writes to SQLite are serialized via an async queue (see Concurrency section)
  - Random integer row IDs have a collision risk (mitigated by UNIQUE constraint and retry)
- **Implementation Priority**:
  1. Database layer with metadata schema setup and table creation
  2. `POST /tables` and `GET /tables/{table_id}/rows` endpoints (create and read)
  3. Row CRUD operations (`POST`, `PUT`, `DELETE` for rows)

## Overview

A REST API service that enables users to dynamically create, modify, and manage database tables at runtime. Users define table schemas through API calls, insert and query data, and modify schemas as needs evolve. All data is persisted in SQLite.

## Motivation

This feature provides a flexible, schema-on-demand data storage system exposed via a simple REST API. It allows applications to define their own data structures without requiring database migrations or code changes, making it suitable for scenarios where data models are user-defined or frequently changing.

## Requirements

### Functional Requirements

1. **FR-1: Create Table** - `POST /tables` accepts a table name and column definitions (each with a name and type), validates them, creates the corresponding metadata entries and SQLite data table, and returns the table ID. Returns HTTP 400 if:
   - A table with the same name already exists
   - Any column name appears more than once in the request
   - Any column type is not one of: `string`, `number`, `boolean`

2. **FR-2: Update Schema** - `PATCH /tables/{table_id}/schema` accepts `add_columns` and `remove_columns` arrays, validates them, and modifies the user table schema accordingly. Returns HTTP 400 if:
   - No table exists with the given `table_id`
   - Any name in `add_columns` is duplicated within the request or already exists in the table
   - Any name in `remove_columns` does not exist in the table
   - Any column type in `add_columns` is not one of: `string`, `number`, `boolean`

3. **FR-3: Get Table Data** - `GET /tables/{table_id}/rows` returns all rows from the specified user table, with optional filtering by column values and pagination via `offset` and `limit` query parameters. Returns HTTP 400 if no table exists with the given `table_id`. Each returned row includes its `row_id` and all column values. Columns that were added after a row was inserted return `null` for that row.

4. **FR-4: Insert Row** - `POST /tables/{table_id}/rows` accepts a JSON object with column name-value pairs, validates that the column names match the current schema and values match the declared types, generates a random integer `row_id`, inserts the row, and returns the `row_id`. Returns HTTP 400 if no table exists with the given `table_id`. Returns HTTP 400 if any provided column name does not exist in the table schema or any value does not match its column's declared type.

5. **FR-5: Update Row** - `PUT /tables/{table_id}/rows/{row_id}` accepts a JSON object with column name-value pairs and updates the specified row. Returns HTTP 400 if the table or row does not exist. Returns HTTP 400 if any provided column name does not exist in the table schema or any value does not match its column's declared type. Only the provided columns are updated; omitted columns retain their existing values.

6. **FR-6: Delete Row** - `DELETE /tables/{table_id}/rows/{row_id}` deletes the specified row. Returns HTTP 400 if the table or row does not exist.

7. **FR-7: Column Limit** - Maximum 500 columns per table. `POST /tables` and `PATCH /tables/{table_id}/schema` return HTTP 400 if the operation would result in more than 500 columns.

### Non-Functional Requirements

1. **NFR-1: Persistence** - All data is stored in a SQLite database file.
2. **NFR-2: Data Integrity** - Row IDs are unique per table (enforced by UNIQUE constraint). Column names are unique per table. Type validation occurs before any write operation.
3. **NFR-3: Simplicity** - The service uses only Python standard library plus FastAPI and its dependencies. No ORM is used.

## Architecture

### Components

1. **REST API Layer (`app/api/`)**
   - FastAPI application with route definitions
   - Pydantic request/response models for validation and serialization
   - Error handling middleware that converts service-layer exceptions to HTTP 400 responses

2. **Service Layer (`app/services/`)**
   - `table_service.py`: Business logic for creating tables, validating schema changes, enforcing the 500-column limit, and coordinating metadata + data table operations
   - `row_service.py`: Business logic for inserting, updating, deleting, and querying rows, including type validation of values against column definitions

3. **Database Layer (`app/db/`)**
   - `connection.py`: SQLite connection management (single connection with WAL mode for better concurrent read performance)
   - `queue.py`: `DatabaseQueue` class — an asyncio queue-based executor that serializes all SQLite operations through a single background worker task
   - `metadata.py`: Functions to initialize and query the three metadata tables (`user_tables`, `user_columns`, `user_tables_to_columns`)
   - `data_tables.py`: Functions to create/alter/drop data tables and perform row CRUD operations

### Data Flow

1. **Create Table Flow**:
   ```
   Client -> POST /tables {name, columns}
     -> API validates request body (Pydantic)
     -> table_service.create_table()
       -> Validate: no duplicate table name, no duplicate column names, valid types, <= 500 columns
       -> Insert into user_tables -> get table_id
       -> Insert into user_columns for each column -> get column_ids
       -> Insert into user_tables_to_columns for each (table_id, column_id)
       -> CREATE TABLE data_table_{table_id} (__row_id__ INTEGER UNIQUE, col_{name} TYPE, ...)
     -> Return {table_id}
   ```

2. **Update Schema Flow**:
   ```
   Client -> PATCH /tables/{table_id}/schema {add_columns, remove_columns}
     -> API validates request body
     -> table_service.update_schema()
       -> Validate: table exists, no duplicate/conflicting column names, valid types, columns to remove exist, resulting count <= 500
       -> For each column in add_columns:
         -> Insert into user_columns -> get column_id
         -> Insert into user_tables_to_columns
         -> ALTER TABLE data_table_{table_id} ADD COLUMN col_{name} TYPE
       -> For each column in remove_columns:
         -> Delete from user_tables_to_columns
         -> ALTER TABLE data_table_{table_id} DROP COLUMN col_{name}
     -> Return success
   ```

3. **Get Rows Flow**:
   ```
   Client -> GET /tables/{table_id}/rows?offset=0&limit=100&filter_col=filter_val
     -> table_service validates table_id exists
     -> row_service.get_rows()
       -> Query user_tables_to_columns + user_columns to get current column list
       -> SELECT __row_id__, col_{name1}, col_{name2}, ... FROM data_table_{table_id}
         WHERE col_{filter_col} = ? LIMIT ? OFFSET ?
       -> Map column-prefixed names back to user-facing names
     -> Return {rows: [{row_id, col1: val1, ...}, ...]}
   ```

4. **Insert Row Flow**:
   ```
   Client -> POST /tables/{table_id}/rows {col1: val1, col2: val2}
     -> API validates request body
     -> row_service.insert_row()
       -> Validate: table exists, column names valid, value types match column definitions
       -> Generate random integer row_id
       -> INSERT INTO data_table_{table_id} (__row_id__, col_{col1}, col_{col2}) VALUES (?, ?, ?)
       -> If UNIQUE constraint violation on __row_id__, retry with new random ID (up to 3 attempts)
     -> Return {row_id}
   ```

5. **Update Row Flow**:
   ```
   Client -> PUT /tables/{table_id}/rows/{row_id} {col1: new_val}
     -> row_service.update_row()
       -> Validate: table exists, row exists, column names valid, value types match
       -> UPDATE data_table_{table_id} SET col_{col1} = ? WHERE __row_id__ = ?
     -> Return success
   ```

6. **Delete Row Flow**:
   ```
   Client -> DELETE /tables/{table_id}/rows/{row_id}
     -> row_service.delete_row()
       -> Validate: table exists, row exists
       -> DELETE FROM data_table_{table_id} WHERE __row_id__ = ?
     -> Return success
   ```

### Interfaces

#### Request/Response Formats

**POST /tables**
- Request:
  ```json
  {
    "name": "customers",
    "columns": [
      {"name": "email", "type": "string"},
      {"name": "age", "type": "number"},
      {"name": "active", "type": "boolean"}
    ]
  }
  ```
- Response (201 Created):
  ```json
  {"table_id": 1}
  ```
- Error Response (400 Bad Request):
  ```json
  {"detail": "A table with name 'customers' already exists"}
  ```

**PATCH /tables/{table_id}/schema**
- Request:
  ```json
  {
    "add_columns": [
      {"name": "phone", "type": "string"}
    ],
    "remove_columns": ["active"]
  }
  ```
- Response (200 OK):
  ```json
  {"status": "ok"}
  ```
- Error Response (400 Bad Request):
  ```json
  {"detail": "Column 'nonexistent' does not exist in table 1"}
  ```

**GET /tables/{table_id}/rows**
- Query Parameters:
  - `offset` (integer, optional, default 0): Number of rows to skip
  - `limit` (integer, optional, default 100): Maximum number of rows to return
  - Filter parameters: any column name as query parameter with value to filter by (e.g., `?name=Alice`)
- Response (200 OK):
  ```json
  {
    "rows": [
      {"row_id": 847291, "email": "alice@example.com", "age": 30.0},
      {"row_id": 193847, "email": "bob@example.com", "age": 25.0}
    ]
  }
  ```

**POST /tables/{table_id}/rows**
- Request:
  ```json
  {"email": "alice@example.com", "age": 30, "active": true}
  ```
- Response (201 Created):
  ```json
  {"row_id": 847291}
  ```
- Error Response (400 Bad Request):
  ```json
  {"detail": "Invalid type for column 'age': expected number, got string"}
  ```

**PUT /tables/{table_id}/rows/{row_id}**
- Request:
  ```json
  {"email": "alice-updated@example.com"}
  ```
- Response (200 OK):
  ```json
  {"status": "ok"}
  ```

**DELETE /tables/{table_id}/rows/{row_id}**
- Response (200 OK):
  ```json
  {"status": "ok"}
  ```

## Design Details

### SQLite Database Schema

#### Metadata Tables

```sql
-- Tracks all user-created tables
CREATE TABLE IF NOT EXISTS user_tables (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

-- Tracks all column definitions
CREATE TABLE IF NOT EXISTS user_columns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('string', 'number', 'boolean'))
);

-- Junction table linking tables to their columns
CREATE TABLE IF NOT EXISTS user_tables_to_columns (
    table_id INTEGER NOT NULL REFERENCES user_tables(id),
    column_id INTEGER NOT NULL REFERENCES user_columns(id),
    PRIMARY KEY (table_id, column_id)
);
```

#### Data Tables (dynamically created)

Each user table is created as:
```sql
CREATE TABLE IF NOT EXISTS data_table_{table_id} (
    __row_id__ INTEGER UNIQUE NOT NULL,
    col_{column_name_1} {mapped_type},
    col_{column_name_2} {mapped_type},
    ...
);
```

#### Type Mapping

| API Type   | SQLite Type | Python Type         |
|------------|-------------|---------------------|
| `string`   | `TEXT`      | `str`               |
| `number`   | `REAL`      | `int` or `float`    |
| `boolean`  | `INTEGER`   | `bool` (stored 0/1) |

### Column Name Prefixing

All user-defined column names are stored in the data table with a `col_` prefix to prevent conflicts with:
- The `__row_id__` internal column
- SQLite reserved words (e.g., `order`, `group`, `table`)
- Future internal columns

When returning data to the API caller, the `col_` prefix is stripped so the user sees their original column names.

### Row ID Generation

Row IDs are generated as random integers using `random.randint(1, 2**31 - 1)`. The `__row_id__` column has a UNIQUE constraint, so if a collision occurs, the insert is retried with a new random value up to 3 times. If all attempts fail, an HTTP 500 error is returned.

### Filtering on GET Rows

Filtering is implemented via query parameters. Any query parameter whose name matches a column name in the table is treated as a filter. The value is type-coerced to match the column's declared type before being used in a `WHERE` clause with parameterized queries.

For example, `GET /tables/1/rows?age=30&active=true` produces:
```sql
SELECT __row_id__, col_name, col_age, col_active
FROM data_table_1
WHERE col_age = ? AND col_active = ?
-- Parameters: [30.0, 1]
```

### Transaction Management

All multi-step operations (create table, update schema) are wrapped in SQLite transactions to ensure atomicity. If any step fails, the entire operation is rolled back. The connection uses `isolation_level=None` (autocommit mode) with explicit `BEGIN`/`COMMIT`/`ROLLBACK` for precise transaction control.

### Concurrency

SQLite is configured with WAL (Write-Ahead Logging) mode for improved concurrent read performance. FastAPI runs asynchronously, but all database operations use a synchronous `sqlite3` connection. To prevent concurrent write issues and avoid `database is locked` errors, all database operations (reads and writes) are serialized through an `asyncio.Queue`-based executor:

1. **`DatabaseQueue` class** (`app/db/queue.py`): Wraps the SQLite connection and runs a dedicated worker task that processes database operations one at a time.
   - On startup, a background `asyncio.Task` is created that continuously reads callables from an `asyncio.Queue`.
   - Service layer code submits database operations to the queue via an `async def execute(fn, *args)` method, which puts the callable on the queue and awaits the result via an `asyncio.Future`.
   - The worker task executes each callable synchronously against the SQLite connection, sets the result (or exception) on the corresponding future, and moves to the next item.
   - This ensures only one operation touches SQLite at a time, eliminating lock contention without blocking the event loop for other requests.

2. **Lifecycle**: The queue worker is started in a FastAPI `lifespan` context manager and cancelled on shutdown, ensuring clean teardown.

3. **Benefits over a threading lock**:
   - No thread-safety concerns — everything runs on the event loop's thread.
   - Natural backpressure — if the queue fills, callers await until space is available.
   - Predictable ordering — operations execute in FIFO order.

## Error Handling

All validation errors return HTTP 400 with a JSON body: `{"detail": "description of the error"}`.

### Error Categories

| Scenario | HTTP Status | Detail Message Pattern |
|----------|-------------|----------------------|
| Duplicate table name | 400 | `"A table with name '{name}' already exists"` |
| Duplicate column name in request | 400 | `"Duplicate column name: '{name}'"` |
| Invalid column type | 400 | `"Invalid column type: '{type}'. Must be one of: string, number, boolean"` |
| Table not found | 400 | `"Table with id {table_id} not found"` |
| Column already exists (add) | 400 | `"Column '{name}' already exists in table {table_id}"` |
| Column not found (remove) | 400 | `"Column '{name}' does not exist in table {table_id}"` |
| Row not found | 400 | `"Row with id {row_id} not found in table {table_id}"` |
| Column count exceeds 500 | 400 | `"Column count would exceed maximum of 500"` |
| Invalid value type | 400 | `"Invalid type for column '{name}': expected {expected_type}, got {actual_type}"` |
| Unknown column in row data | 400 | `"Column '{name}' does not exist in table {table_id}"` |
| Row ID collision (all retries failed) | 500 | `"Failed to generate unique row ID"` |

### Exception Design

A custom exception class `InvalidArgumentsError` is raised by the service layer for all validation errors. The API layer catches this exception and returns HTTP 400 with the error message as the detail. FastAPI's exception handler mechanism is used:

```python
class InvalidArgumentsError(Exception):
    def __init__(self, message: str):
        self.message = message

@app.exception_handler(InvalidArgumentsError)
async def invalid_arguments_handler(request, exc):
    return JSONResponse(status_code=400, content={"detail": exc.message})
```

## Testing Strategy

### Unit Tests (`tests/unit/`)
- **Service layer tests**: Test `table_service` and `row_service` with a real in-memory SQLite database (`:memory:`) to validate business logic, validation rules, and error conditions.
- **Database layer tests**: Test metadata and data table operations directly against in-memory SQLite.

### Integration Tests (`tests/integration/`)
- **API endpoint tests**: Use FastAPI's `TestClient` (from `httpx`) to test each endpoint end-to-end.
- **Test scenarios**:
  - Create table, insert rows, query rows
  - Create table, add columns, insert rows with new columns, query
  - Create table, remove columns, verify data migration
  - All error conditions (duplicate names, invalid types, missing tables/rows)
  - Filtering and pagination on GET
  - Column limit enforcement (500 columns)
  - Type validation on insert and update

### Test Database
Tests use in-memory SQLite (`":memory:"`) via dependency injection on the database connection, so no test database file is needed.

## Security Considerations

- **SQL Injection Prevention**: All user-provided values are passed as parameterized query arguments, never interpolated into SQL strings. Table and column names in SQL identifiers use the `col_` and `data_table_` prefixes applied to validated names. Column names are validated against `^[a-zA-Z_][a-zA-Z0-9_]*$` regex before use in SQL identifiers.
- **Input Validation**: Pydantic models enforce request structure. Column types are validated against the allowed set. Column names are validated with regex.
- **No Authentication**: This API has no authentication or authorization. It is assumed to run in a trusted environment. Adding authentication is out of scope.

## Performance Considerations

- **SQLite WAL Mode**: Enables concurrent reads while a write is in progress.
- **Pagination**: `GET /tables/{table_id}/rows` uses `LIMIT` and `OFFSET` to avoid returning unbounded result sets. Default limit is 100.
- **No Indexing by Default**: User-created columns are not indexed. The `__row_id__` column has a UNIQUE constraint which creates an implicit index. For the scope of this project, this is sufficient.

## Code Style & Conventions

Based on analysis of the existing project:

- **Language**: Python 3.12+
- **Package Manager**: uv (indicated by pyproject.toml structure)
- **Naming**: snake_case for functions, variables, and file names. PascalCase for classes.
- **Type Hints**: Use type hints on all function signatures.
- **Formatting**: Follow PEP 8. Use a formatter such as `ruff format`.
- **Linting**: Use `ruff` for linting.
- **Imports**: Standard library first, then third-party, then local. Use absolute imports from the `app` package.
- **Docstrings**: Use Google-style docstrings for public functions.

## Project Structure

```
test_6_apr_2026/
  pyproject.toml
  main.py                          # FastAPI app entry point (uvicorn)
  app/
    __init__.py
    api/
      __init__.py
      routes.py                    # All endpoint route definitions
      models.py                    # Pydantic request/response models
    services/
      __init__.py
      table_service.py             # Table creation and schema modification logic
      row_service.py               # Row CRUD and type validation logic
    db/
      __init__.py
      connection.py                # SQLite connection management
      queue.py                     # AsyncIO queue-based DB operation serializer
      metadata.py                  # Metadata table init and queries
      data_tables.py               # Data table DDL and DML operations
    exceptions.py                  # Custom exception classes
  tests/
    __init__.py
    conftest.py                    # Shared fixtures (test DB, test client)
    unit/
      __init__.py
      test_table_service.py
      test_row_service.py
    integration/
      __init__.py
      test_api.py
```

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

## Known Pitfalls & Constraints

1. **SQLite ALTER TABLE DROP COLUMN**: The `DROP COLUMN` feature requires SQLite 3.35.0+. Python 3.12 bundles SQLite 3.39+, so this is supported. However, `DROP COLUMN` has restrictions: the column cannot be referenced by indexes, triggers, or views. Since we only create a UNIQUE constraint on `__row_id__`, this is not an issue for user columns.

2. **SQLite Concurrent Writes**: SQLite uses file-level locking. All database operations are serialized through an `asyncio.Queue`-based executor (`DatabaseQueue`) to avoid lock contention entirely. This means write throughput is limited to sequential execution, but correctness is guaranteed without risk of `database is locked` errors.

3. **Random Row ID Collisions**: With a 32-bit integer space and random generation, collisions become likely as tables grow very large. For tables with fewer than ~50,000 rows, collision probability is negligible. The retry mechanism (3 attempts) handles rare collisions.

4. **Column Name Validation**: The regex `^[a-zA-Z_][a-zA-Z0-9_]*$` prevents special characters in column names. This is intentional to allow safe use in SQL identifiers, but users cannot create columns with names containing spaces, hyphens, or other special characters.

5. **No CASCADE on Table Deletion**: When a user table is deleted (if that feature is added later), the metadata entries in `user_tables`, `user_columns`, and `user_tables_to_columns` must be explicitly cleaned up along with dropping the data table. Consider adding ON DELETE CASCADE to foreign keys.

6. **Boolean Representation**: SQLite has no native boolean type. Booleans are stored as INTEGER 0 or 1. When reading back, the service layer must convert these to Python `bool` before returning in JSON responses.

7. **Number Precision**: All numbers are stored as SQLite REAL (64-bit float). Integer values will be returned as floats (e.g., `30` becomes `30.0`). If exact integer representation is needed, the service layer could check for whole numbers and convert, but this adds complexity.

8. **Table Name as User Input**: Table names are stored in `user_tables.name` for uniqueness checking but are not used in SQL identifiers (the `data_table_{table_id}` pattern uses the integer ID). This avoids SQL injection via table names.

## Dependencies

- **Python 3.12+**: Required (as specified in pyproject.toml)
- **FastAPI**: Web framework for REST API. Well-suited for this use case due to automatic request validation, OpenAPI documentation, and async support.
- **uvicorn**: ASGI server to run FastAPI.
- **sqlite3**: Python standard library module for SQLite access. No additional database driver needed.
- **pydantic**: Included with FastAPI. Used for request/response models.
- **httpx**: Dev dependency for testing (FastAPI TestClient uses it internally).
- **pytest**: Dev dependency for running tests.
- **ruff**: Dev dependency for linting and formatting.

## References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLite ALTER TABLE](https://www.sqlite.org/lang_altertable.html)
- [SQLite WAL Mode](https://www.sqlite.org/wal.html)
- [Python sqlite3 Module](https://docs.python.org/3/library/sqlite3.html)

## Required Architecture Changes

Not applicable - this is the first feature being designed. No existing architecture to conflict with.

## Implementation Priorities

1. **Database Layer and Metadata Schema** - Set up SQLite connection management, create the three metadata tables (`user_tables`, `user_columns`, `user_tables_to_columns`), and implement the functions for querying/inserting metadata. This is the foundation everything else depends on.
   - *Dependencies*: None
   - *Rationale*: All other features depend on the database layer

2. **POST /tables Endpoint (Create Table)** - Implement table creation end-to-end: Pydantic models, table service validation, metadata insertion, and data table DDL. Include the `InvalidArgumentsError` exception handler.
   - *Dependencies*: Database layer (Priority 1)
   - *Rationale*: Tables must exist before any other operation

3. **Row CRUD Endpoints (POST/GET/PUT/DELETE rows)** - Implement row insertion, querying (with pagination and filtering), updating, and deletion. Include type validation.
   - *Dependencies*: Create table (Priority 2)
   - *Rationale*: Core data operations; validates the end-to-end flow works

4. **PATCH /tables/{table_id}/schema Endpoint (Update Schema)** - Implement add and remove columns with all validation rules. This is more complex due to ALTER TABLE operations.
   - *Dependencies*: Create table and row CRUD (Priorities 2-3)
   - *Rationale*: Schema modification is the most complex operation; having row CRUD working first allows thorough testing of how schema changes affect existing data

5. **Comprehensive Testing** - Write unit tests for services and integration tests for all endpoints covering all error conditions.
   - *Dependencies*: All endpoints (Priorities 1-4)
   - *Rationale*: Tests can be written incrementally alongside each priority, but a comprehensive test pass should be done after all endpoints are implemented

## Implementation Discoveries

_This section will be populated during implementation as the team learns new things about design assumptions, API behaviors, performance characteristics, etc._

## Open Questions

None - all requirements have been specified by the user in sufficient detail.

## Alternatives Considered

1. **SQLAlchemy ORM vs raw sqlite3**: An ORM could simplify some operations, but since table schemas are dynamic and user-defined, ORM model classes cannot be pre-defined. Raw SQL via `sqlite3` is more natural for this use case and avoids the complexity of dynamic ORM model generation.

2. **UUID vs Random Integer for Row IDs**: UUIDs would eliminate collision risk entirely, but the user requirements specify a random integer. UUIDs would also use more storage and be slower for comparisons.

3. **Flask vs FastAPI**: Flask is simpler but lacks built-in request validation (Pydantic), async support, and automatic OpenAPI docs. FastAPI provides these out of the box, reducing boilerplate code.

4. **Separate Database Files vs Single File**: Using separate SQLite files per user table would provide isolation but complicate joins and metadata management. A single database file with prefixed table names is simpler and sufficient for this use case.
