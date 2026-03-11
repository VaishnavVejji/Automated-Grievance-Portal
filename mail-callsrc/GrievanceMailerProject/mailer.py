from dotenv import load_dotenv
import os
import smtplib
from email.mime.text import MIMEText

load_dotenv()

SENDER_EMAIL = os.getenv("SENDER_EMAIL")
APP_PASSWORD = os.getenv("APP_PASSWORD")

def send_email(to_email, department, complaint_text, location):

    msg = MIMEText(f"""
Dear {department} Department,

Issue     : {complaint_text}
Location  : {location}

Regards,
Automated Grievance System
""")

    msg["From"] = SENDER_EMAIL
    msg["To"] = to_email
    msg["Subject"] = "New Public Grievance"

    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(SENDER_EMAIL, APP_PASSWORD)
    server.send_message(msg)
    server.quit()

    print("Email sent to:", to_email)