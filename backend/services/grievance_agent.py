"""
grievance_agent.py — Agentic AI core using Gemini function calling.

The agent receives a complaint and autonomously decides what to do:
  - Check department backlog
  - Find similar complaints in the area
  - Update priority if warranted
  - Escalate to the RIGHT level of authority with a specific reason
  - Flag potentially misleading complaints

Escalation hierarchy (meaningful, not just flat):
  Level 1 → Department Officer (receives complaint)
  Level 2 → Department Head       (escalated after 12h or agent decision)
  Level 3 → Municipal Commissioner (escalated after 24h or agent decision)
  Level 4 → District Collector     (only for truly critical, repeated failures)
"""

import os
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
import google.generativeai as genai
from database import get_sb
from email_service import notify_agent_escalation

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# ── Escalation hierarchy contacts (from .env) ─────────────────
ESCALATION_HIERARCHY = {
    2: ("Department Head",           os.getenv("DEPT_HEAD_EMAIL")),
    3: ("Municipal Commissioner",    os.getenv("MUNICIPAL_COMMISSIONER_EMAIL")),
    4: ("District Collector",        os.getenv("DISTRICT_COLLECTOR_EMAIL")),
}

# ── Tool implementations (Python side) ───────────────────────

def _get_department_backlog(department: str) -> dict:
    sb = get_sb()
    res = sb.table("complaints").select("id").eq("department", department).eq("status", "Pending").execute()
    count = len(res.data) if res.data else 0
    return {"department": department, "pending_count": count}


def _find_similar_complaints(category: str, location: str) -> dict:
    sb = get_sb()
    res = sb.table("complaints").select("id,text,status,submitted_at").eq("category", category).execute()
    similar = []
    if res.data and location:
        loc_lower = location.lower()
        for c in res.data:
            c_loc = (c.get("location") or "").lower()
            # Simple substring match on location parts
            if any(part in c_loc for part in loc_lower.split(",") if len(part.strip()) > 3):
                similar.append({"id": c["id"], "status": c["status"]})
    return {"category": category, "location": location, "similar_count": len(similar), "complaints": similar[:5]}


def _update_priority(complaint_id: int, priority: str) -> dict:
    if priority not in ("High", "Medium", "Low"):
        return {"error": "Invalid priority"}
    sb = get_sb()
    sb.table("complaints").update({"priority": priority}).eq("id", complaint_id).execute()
    print(f"[Agent] Priority updated → complaint #{complaint_id} = {priority}")
    return {"complaint_id": complaint_id, "new_priority": priority, "status": "updated"}


def _escalate_complaint(complaint_id: int, level: int, reason: str) -> dict:
    if level not in ESCALATION_HIERARCHY:
        return {"error": f"Invalid escalation level {level}. Use 2, 3, or 4."}

    role, email = ESCALATION_HIERARCHY[level]
    if not email:
        return {"error": f"No email configured for level {level} ({role})"}

    sb = get_sb()
    now = datetime.now().isoformat()

    status_map = {2: "Escalated", 3: "Critical", 4: "Critical"}
    new_status = status_map[level]

    sb.table("complaints").update({
        "status": new_status,
        "escalated_at": now,
        "escalation_reason": reason,
    }).eq("id", complaint_id).execute()

    # Fetch full complaint for email
    res = sb.table("complaints").select("*").eq("id", complaint_id).execute()
    complaint = res.data[0] if res.data else {}

    try:
        notify_agent_escalation(complaint, reason, role, email, level)
    except Exception as e:
        print(f"[Agent] Email error: {e}")

    print(f"[Agent] Escalated complaint #{complaint_id} to Level {level} ({role}) — {reason}")
    return {"complaint_id": complaint_id, "escalated_to": role, "level": level, "status": "escalated"}


# ── Gemini function declarations ──────────────────────────────

TOOLS = [
    genai.protos.Tool(function_declarations=[
        genai.protos.FunctionDeclaration(
            name="get_department_backlog",
            description="Get the number of pending (unresolved) complaints in a department.",
            parameters=genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties={
                    "department": genai.protos.Schema(type=genai.protos.Type.STRING,
                                                      description="Department name e.g. 'Public Works Department'")
                },
                required=["department"]
            )
        ),
        genai.protos.FunctionDeclaration(
            name="find_similar_complaints",
            description="Find other complaints of the same category in the same location area.",
            parameters=genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties={
                    "category": genai.protos.Schema(type=genai.protos.Type.STRING,
                                                    description="Complaint category e.g. 'Pothole'"),
                    "location": genai.protos.Schema(type=genai.protos.Type.STRING,
                                                    description="Location string e.g. 'Pattom, Thiruvananthapuram'")
                },
                required=["category", "location"]
            )
        ),
        genai.protos.FunctionDeclaration(
            name="update_priority",
            description="Update the priority of a complaint. Use when the complaint severity warrants a change.",
            parameters=genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties={
                    "complaint_id": genai.protos.Schema(type=genai.protos.Type.INTEGER),
                    "priority": genai.protos.Schema(type=genai.protos.Type.STRING,
                                                    description="One of: High, Medium, Low")
                },
                required=["complaint_id", "priority"]
            )
        ),
        genai.protos.FunctionDeclaration(
            name="escalate_complaint",
            description=(
                "Escalate the complaint to a specific authority level. "
                "Level 2 = Department Head (12h+ unresolved or urgent). "
                "Level 3 = Municipal Commissioner (24h+ or clustered urgent issues). "
                "Level 4 = District Collector (only for extreme/repeated failures). "
                "Always provide a specific, human-readable reason."
            ),
            parameters=genai.protos.Schema(
                type=genai.protos.Type.OBJECT,
                properties={
                    "complaint_id": genai.protos.Schema(type=genai.protos.Type.INTEGER),
                    "level": genai.protos.Schema(type=genai.protos.Type.INTEGER,
                                                 description="2, 3, or 4"),
                    "reason": genai.protos.Schema(type=genai.protos.Type.STRING,
                                                  description="Specific human-readable reason for escalation")
                },
                required=["complaint_id", "level", "reason"]
            )
        ),
    ])
]

TOOL_DISPATCH = {
    "get_department_backlog": lambda args: _get_department_backlog(args["department"]),
    "find_similar_complaints": lambda args: _find_similar_complaints(args["category"], args.get("location", "")),
    "update_priority": lambda args: _update_priority(int(args["complaint_id"]), args["priority"]),
    "escalate_complaint": lambda args: _escalate_complaint(int(args["complaint_id"]), int(args["level"]), args["reason"]),
}

# ── Agent entry point ─────────────────────────────────────────

def run_agent(complaint: dict, mode: str = "triage"):
    """
    Run the agentic AI for a complaint.
    mode="triage"    → called right after submission (assess priority, group similar)
    mode="escalation" → called by scheduler for stale complaints (decide whether/how to escalate)
    """
    cid = complaint.get("id", "?")
    hours_pending = 0
    if complaint.get("submitted_at"):
        try:
            submitted = datetime.fromisoformat(complaint["submitted_at"])
            hours_pending = (datetime.now() - submitted).total_seconds() / 3600
        except Exception:
            pass

    current_status = complaint.get("status", "Pending")

    # Don't re-process already resolved/closed complaints
    if current_status in ("Resolved", "Closed"):
        return

    print(f"\n[Agent] ── Complaint #{cid} | mode={mode} | {hours_pending:.1f}h old | status={current_status}")

    system_prompt = f"""You are an autonomous grievance management agent for the Kerala State Government.
You have tools to check department workload, find related complaints, update priority, and escalate to the right authority.

Your job:
1. Assess the complaint fairly and intelligently — not just by time rules
2. Check if there are similar complaints nearby (clustered issues are more urgent)
3. If the department is overloaded, consider bumping priority
4. Escalate ONLY when genuinely warranted, to the RIGHT level:
   - Level 2 (Dept Head): complaint is 12+ hours old with no action, OR it is clearly high-impact
   - Level 3 (Municipal Commissioner): 24+ hours, or multiple similar complaints in area, or critical category
   - Level 4 (District Collector): extreme cases only — repeat failure, public safety risk, 48+ hours
5. NEVER escalate a complaint that was recently acknowledged (status: In-Progress)
6. Give specific, human-readable escalation reasons — not generic messages

Complaint details:
- ID: {cid}
- Category: {complaint.get('category', 'Unknown')}
- Department: {complaint.get('department', 'Unknown')}
- Priority (current): {complaint.get('priority', 'Medium')}
- Status: {current_status}
- Location: {complaint.get('location', 'Not specified')}
- Hours pending: {hours_pending:.1f}
- Description: {(complaint.get('text') or '')[:300]}

Mode: {mode}
"""

    model = genai.GenerativeModel("gemini-2.0-flash", tools=TOOLS)
    chat = model.start_chat()
    response = chat.send_message(system_prompt)

    # ── Agentic tool-call loop ────────────────────────────────
    max_rounds = 6
    for round_num in range(max_rounds):
        # Check if Gemini wants to call any tools
        tool_calls = []
        for part in response.parts:
            if hasattr(part, "function_call") and part.function_call.name:
                tool_calls.append(part.function_call)

        if not tool_calls:
            # No more tool calls — agent is done
            final_text = "".join(p.text for p in response.parts if hasattr(p, "text"))
            print(f"[Agent] Decision: {final_text.strip()[:300]}")
            break

        # Execute each tool and return results
        tool_results = []
        for fc in tool_calls:
            tool_name = fc.name
            tool_args = dict(fc.args)
            print(f"[Agent] Tool call: {tool_name}({json.dumps(tool_args, default=str)})")

            if tool_name in TOOL_DISPATCH:
                result = TOOL_DISPATCH[tool_name](tool_args)
            else:
                result = {"error": f"Unknown tool: {tool_name}"}

            print(f"[Agent] Tool result: {json.dumps(result, default=str)}")
            tool_results.append(
                genai.protos.Part(
                    function_response=genai.protos.FunctionResponse(
                        name=tool_name,
                        response={"result": result}
                    )
                )
            )

        response = chat.send_message(tool_results)

    print(f"[Agent] ── Done with complaint #{cid}\n")
