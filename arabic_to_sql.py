
import json
import urllib.request

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

# Our approved database schema
database_schema = """
Database: SQLite

Table: sales
Columns:
- sale_id INTEGER
- sale_date TEXT (YYYY-MM-DD)
- region TEXT
- product TEXT
- quantity INTEGER
- amount REAL
"""

question = "ما إجمالي المبيعات حسب المنطقة؟"

system_prompt = f"""
You are a SQL query assistant.

Database schema:
{database_schema}

Rules:
1. Generate SQLite SQL only.
2. Use only the sales table.
3. Generate SELECT queries only.
4. Do not use columns outside the schema.
5. Return SQL only, without markdown.
6. Do not execute the query.
"""

payload = {
    "model": "qwen3:1.7b",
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
    result = json.load(response)

sql = result["message"]["content"].strip()

print("\nARABIC QUESTION:")
print(question)

print("\nAI-GENERATED SQL (NOT EXECUTED):")
print(sql)
