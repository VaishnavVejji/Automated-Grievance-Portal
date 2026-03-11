"""
email_service.py — Escalation email notifications with resolution action plans
"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

SENDER_EMAIL                  = os.getenv("SENDER_EMAIL")
APP_PASSWORD                  = os.getenv("APP_PASSWORD")
DEPT_HEAD_EMAIL               = os.getenv("DEPT_HEAD_EMAIL", SENDER_EMAIL)
MUNICIPAL_COMMISSIONER_EMAIL  = os.getenv("MUNICIPAL_COMMISSIONER_EMAIL", SENDER_EMAIL)
DISTRICT_COLLECTOR_EMAIL      = os.getenv("DISTRICT_COLLECTOR_EMAIL", SENDER_EMAIL)


def _send(to_email: str, subject: str, body_html: str):
    """Send HTML email via Gmail SMTP."""
    if not SENDER_EMAIL or not APP_PASSWORD:
        print("[Email] SMTP credentials not set — skipping email.")
        return
    try:
        msg = MIMEMultipart("alternative")
        msg["From"]    = SENDER_EMAIL
        msg["To"]      = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body_html, "html"))
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.ehlo()
            server.starttls()
            server.login(SENDER_EMAIL, APP_PASSWORD)
            server.send_message(msg)
        print(f"[Email] Sent '{subject}' → {to_email}")
    except Exception as e:
        print(f"[Email] Failed to send email: {e}")


def _steps_html(steps: list) -> str:
    """Render resolution steps as a numbered list."""
    if not steps:
        return ""
    items = "".join(
        f'<li style="margin-bottom:6px;color:#1e293b;font-size:14px;line-height:1.6">{i+1}. {s}</li>'
        for i, s in enumerate(steps)
    )
    return f"""
    <p style="margin:20px 0 8px;font-size:14px;font-weight:700;color:#1e293b">Recommended Action Plan:</p>
    <ol style="margin:0;padding:0 0 0 18px;color:#1e293b">{items}</ol>"""


def _official_email(header_line: str, subheader: str, rows: list, reason_label: str, 
                    reason_text: str, description: str, steps_html: str, footer: str) -> str:
    """
    Renders a clean, formal government email body.
    No coloured boxes — plain white with black text and a thin top border for identity.
    """
    # Build the key-value detail table
    table_rows = "".join(
        f'<tr>'
        f'<td style="padding:7px 12px 7px 0;font-size:13px;font-weight:600;color:#374151;white-space:nowrap;vertical-align:top;width:160px">{k}</td>'
        f'<td style="padding:7px 0;font-size:13px;color:#1e293b;vertical-align:top">{v}</td>'
        f'</tr>'
        for k, v in rows
    )

    return f"""
    <div style="font-family:Georgia,'Times New Roman',serif;max-width:640px;margin:auto;background:#ffffff;color:#1e293b">

      <!-- Government header bar -->
      <div style="border-top:5px solid #003580;padding:28px 36px 20px;border-bottom:1px solid #d1d5db">
        <p style="margin:0 0 2px;font-size:11px;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;color:#003580;font-family:Arial,sans-serif">
          Government of Kerala &nbsp;·&nbsp; Grievance Redressal Portal
        </p>
        <h1 style="margin:8px 0 4px;font-size:18px;font-weight:700;color:#111827;font-family:Arial,sans-serif;line-height:1.3">
          {header_line}
        </h1>
        <p style="margin:0;font-size:13px;color:#6b7280;font-family:Arial,sans-serif">{subheader}</p>
      </div>

      <!-- Body -->
      <div style="padding:28px 36px;font-size:14px;line-height:1.7;color:#1e293b;font-family:Arial,sans-serif">

        <!-- Detail table -->
        <table style="width:100%;border-collapse:collapse;margin-bottom:22px;border-bottom:1px solid #e5e7eb">
          {table_rows}
        </table>

        <!-- Reason / Analysis -->
        <p style="margin:0 0 6px;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:#374151">
          {reason_label}
        </p>
        <p style="margin:0 0 22px;font-size:14px;color:#1e293b;line-height:1.7">{reason_text}</p>

        <!-- Citizen description -->
        <p style="margin:0 0 6px;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;color:#374151">
          Citizen Complaint
        </p>
        <p style="margin:0 0 22px;font-size:14px;color:#374151;line-height:1.7;font-style:italic">
          &ldquo;{description}&rdquo;
        </p>

        {steps_html}

        <!-- Divider -->
        <hr style="border:none;border-top:1px solid #e5e7eb;margin:28px 0" />

        <!-- Footer instruction -->
        <p style="margin:0 0 18px;font-size:14px;color:#1e293b">{footer}</p>

        <p style="margin:0;font-size:13px;color:#6b7280">
          This is a system-generated notification from the Kerala State Grievance Portal.<br>
          Please do not reply to this email directly.
        </p>
      </div>

      <!-- Official footer -->
      <div style="padding:14px 36px;border-top:1px solid #d1d5db;background:#f9fafb">
        <p style="margin:0;font-size:11px;color:#9ca3af;font-family:Arial,sans-serif">
          Kerala State Grievance Redressal Portal &nbsp;|&nbsp; Government of Kerala
        </p>
      </div>

    </div>"""


def notify_escalated(complaint: dict, reason: str = None, suggestions: list = None):
    """Email dept head when a complaint is escalated."""
    from services.gemini_service import get_resolution_suggestions, get_escalation_analysis
    cid   = f"KL-{str(complaint.get('id', '?')).zfill(4)}"
    cat   = complaint.get("category", "Unknown")
    text  = complaint.get("text", "")[:300] or "No description provided."
    loc   = complaint.get("location", "Not specified")
    dept  = complaint.get("department", "Concerned Department")
    r     = reason or complaint.get("escalation_reason", "Auto-escalated after 12 hours without resolution")
    steps = suggestions or get_resolution_suggestions(complaint)
    analysis = get_escalation_analysis(complaint, r, level="Escalated")

    subject = f"Official Notice: Complaint {cid} — Escalation & Action Required [{cat}]"
    body = _official_email(
        header_line=f"Escalation Notice — Complaint {cid}",
        subheader=f"Issued to: {dept} | Category: {cat}",
        rows=[
            ("Complaint Reference", f"<strong>{cid}</strong>"),
            ("Category", cat),
            ("Department", dept),
            ("Location", loc),
            ("Status", "Escalated"),
        ],
        reason_label="Reason for Escalation",
        reason_text=r,
        description=text,
        steps_html=_steps_html(steps) + (
            f'<p style="margin:22px 0 0;font-size:14px;color:#1e293b">'
            f'You are hereby <strong>requested to take immediate action</strong> on the above complaint. '
            f'The complaint is recorded in the portal under reference {cid} and is awaiting status update. '
            f'If no action is taken within <strong>24 hours</strong>, this matter will be further escalated to the District Collector.</p>'
        ),
        footer=(
            f"You are requested to review this matter and update the complaint status in the grievance portal "
            f"to <em>In-Progress</em> or <em>Resolved</em> at the earliest."
        ),
    )
    _send(DEPT_HEAD_EMAIL, subject, body)


def notify_critical(complaint: dict, suggestions: list = None):
    """Email district collector when a complaint turns critical."""
    from services.gemini_service import get_resolution_suggestions, get_escalation_analysis
    cid   = f"KL-{str(complaint.get('id', '?')).zfill(4)}"
    cat   = complaint.get("category", "Unknown")
    text  = complaint.get("text", "")[:400] or "No description provided."
    loc   = complaint.get("location", "Not specified")
    dept  = complaint.get("department", "Unknown Department")
    steps = suggestions or get_resolution_suggestions(complaint)
    analysis = get_escalation_analysis(complaint, level="Critical")

    subject = f"Urgent Official Notice: Complaint {cid} — Critical Escalation to District Collector [{cat}]"
    body = _official_email(
        header_line=f"Critical Escalation — Complaint {cid}",
        subheader=f"Referred to: Office of the District Collector | Department: {dept}",
        rows=[
            ("Complaint Reference", f"<strong>{cid}</strong>"),
            ("Category", cat),
            ("Department", dept),
            ("Location", loc),
            ("Current Status", "Critical — No action taken in 24 hours"),
        ],
        reason_label="Grounds for Critical Escalation",
        reason_text=analysis,
        description=text,
        steps_html=_steps_html(steps) + (
            f'<p style="margin:22px 0 0;font-size:14px;color:#1e293b">'
            f'The {dept} has failed to take action on Complaint {cid} within the stipulated 24-hour period. '
            f'Your <strong>direct intervention</strong> is respectfully requested to ensure prompt resolution '
            f'of this civic grievance in the interest of the public.</p>'
        ),
        footer=(
            "You are requested to direct the concerned department to resolve this matter immediately and update "
            "the complaint status in the portal."
        ),
    )
    _send(DISTRICT_COLLECTOR_EMAIL, subject, body)


def notify_agent_escalation(complaint: dict, reason: str, authority_role: str, to_email: str, level: int):
    """
    Agent-driven escalation email — sent to the appropriate level of the hierarchy.
    Used by grievance_agent.py.
    """
    from services.gemini_service import get_resolution_suggestions
    cid   = f"KL-{str(complaint.get('id', '?')).zfill(4)}"
    cat   = complaint.get("category", "Unknown")
    dept  = complaint.get("department", "Unknown Department")
    loc   = complaint.get("location", "Not specified")
    text  = complaint.get("text", "")[:300] or "No description provided."
    steps = get_resolution_suggestions(complaint)

    urgency = {
        2: "Action Required",
        3: "Urgent — Immediate Intervention Required",
        4: "Critical — Direct Intervention Required",
    }
    label = urgency.get(level, "Action Required")

    subject = f"Official Notice [Level {level}]: Complaint {cid} Escalated to {authority_role} — {label}"
    body = _official_email(
        header_line=f"Grievance Escalation Notice — Complaint {cid}",
        subheader=f"Escalated to: {authority_role} | Level {level} — {label}",
        rows=[
            ("Complaint Reference", f"<strong>{cid}</strong>"),
            ("Category", cat),
            ("Department", dept),
            ("Location", loc),
            ("Escalation Level", f"Level {level} — {label}"),
        ],
        reason_label="Reason for Escalation",
        reason_text=reason,
        description=text,
        steps_html=_steps_html(steps) + (
            f'<p style="margin:22px 0 0;font-size:14px;color:#1e293b">'
            f'This escalation was raised automatically by the AI Grievance Agent based on the complaint\'s '
            f'severity, time elapsed, and departmental response. '
            f'You are respectfully requested to take the necessary action and update the portal accordingly.</p>'
        ),
        footer=(
            "Please update the complaint status in the grievance portal once action has been taken."
        ),
    )
    _send(to_email, subject, body)
