import sqlite3

def get_department_details(department_name):
    conn = sqlite3.connect("grievance.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT email, phone FROM departments WHERE name = ?",
        (department_name,)
    )

    result = cursor.fetchone()
    conn.close()

    if result:
        return {
            "email": result[0],
            "phone": result[1]
        }
    else:
        return None