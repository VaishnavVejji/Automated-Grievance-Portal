"""
setup_supabase.py — Creates tables in Supabase and migrates local SQLite data.
Run once: python setup_supabase.py
"""
import os, sqlite3, json
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")
sb = create_client(url, key)

# ── Step 1: Create tables via Supabase RPC (raw SQL) ─────────
SQL = """
CREATE TABLE IF NOT EXISTS users (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    phone       TEXT UNIQUE NOT NULL,
    pass_hash   TEXT NOT NULL,
    district    TEXT,
    locality    TEXT,
    joined      TEXT,
    created_at  TEXT
);

CREATE TABLE IF NOT EXISTS dept_users (
    id          SERIAL PRIMARY KEY,
    official_id TEXT UNIQUE NOT NULL,
    pass_hash   TEXT NOT NULL,
    department  TEXT,
    district    TEXT,
    locality    TEXT,
    name        TEXT,
    created_at  TEXT
);

CREATE TABLE IF NOT EXISTS complaints (
    id                INTEGER UNIQUE NOT NULL,
    user_phone        TEXT,
    text              TEXT,
    category          TEXT,
    priority          TEXT,
    department        TEXT,
    status            TEXT DEFAULT 'Pending',
    submitted_at      TEXT,
    updated_at        TEXT,
    escalated_at      TEXT,
    critical_at       TEXT,
    escalation_reason TEXT,
    image_url         TEXT,
    voice_url         TEXT,
    location          TEXT
);
"""

print("Creating tables...")
try:
    sb.rpc("exec_sql", {"sql": SQL}).execute()
    print("Tables created via RPC.")
except Exception as e:
    print(f"RPC method not available ({e})")
    print("Please create the tables manually in Supabase SQL Editor:")
    print("Go to: https://supabase.com/dashboard/project/dcnopqmemvafkelnjxsu/sql/new")
    print()
    print(SQL)
    print()
    print("After creating tables, re-run this script to migrate data.")
    exit(0)

# ── Step 2: Migrate local SQLite data ────────────────────────
DB_PATH = Path(__file__).parent / "grievance.db"
if not DB_PATH.exists():
    print("No local grievance.db found — skipping migration.")
    exit(0)

con = sqlite3.connect(DB_PATH)
con.row_factory = sqlite3.Row

for table in ["users", "dept_users", "complaints"]:
    rows = [dict(r) for r in con.execute(f"SELECT * FROM {table}").fetchall()]
    if not rows:
        print(f"  {table}: empty, skipping")
        continue
    try:
        sb.table(table).upsert(rows).execute()
        print(f"  {table}: migrated {len(rows)} rows")
    except Exception as e:
        print(f"  {table}: migration error — {e}")

con.close()
print("Done!")
