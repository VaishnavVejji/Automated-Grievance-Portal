"""
database.py — Real Supabase client.
Uses supabase-py with credentials from .env.
Falls back to a helpful error if credentials are missing.
"""
import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

_client: Client = None

def get_sb() -> Client:
    global _client
    if _client is None:
        url = os.getenv("SUPABASE_URL", "").strip()
        key = os.getenv("SUPABASE_KEY", "").strip()
        if not url or not key:
            raise RuntimeError("SUPABASE_URL and SUPABASE_KEY must be set in .env")
        _client = create_client(url, key)
    return _client


def init_db():
    try:
        sb = get_sb()
        sb.table("complaints").select("id").limit(1).execute()
        print(f"Supabase connected → {os.getenv('SUPABASE_URL')}")
    except Exception as e:
        print(f"⚠ Supabase connection error: {e}")
