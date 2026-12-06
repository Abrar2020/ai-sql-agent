
import sqlite3
from pathlib import Path

# Database path
DB_PATH = Path(__file__).resolve().parent / "sales.db"


def initialize_database():

    connection = sqlite3.connect(DB_PATH)

    try:
        cursor = connection.cursor()

        # Create sales table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            sale_id INTEGER PRIMARY KEY,
            sale_date TEXT NOT NULL,
            region TEXT NOT NULL,
            product TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            amount REAL NOT NULL
        )
        """)

        # Sample sales data
        sales_data = [
            (1, "2026-01-05", "Riyadh", "Laptop", 2, 8000),
            (2, "2026-01-10", "Jeddah", "Monitor", 3, 4500),
            (3, "2026-02-03", "Riyadh", "Keyboard", 5, 1500),
            (4, "2026-02-12", "Dammam", "Laptop", 1, 4000),
            (5, "2026-03-08", "Jeddah", "Laptop", 2, 8000),
            (6, "2026-03-15", "Riyadh", "Monitor", 4, 6000),
            (7, "2026-03-20", "Dammam", "Keyboard", 3, 900),
            (8, "2026-04-02", "Jeddah", "Monitor", 2, 3000)
        ]

        # Insert records without duplicate IDs
        cursor.executemany("""
        INSERT OR IGNORE INTO sales
        (sale_id, sale_date, region, product, quantity, amount)
        VALUES (?, ?, ?, ?, ?, ?)
        """, sales_data)

        connection.commit()

    finally:
        connection.close()

    return DB_PATH


if __name__ == "__main__":
    initialize_database()
    print("Database created successfully!")
    print("Sample sales records inserted.")