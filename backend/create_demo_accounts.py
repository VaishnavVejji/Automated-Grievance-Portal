"""
create_demo_accounts.py — Creates demo dept accounts in Supabase for presentation.
Run: python create_demo_accounts.py
"""
import hashlib, os
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
sb = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

def hash_pw(uid, pw):
    raw = f"{uid}:{pw}:grievance_salt_2026"
    return hashlib.sha256(raw.encode()).hexdigest()

# Demo department accounts (official_id / password)
demo_depts = [
    {
        "official_id": "DEMO001",
        "password":    "demo123",
        "department":  "Public Works Department",
        "district":    "Thiruvananthapuram",
        "locality":    "Pattom",
        "name":        "Demo Officer - PWD",
    },
    {
        "official_id": "DEMO002",
        "password":    "demo123",
        "department":  "Kerala Water Authority",
        "district":    "Thiruvananthapuram",
        "locality":    "Pattom",
        "name":        "Demo Officer - KWA",
    },
    {
        "official_id": "DEMO003",
        "password":    "demo123",
        "department":  "Kerala State Electricity Board",
        "district":    "Thiruvananthapuram",
        "locality":    "Pattom",
        "name":        "Demo Officer - KSEB",
    },
]

print("Creating demo department accounts...")
for d in demo_depts:
    doc = {
        "official_id": d["official_id"],
        "pass_hash":   hash_pw(d["official_id"], d["password"]),
        "department":  d["department"],
        "district":    d["district"],
        "locality":    d["locality"],
        "name":        d["name"],
        "created_at":  datetime.now().isoformat(),
    }
    try:
        sb.table("dept_users").upsert(doc, on_conflict="official_id").execute()
        print(f"  {d['official_id']} / {d['password']}  →  {d['department']}")
    except Exception as e:
        print(f"  {d['official_id']}: error — {e}")

# Verify complaints
res = sb.table("complaints").select("id,category,status,priority").order("id", desc=True).limit(5).execute()
print(f"\nComplaints in Supabase: (showing last 5)")
for c in res.data:
    print(f"  #{c['id']} [{c['category']}] {c['status']} / {c['priority']}")

print("\nDone! Restart the server now.")
