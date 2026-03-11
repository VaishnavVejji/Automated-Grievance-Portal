"""
escalation.py — Agent-driven escalation scheduler.
Runs every 30 min. For each stale/pending complaint, the Gemini agent
decides whether to escalate, to which level, and with what specific reason.
"""
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from database import get_sb

scheduler = BackgroundScheduler(timezone="Asia/Kolkata")


def run_escalation():
    sb = get_sb()
    now = datetime.now()

    # Fetch complaints that need agent review:
    # - Pending for 10+ hours (agent will decide whether to escalate at 12h)
    # - Escalated for 20+ hours (agent will decide whether to push to level 3)
    # This is a wider window — the AGENT decides, not a hard threshold.
    threshold_10h = (now - timedelta(hours=10)).isoformat()
    threshold_20h = (now - timedelta(hours=20)).isoformat()

    # Pending complaints older than 10h
    pending_res = (
        sb.table("complaints")
        .select("*")
        .eq("status", "Pending")
        .lt("submitted_at", threshold_10h)
        .execute()
    )

    # Escalated complaints older than 20h
    escalated_res = (
        sb.table("complaints")
        .select("*")
        .eq("status", "Escalated")
        .lt("submitted_at", threshold_20h)
        .execute()
    )

    stale = (pending_res.data or []) + (escalated_res.data or [])

    if not stale:
        print(f"[Escalation] No stale complaints at {now.strftime('%H:%M')}")
        return

    print(f"[Escalation] Sending {len(stale)} complaint(s) to AI agent for review")

    # Import here to avoid circular import at startup
    from services.grievance_agent import run_agent
    import threading

    for complaint in stale:
        # Run agent per complaint in separate thread
        threading.Thread(
            target=run_agent,
            args=(complaint, "escalation"),
            daemon=True
        ).start()


def start_scheduler():
    scheduler.add_job(run_escalation, "interval", minutes=30, id="escalation_job")
    scheduler.start()
    print("Escalation scheduler started (Agent-driven — runs every 30 min).")


def stop_scheduler():
    scheduler.shutdown(wait=False)
