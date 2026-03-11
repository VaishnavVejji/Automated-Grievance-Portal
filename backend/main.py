import os
import shutil
import threading
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional

from database import init_db, get_sb
from auth_routes import router as auth_router
from escalation import start_scheduler, stop_scheduler

from services.category_service import predict_category
from services.priority_service import predict_priority
from services.image_service import predict_image
from services.routing_service import route_department
from services.gemini_service import gemini_classify, gemini_prescreen_image
from services.transcribe_service import transcribe_audio, transcribe_file
from services.grievance_agent import run_agent

# ── App setup ────────────────────────────────────────────────
app = FastAPI(title="Kerala Grievance Portal API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static file serving (uploaded images/voice) ──────────────
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# ── Auth routes ───────────────────────────────────────────────
app.include_router(auth_router)

# ── Startup / Shutdown ────────────────────────────────────────
@app.on_event("startup")
def on_startup():
    init_db()
    start_scheduler()

@app.on_event("shutdown")
def on_shutdown():
    stop_scheduler()

VALID_CATEGORIES = [
    "Pothole",
    "Water Leakage",
    "Power Failure",
    "Streetlight Issue",
    "Sanitation Issue",
    "Invalid Complaint",
]


# ── Transcribe voice to text ─────────────────────────────────
@app.post("/transcribe")
async def transcribe(file: UploadFile = File(...)):
    audio_bytes = await file.read()
    ext = os.path.splitext(file.filename)[1] if file.filename else ".webm"
    try:
        text = transcribe_audio(audio_bytes, suffix=ext or ".webm")
        return {"text": text}
    except Exception as e:
        raise HTTPException(500, f"Transcription failed: {e}")


# ── Call citizen — returns phone for a complaint ───────────────
# Pattern adapted from mail-callsrc/GrievanceMailerProject/app.py
@app.get("/call-citizen/{complaint_id}")
def call_citizen(complaint_id: int):
    sb = get_sb()
    res = sb.table("complaints").select("user_phone").eq("id", complaint_id).execute()
    if not res.data or not res.data[0].get("user_phone"):
        raise HTTPException(404, "Phone number not found for this complaint.")
    return {"status": "success", "phone": res.data[0]["user_phone"]}


# ── Validate complaint before submission ──────────────────────
class ValidateRequest(BaseModel):
    text: str

@app.post("/validate-complaint")
def validate_complaint(body: ValidateRequest):
    """
    Quick Gemini check: is this a real civic grievance?
    Returns {valid: bool, reason: str}
    """
    from services.gemini_service import gemini_classify
    text = body.text.strip()
    if not text:
        return {"valid": True, "reason": ""}  # let image/voice-only complaints through

    try:
        category, _ = gemini_classify(text)
        if category == "Invalid Complaint":
            return {
                "valid": False,
                "reason": "This does not appear to be a valid civic complaint. Please describe a genuine local issue."
            }
    except Exception as e:
        print(f"[Validate] Gemini error: {e}")
        # On error, let the complaint through — don't block the user
    return {"valid": True, "reason": ""}

# ── Submit Complaint ─────────────────────────────────────────
@app.post("/submit")
async def submit(
    text: str = Form(None),
    file: UploadFile = File(None),
    voice_file: UploadFile = File(None),
    user_phone: str = Form(None),
    location: str = Form(None),
):
    sb = get_sb()

    # Require at least one input
    has_text = bool(text and text.strip())
    has_file = bool(file and file.filename)
    has_voice = bool(voice_file and voice_file.filename)
    if not has_text and not has_file and not has_voice:
        raise HTTPException(400, "Please provide a description, image, or voice note.")

    text = text.strip() if has_text else ""

    # Auto-increment ID from Supabase
    last_res = sb.table("complaints").select("id").order("id", desc=True).limit(1).execute()
    complaint_id = (last_res.data[0]["id"] + 1) if last_res.data else 1

    # Local ML keyword fallbacks (used if Gemini fails)
    classify_text = text or "unknown complaint"
    fallback_category = predict_category(classify_text)
    fallback_priority = predict_priority(classify_text)

    image_label = None
    raw_image_bytes = None
    image_filename = None
    voice_filename = None

    # Handle image upload — read bytes & get label, but DON'T save yet
    if file and file.filename:
        raw_image_bytes = await file.read()
        image_label, _ = predict_image(raw_image_bytes)
        # Store extension for later save (after validation)
        image_ext = os.path.splitext(file.filename)[1] or ".jpg"

    voice_transcript = None

    # Handle voice upload — save + auto-transcribe with Whisper
    if voice_file and voice_file.filename:
        voice_bytes = await voice_file.read()
        ext = os.path.splitext(voice_file.filename)[1] or ".webm"
        voice_filename = f"voice_{complaint_id}_{int(datetime.now().timestamp())}{ext}"
        with open(os.path.join(UPLOAD_DIR, voice_filename), "wb") as vf:
            vf.write(voice_bytes)
        # Auto-transcribe using the already-saved file (avoids second temp file on Windows)
        saved_voice_path = os.path.join(UPLOAD_DIR, voice_filename)
        try:
            voice_transcript = transcribe_file(saved_voice_path)
            print(f"[Voice] Transcribed: {voice_transcript[:100]}")
        except Exception as e:
            print(f"[Voice] Transcription failed: {e}")
            # If this is a voice-only complaint (no text), block submission
            if not has_text:
                raise HTTPException(
                    422,
                    "Could not transcribe your voice note. Please speak clearly and try again, or type your complaint instead."
                )

    # If citizen typed nothing, use voice transcript as the complaint text
    classify_text = text or voice_transcript or ""

    # Recompute keyword fallbacks now we have the real text
    if classify_text:
        fallback_category = predict_category(classify_text)
        fallback_priority = predict_priority(classify_text)

    # Single Gemini gate — classify + validate with a hard timeout
    is_image_only = bool(raw_image_bytes) and not classify_text
    from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
    try:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(gemini_classify, classify_text, image_label, raw_image_bytes)
            try:
                final_category, priority = future.result(timeout=20)
            except FuturesTimeout:
                raise Exception("Gemini timed out")


        if final_category == "Invalid Complaint":
            if is_image_only:
                raise HTTPException(
                    status_code=400,
                    detail="Photo rejected: this image does not appear to show a civic infrastructure issue. Only submit photos of potholes, pipe leaks, garbage, power faults, or broken streetlights."
                )
            else:
                # Text complaint Gemini didn't understand — safe to use keyword fallback
                final_category = fallback_category
                priority = fallback_priority
        elif final_category not in VALID_CATEGORIES:
            if is_image_only:
                raise HTTPException(
                    status_code=400,
                    detail="Could not identify a civic issue in this image. Please submit a photo that clearly shows the problem."
                )
            final_category = fallback_category
    except HTTPException:
        raise
    except Exception as e:
        print("GEMINI ERROR:", e)
        if is_image_only:
            raise HTTPException(
                status_code=503,
                detail="AI image validation is temporarily unavailable. Please try again, or add a description to your complaint."
            )
        final_category = fallback_category
        priority = fallback_priority

    # Validation passed — NOW save the image file to disk
    if raw_image_bytes:
        image_filename = f"img_{complaint_id}_{int(datetime.now().timestamp())}{image_ext}"
        with open(os.path.join(UPLOAD_DIR, image_filename), "wb") as fh:
            fh.write(raw_image_bytes)

    department = route_department(final_category)

    # Use transcript as text if no text was typed
    stored_text = text or voice_transcript or ""

    complaint = {
        "id": complaint_id,
        "user_phone": user_phone,
        "text": stored_text,
        "category": final_category,
        "priority": priority,
        "department": department,
        "status": "Pending",
        "submitted_at": datetime.now().isoformat(),
        "image_url": f"/uploads/{image_filename}" if image_filename else None,
        "voice_url": f"/uploads/{voice_filename}" if voice_filename else None,
        "escalation_reason": None,
        "location": location or None,
    }

    result = sb.table("complaints").insert(complaint).execute()
    saved = result.data[0] if result.data else complaint

    # Trigger agentic AI in background — non-blocking
    threading.Thread(target=run_agent, args=(saved, "triage"), daemon=True).start()

    return saved


# ── Get complaints by user phone ─────────────────────────────
@app.get("/my-complaints/{phone}")
def get_my_complaints(phone: str):
    sb = get_sb()
    result = (
        sb.table("complaints")
        .select("*")
        .eq("user_phone", phone)
        .order("id", desc=True)
        .execute()
    )
    return result.data or []


# ── Get complaints by department ─────────────────────────────
@app.get("/complaints/{department}")
def get_department_complaints(department: str):
    sb = get_sb()
    if department == "all":
        result = sb.table("complaints").select("*").order("id", desc=True).execute()
        return result.data or []
    else:
        # Primary department complaints
        primary = (
            sb.table("complaints")
            .select("*")
            .eq("department", department)
            .order("id", desc=True)
            .execute()
        )
        primary_ids = {c["id"] for c in (primary.data or [])}

        # Also fetch ALL complaints and filter for cross-referred ones
        try:
            all_res = sb.table("complaints").select("id,cc_departments").execute()
            referred_ids = []
            for c in (all_res.data or []):
                raw = c.get("cc_departments") or "[]"
                try:
                    import json
                    depts = json.loads(raw) if isinstance(raw, str) else (raw or [])
                    if department in depts and c["id"] not in primary_ids:
                        referred_ids.append(c["id"])
                except Exception:
                    pass

            if referred_ids:
                referred_res = (
                    sb.table("complaints")
                    .select("*")
                    .in_("id", referred_ids)
                    .execute()
                )
                combined = (primary.data or []) + (referred_res.data or [])
                combined.sort(key=lambda x: x.get("id", 0), reverse=True)
                return combined
        except Exception as e:
            print(f"[Refer] Could not fetch cc_departments: {e}")

        return primary.data or []



# ── Update complaint status ──────────────────────────────────
class StatusUpdate(BaseModel):
    status: str
    reason: Optional[str] = None

@app.patch("/complaints/{complaint_id}/status")
def update_complaint_status(complaint_id: int, body: StatusUpdate):
    from email_service import notify_escalated, notify_critical
    from services.gemini_service import get_resolution_suggestions
    sb = get_sb()

    updates = {"status": body.status, "updated_at": datetime.now().isoformat()}
    if body.status in ("Escalated", "Critical") and body.reason:
        updates["escalation_reason"] = body.reason

    result = (
        sb.table("complaints")
        .update(updates)
        .eq("id", complaint_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(404, "Complaint not found")

    updated = result.data[0]

    # Generate resolution suggestions + send email
    try:
        if body.status in ("Escalated", "Critical"):
            suggestions = get_resolution_suggestions(updated)
        if body.status == "Escalated":
            notify_escalated(updated, body.reason, suggestions)
        elif body.status == "Critical":
            notify_critical(updated, suggestions)
    except Exception as e:
        print(f"[Email] Manual escalation email error: {e}")

    return updated


# ── Cancel complaint (citizen) ────────────────────────────────
@app.patch("/complaints/{complaint_id}/cancel")
def cancel_complaint(complaint_id: int):
    """
    Allow a citizen to cancel their own complaint.
    Only allowed if the complaint is still 'Pending'.
    """
    sb = get_sb()
    res = sb.table("complaints").select("status").eq("id", complaint_id).execute()
    if not res.data:
        raise HTTPException(404, "Complaint not found")
    current_status = res.data[0].get("status", "")
    if current_status != "Pending":
        raise HTTPException(
            400,
            f"Cannot cancel a complaint that is already '{current_status}'. "
            "Only Pending complaints can be cancelled."
        )
    result = (
        sb.table("complaints")
        .update({"status": "Cancelled", "updated_at": datetime.now().isoformat()})
        .eq("id", complaint_id)
        .execute()
    )
    return result.data[0] if result.data else {"status": "Cancelled"}


# ── Merge duplicate complaints (dept) ────────────────────────
class MergeRequest(BaseModel):
    duplicate_of: int   # ID of the primary complaint this one is a duplicate of

@app.patch("/complaints/{complaint_id}/merge")
def merge_complaint(complaint_id: int, body: MergeRequest):
    """
    Mark a complaint as a Duplicate of another.
    Department use only — closes the duplicate and links it to the primary.
    """
    sb = get_sb()
    if complaint_id == body.duplicate_of:
        raise HTTPException(400, "A complaint cannot be a duplicate of itself.")
    # Ensure primary exists
    primary = sb.table("complaints").select("id").eq("id", body.duplicate_of).execute()
    if not primary.data:
        raise HTTPException(404, f"Primary complaint {body.duplicate_of} not found.")
    result = (
        sb.table("complaints")
        .update({
            "status": "Duplicate",
            "escalation_reason": f"Marked as duplicate of KL-{str(body.duplicate_of).zfill(4)}",
            "updated_at": datetime.now().isoformat(),
        })
        .eq("id", complaint_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(404, "Complaint not found")
    return result.data[0]


# ── Refer complaint to extra departments ─────────────────────
import json as _json

class ReferRequest(BaseModel):
    departments: list  # list of department name strings

@app.patch("/complaints/{complaint_id}/refer")
def refer_complaint(complaint_id: int, body: ReferRequest):
    """
    Add one or more departments as collaborators on a complaint.
    They will see it in their dashboard and can mark their part as resolved.
    """
    sb = get_sb()
    res = sb.table("complaints").select("*").eq("id", complaint_id).execute()
    if not res.data:
        raise HTTPException(404, "Complaint not found")
    c = res.data[0]
    primary_dept = c.get("department", "")

    # Merge with existing cc_departments
    existing_raw = c.get("cc_departments") or "[]"
    try:
        existing = _json.loads(existing_raw) if isinstance(existing_raw, str) else (existing_raw or [])
    except Exception:
        existing = []
    # Avoid adding primary or duplicates
    new_depts = list(set(existing + [d for d in body.departments if d and d != primary_dept]))
    
    # Initialize dept_resolutions for any new dept
    res_raw = c.get("dept_resolutions") or "{}"
    try:
        resolutions = _json.loads(res_raw) if isinstance(res_raw, str) else (res_raw or {})
    except Exception:
        resolutions = {}
    for d in new_depts:
        if d not in resolutions:
            resolutions[d] = "Pending"
    # Primary department starts as In-Progress if it doesn't have a resolution yet
    if primary_dept and primary_dept not in resolutions:
        resolutions[primary_dept] = "Pending"

    result = (
        sb.table("complaints")
        .update({
            "cc_departments": _json.dumps(new_depts),
            "dept_resolutions": _json.dumps(resolutions),
            "updated_at": datetime.now().isoformat(),
        })
        .eq("id", complaint_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(404, "Complaint not found")
    return result.data[0]


# ── Per-department resolution ─────────────────────────────────
class DeptResolveRequest(BaseModel):
    department: str
    resolved: bool = True   # True = mark done, False = revert to Pending

@app.patch("/complaints/{complaint_id}/dept-resolve")
def dept_resolve(complaint_id: int, body: DeptResolveRequest):
    """
    Let an individual department mark their part as resolved.
    If all departments (primary + cc) have resolved, set overall status to Resolved.
    """
    sb = get_sb()
    res = sb.table("complaints").select("*").eq("id", complaint_id).execute()
    if not res.data:
        raise HTTPException(404, "Complaint not found")
    c = res.data[0]
    primary_dept = c.get("department", "")

    res_raw = c.get("dept_resolutions") or "{}"
    try:
        resolutions = _json.loads(res_raw) if isinstance(res_raw, str) else (res_raw or {})
    except Exception:
        resolutions = {}

    resolutions[body.department] = "Resolved" if body.resolved else "Pending"

    # Determine if all involved depts have resolved
    cc_raw = c.get("cc_departments") or "[]"
    try:
        cc_depts = _json.loads(cc_raw) if isinstance(cc_raw, str) else (cc_raw or [])
    except Exception:
        cc_depts = []
    all_depts = list(set([primary_dept] + cc_depts))
    all_done = all(resolutions.get(d) == "Resolved" for d in all_depts if d)

    updates = {
        "dept_resolutions": _json.dumps(resolutions),
        "updated_at": datetime.now().isoformat(),
    }
    if all_done:
        updates["status"] = "Resolved"
    elif c.get("status") not in ("Escalated", "Critical", "Cancelled", "Duplicate"):
        updates["status"] = "In-Progress"

    result = (
        sb.table("complaints")
        .update(updates)
        .eq("id", complaint_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(404, "Complaint not found")
    return result.data[0]
