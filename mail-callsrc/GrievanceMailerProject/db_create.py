import sqlite3

conn = sqlite3.connect("grievance.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL
)
""")

# Clear existing data (optional but recommended for clean demo)
cursor.execute("DELETE FROM departments")

departments = [
    ("PWD", "aaquibhanan911@gmail.com", "8078086717"),
    ("Electricity", "aaquibhanan911@gmail.com", "8078086717"),
    ("Water", "aaquibhanan911@gmail.com", "8078086717")
]

cursor.executemany(
    "INSERT INTO departments (name, email, phone) VALUES (?, ?, ?)",
    departments
)

conn.commit()
conn.close()

print("Database setup complete.")