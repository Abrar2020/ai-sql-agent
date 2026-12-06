
import sqlite3

# Connect to the database.
connection = sqlite3.connect("sales.db")
cursor = connection.cursor()

# Execute a SQL query.
query = """
SELECT
    region,
    SUM(amount) AS total_sales
FROM sales
GROUP BY region
ORDER BY total_sales DESC
"""

cursor.execute(query)
results = cursor.fetchall()

print("TOTAL SALES BY REGION")
print("---------------------")

for region, total_sales in results:
    print(f"{region}: {total_sales:,.2f} SAR")

connection.close()
