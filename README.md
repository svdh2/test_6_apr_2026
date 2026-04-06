# test_6_apr_2026

# prompt

Data Tables API

## Overview

Build a simple REST API for a flexible "data table" system that allows users to create "tables" with custom schemas and store/retrieve data. Think of it as a lightweight Airtable or database-as-a-service. 

**Technology:** Any stack you prefer; should be backend/API/database, no frontend needed.

---

## Core Concept

Users should be able to:
1. Create tables with custom column definitions
2. Modify table schemas (add/remove/edit columns)
3. Insert and query data from their tables
4. Delete tables

Example flow:
```
1. Create table "customers" with columns: name (string), age (number), active (boolean)
2. Insert row: {"name": "Alice", "age": 30, "active": true}
3. Query all rows
4. Add new column "email" (string)
5. Update existing row with email value
```

---

## Requirements

### APIs to Implement (4 endpoints)

A rest API implemented in a python server. 
**1. Create Table**
- `POST /tables`
- Body: `{"name": "customers", "columns": [{"name": "email", "type": "string"}, ...]}`
- Creates table with specified schema
- Returns table ID

**2. Update Schema**
- `PATCH /tables/{table_id}/schema`
- Body: `{"add_columns": [...], "remove_columns": ["column_name"]}`
- Adds or removes columns from existing table
- Handles data migration for removed columns
- add_columns has the same data format as the columns field of the `POST /tables` endpoint

**3. Get Table Data**
- `GET /tables/{table_id}/rows`
- Query params: optional filtering/pagination
- Returns all rows with data

**4. Insert/Update/Delete Rows**
- `POST /tables/{table_id}/rows` - Insert new row
- `PUT /tables/{table_id}/rows/{row_id}` - Update row
- `DELETE /tables/{table_id}/rows/{row_id}` - Delete row

### Column Types (Support 3 types)
- `string` - text values
- `number` - numeric values (int or float)
- `boolean` - true/false

### Error handling
- `POST /tables` returns an invalid arguments error if:
  - a table with the same name already exists
  - if any name in the columns argument is present more than once
  - if the type of a colum is not one of the 3 supported ones.
- `PATCH /tables/{table_id}/schema` returns an invalid arguments error if:
  - no table with the table_id exists
  - if any name in the add_columns argument is present more than once or is already present in the table
  - if any name in the remove_columns is not in the table
  - if the type of a columns in add_columns argument is not one of the 3 supported ones.
- `GET /tables/{table_id}/rows` returns an invalid arguments error if no table exists with the id {table_id}
- `PUT /tables/{table_id}/rows/{row_id}`  and `DELETE /tables/{table_id}/rows/{row_id}`returns an invalid arguments error if:
  - no table exists with the id {table_id}
  - no raw in the instance of the table {table_id} contains a row with {row_id} as key



### Constraints
- Maximum 500 columns per table
- Column names must be unique within a table
- Handle basic validation (type checking)

### Datastorage requirements

The data should be stored in a sqlite.

The data in sqlite will be organized as follows:
- A meta_data schema that contains:
  - a table user_tables to keep track of the tables created by calls to the end point `POST /tables`
  - a table user_columns to keep track of the columns created by calls to the end point `PATCH /tables/{table_id}/schema`
  - a table user_tables_to_columns that joins the user_tables to user_columns according to the `table_id` from the call `PATCH /tables/{table_id}/schema` or the call `POST /tables` that created the column.
- A data schema that contains:
  - a table for each row in meta_data.user_tables. The table will have a column for each column in user_columns that are joined by the user_tables_to_columns table. There will be one extra column `__row_id__` that will be a unique identifier of the row, it is a random generate integer create when the row is created by the endpoint PUT /tables/{table_id}/rows/{row_id}. The __row_id__ column needs to have the unique constraint.


---

## What We're Evaluating

1. **Project structure & code**
   - Is there a clear readme with _working_ instructions for how to run the code locally OR against a deployed instance
   - Can we run the code + our internal automated tests against the deliverable?

1. **Schema Design**
   - What are the tradeoffs of your approach?
   - What does the backend data storage look like and why was that chosen

2. **API Design**
   - RESTful design and endpoint structure. Matches the API spec above
   - Request/response formats. HTTP statuses as expected
   - Error handling

4. **Code Quality**
   - Clean, readable code
   - Basic error handling
   - Simple tests (bonus)

---

## Deliverables

1. **Code**: Working implementation - If its not fully complete, include comments on what remains
2. **README**:
   - Setup instructions
   - API documentation with example requests
   - Design decisions (diagram(s), explanations, etc.)
   - Known limitations
3. **Example**: A simple script or curl commands showing the APIs in action

## Bonus Points

- Basic filtering on GET endpoint (e.g., `?filter[name]=Alice`)
- A few unit tests
- Docker setup for easy running

---

## Notes

- Focus on core functionality over edge cases
- We value clear thinking + explanations over perfect code
- Document any assumptions you make

# Good luck!

brianduimstra-plenfuf
travis-white-6