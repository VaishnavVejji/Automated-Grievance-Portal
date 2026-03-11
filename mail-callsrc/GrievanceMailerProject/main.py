from mailer import send_email
from database import get_department_details

# Simulated complaint
complaint_text = "There is a pothole near my house"
location = "Ward 12"

# Simple prediction
def predict_department(text):
    text = text.lower()
    if "pothole" in text:
        return "PWD"
    if "light" in text:
        return "Electricity"
    return "Water"

department = predict_department(complaint_text)

print("Predicted Department:", department)

# 🔥 Fetch department details from database
dept_details = get_department_details(department)

if dept_details:
    print("Email fetched from DB:", dept_details["email"])
    print("Phone fetched from DB:", dept_details["phone"])

    # Send email using DB email
    send_email(
        to_email=dept_details["email"],
        department=department,
        complaint_text=complaint_text,
        location=location
    )
else:
    print("Department not found in database.")