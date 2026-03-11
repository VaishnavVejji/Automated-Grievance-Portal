"""
auth_routes.py — Citizen and Department auth endpoints (Supabase)
"""
import hashlib
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database import get_sb

router = APIRouter(prefix="/auth", tags=["auth"])

# ── Helpers ───────────────────────────────────────────────────
def hash_password(phone: str, password: str) -> str:
    raw = f"{phone}:{password}:grievance_salt_2026"
    return hashlib.sha256(raw.encode()).hexdigest()

def _db_error():
    raise HTTPException(503, "Database is currently unavailable. Please try again in a moment.")

# ── Citizen Models ────────────────────────────────────────────
class CitizenRegister(BaseModel):
    name: str
    phone: str
    password: str
    district: str
    locality: str = ""

class CitizenLogin(BaseModel):
    phone: str
    password: str

# ── Department Models ─────────────────────────────────────────
class DeptLogin(BaseModel):
    official_id: str
    password: str
    department: str
    district: str

class DeptRegister(BaseModel):
    official_id: str
    password: str
    department: str
    district: str
    locality: str = ""
    name: str = ""

# ── Citizen Endpoints ─────────────────────────────────────────
@router.post("/citizen/register")
def citizen_register(data: CitizenRegister):
    try:
        sb = get_sb()
        existing = sb.table("users").select("phone").eq("phone", data.phone).execute()
        if existing.data:
            raise HTTPException(400, "Phone number already registered.")
        doc = {
            "name": data.name,
            "phone": data.phone,
            "pass_hash": hash_password(data.phone, data.password),
            "district": data.district,
            "locality": data.locality,
            "joined": datetime.now().strftime("%B %Y"),
            "created_at": datetime.now().isoformat(),
        }
        result = sb.table("users").insert(doc).execute()
        user = result.data[0]
        user.pop("pass_hash", None)
        return {"ok": True, "user": user}
    except HTTPException:
        raise
    except Exception as e:
        print(f"[auth] citizen_register error: {e}")
        _db_error()


@router.post("/citizen/login")
def citizen_login(data: CitizenLogin):
    try:
        sb = get_sb()
        result = sb.table("users").select("*").eq("phone", data.phone).execute()
        if not result.data:
            raise HTTPException(401, "No account found for this phone number.")
        user = result.data[0]
        if user["pass_hash"] != hash_password(data.phone, data.password):
            raise HTTPException(401, "Incorrect password.")
        user.pop("pass_hash", None)
        return {"ok": True, "user": user}
    except HTTPException:
        raise
    except Exception as e:
        print(f"[auth] citizen_login error: {e}")
        _db_error()


# ── Department Endpoints ──────────────────────────────────────
@router.post("/dept/register")
def dept_register(data: DeptRegister):
    try:
        sb = get_sb()
        existing = sb.table("dept_users").select("official_id").eq("official_id", data.official_id).execute()
        if existing.data:
            raise HTTPException(400, "Official ID already registered.")
        doc = {
            "official_id": data.official_id,
            "pass_hash": hash_password(data.official_id, data.password),
            "department": data.department,
            "district": data.district,
            "locality": data.locality,
            "name": data.name,
            "created_at": datetime.now().isoformat(),
        }
        result = sb.table("dept_users").insert(doc).execute()
        user = result.data[0]
        user.pop("pass_hash", None)
        return {"ok": True, "user": user}
    except HTTPException:
        raise
    except Exception as e:
        print(f"[auth] dept_register error: {e}")
        _db_error()


@router.post("/dept/login")
def dept_login(data: DeptLogin):
    try:
        sb = get_sb()
        result = (
            sb.table("dept_users")
            .select("*")
            .eq("official_id", data.official_id)
            .eq("department", data.department)
            .execute()
        )
        if not result.data:
            raise HTTPException(401, "No account found. Contact your department admin.")
        user = result.data[0]
        if user["pass_hash"] != hash_password(data.official_id, data.password):
            raise HTTPException(401, "Incorrect password.")
        user.pop("pass_hash", None)
        return {"ok": True, "user": user}
    except HTTPException:
        raise
    except Exception as e:
        print(f"[auth] dept_login error: {e}")
        _db_error()
