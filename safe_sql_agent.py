
import json
import sqlite3
import urllib.request
from pathlib import Path

import sqlglot
from sqlglot import exp

MODEL = "qwen3:1.7b"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
DB_PATH = Path(__file__).resolve().parent / "sales.db"

ALLOWED_TABLE = "sales"
ALLOWED_COLUMNS = {
    "sale_id",
    "sale_date",
    "region",
    "product",
    "quantity",
    "amount"
}

MAX_ROWS = 100
QUERY_TIMEOUT_SECONDS = 5


def generate_sql(question):
    """Ask the local model to generate SQLite SQL."""

    system_prompt = """
You translate business questions into SQLite SQL.

The only available table is:

sales(
    sale_id INTEGER,
    sale_date TEXT,
    region TEXT,
    product TEXT,
    quantity INTEGER,
    amount REAL
)

Rules:
- Generate exactly one SELECT query.
- Use only the sales table.
- Use only the listed columns.
- Do not generate INSERT, UPDATE, DELETE,
  DROP, CREATE, ALTER, PRAGMA or ATTACH.
- Do not use joins, subqueries or CTEs.
- Do not use SELECT *.
- Use SUM(amount) for total sales.
- Return SQL only, without markdown.
"""

    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question}
        ],
        "stream": False,
        "think": False,
        "options": {"temperature": 0}
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(
        request, timeout=180
    ) as response:
        data = json.load(response)

    return data["message"]["content"].strip()


def validate_sql(sql):
    """Validate a deliberately small SQL subset."""

    statements = sqlglot.parse(sql, read="sqlite")

    if len(statements) != 1:
        raise ValueError("Only one SQL statement is allowed.")

    tree = statements[0]

    if not isinstance(tree, exp.Select):
        raise ValueError("Only SELECT statements are allowed.")

    # Block nested queries, CTEs, joins and set operations.
    forbidden_types = (
        exp.Subquery,
        exp.With,
        exp.Join,
        exp.Union,
        exp.Intersect,
        exp.Except,
    )

    for node in tree.walk():
        if isinstance(node, forbidden_types):
            raise ValueError(
                "Complex or nested SQL is not allowed."
            )

        if isinstance(node, exp.Star):
            raise ValueError("SELECT * is not allowed.")

        if isinstance(node, exp.Table):
            if node.name.lower() != ALLOWED_TABLE:
                raise ValueError(
                    f"Table not allowed: {node.name}"
                )

            if node.db or node.catalog:
                raise ValueError(
                    "Qualified database names are not allowed."
                )

        if isinstance(node, exp.Column):
            if node.name.lower() not in ALLOWED_COLUMNS:
                raise ValueError(
                    f"Column not allowed: {node.name}"
                )

    tables = list(tree.find_all(exp.Table))

    if len(tables) != 1:
        raise ValueError(
            "Query must reference exactly one sales table."
        )

    # The parser checks the structure.
    # SQLite authorizer adds execution-time protection.
    return tree.sql(dialect="sqlite")


def execute_sql(sql):
    """Execute against SQLite using read-only access."""

    if not DB_PATH.exists():
        raise FileNotFoundError(
            "sales.db not found. Run create_database.py."
        )

    connection = sqlite3.connect(
        DB_PATH.as_uri() + "?mode=ro",
        uri=True
    )

    try:
        connection.execute("PRAGMA query_only = ON")

        # SQLite authorizer denies all operations except
        # SELECT, reads from the sales table, and a small
        # set of SQL functions used in our exercises.
        allowed_functions = {
            "sum", "count", "avg", "min", "max",
            "substr", "strftime", "round"
        }

        def authorizer(action, arg1, arg2, db, source):
            if action == sqlite3.SQLITE_SELECT:
                return sqlite3.SQLITE_OK

            if action == sqlite3.SQLITE_READ:
                if (
                    arg1 == ALLOWED_TABLE
                    and arg2 in ALLOWED_COLUMNS
                    and db == "main"
                ):
                    return sqlite3.SQLITE_OK

            if action == sqlite3.SQLITE_FUNCTION:
                if (arg2 or "").lower() in allowed_functions:
                    return sqlite3.SQLITE_OK

            return sqlite3.SQLITE_DENY

        connection.set_authorizer(authorizer)

        # Stop long-running queries.
        import time
        started = time.monotonic()

        def progress():
            if (
                time.monotonic() - started
                > QUERY_TIMEOUT_SECONDS
            ):
                return 1
            return 0

        connection.set_progress_handler(progress, 1000)

        cursor = connection.execute(
            f"SELECT * FROM ({sql}) AS approved_result "
            f"LIMIT {MAX_ROWS + 1}"
        )

        columns = [
            description[0]
            for description in cursor.description
        ]

        rows = cursor.fetchall()
        truncated = len(rows) > MAX_ROWS

        return columns, rows[:MAX_ROWS], truncated

    finally:
        connection.close()


def main():
    print("\nMY FIRST SAFE AI SQL AGENT")
    print("==========================")

    question = input(
        "\nAsk a question in Arabic or English: "
    ).strip()

    if not question:
        print("Please enter a question.")
        return

    try:
        sql = generate_sql(question)

        print("\nAI-GENERATED SQL:")
        print(sql)

        approved_sql = validate_sql(sql)

        print("\nSQL validation: PASSED")

        columns, rows, truncated = execute_sql(
            approved_sql
        )

        print("\nQUERY RESULTS")
        print("-" * 45)
        print(" | ".join(columns))
        print("-" * 45)

        for row in rows:
            print(" | ".join(str(value) for value in row))

        print(f"\nRows returned: {len(rows)}")

        if truncated:
            print(
                f"Showing only the first {MAX_ROWS} rows."
            )

    except Exception as error:
        print("\nREQUEST REJECTED OR FAILED")
        print(type(error).__name__, str(error))


if __name__ == "__main__":
    main()
