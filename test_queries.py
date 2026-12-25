
import sqlite3
from pathlib import Path

db = sqlite3.connect("bluestock_mf.db")
db.execute("PRAGMA foreign_keys = ON")

queries = Path("queries.sql").read_text(encoding="utf-8")
statements = [q.strip() for q in queries.split(";") if q.strip()]

print(f"Testing {len(statements)} SQL queries\n")

for i, query in enumerate(statements, 1):
    try:
        cursor = db.execute(query)
        rows = cursor.fetchall()
        print(f"QUERY {i}: SUCCESS ({len(rows)} rows)")
        for row in rows[:5]:
            print("  ", row)
    except Exception as error:
        print(f"QUERY {i}: FAILED - {error}")

print("\nForeign key violations:")
print(db.execute("PRAGMA foreign_key_check").fetchall())

db.close()
