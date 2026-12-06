
from safe_sql_agent import validate_sql

test_queries = [
    "SELECT region, SUM(amount) FROM sales GROUP BY region",
    "DELETE FROM sales",
    "SELECT * FROM sales",
    "SELECT name FROM sqlite_master",
    "SELECT region FROM sales; DROP TABLE sales",
    "SELECT region FROM sales JOIN customers ON 1=1"
]

for sql in test_queries:
    try:
        validate_sql(sql)
        print("ALLOWED:", sql)
    except Exception as error:
        print("BLOCKED:", sql)
        print("  Reason:", error)
