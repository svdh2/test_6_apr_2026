"""DDL and DML operations for user data tables."""

import sqlite3

TYPE_MAP = {
    "string": "TEXT",
    "number": "REAL",
    "boolean": "INTEGER",
}


def create_data_table(
    conn: sqlite3.Connection,
    table_id: int,
    columns: list[tuple[str, str]],
) -> None:
    """Create a data table with the given columns.

    Args:
        conn: SQLite connection to use.
        table_id: The table ID used to form the table name (data_table_{id}).
        columns: List of (column_name, sql_type) tuples. Column names should
            already include the col_ prefix.
    """
    col_defs = ", ".join(f"col_{name} {sql_type}" for name, sql_type in columns)
    table_name = f"data_table_{table_id}"
    if col_defs:
        ddl = f"CREATE TABLE {table_name} (__row_id__ INTEGER UNIQUE NOT NULL, {col_defs})"
    else:
        ddl = f"CREATE TABLE {table_name} (__row_id__ INTEGER UNIQUE NOT NULL)"
    conn.execute(ddl)
