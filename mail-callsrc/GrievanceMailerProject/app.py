from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from database import get_department_details

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve HTML page
@app.get("/")
def home():
    return FileResponse("call.html")

# Call API
@app.get("/call/{department}")
def call_department(department: str):

    dept_details = get_department_details(department)

    if dept_details:
        return {
            "status": "success",
            "phone": dept_details["phone"]
        }
    else:
        return {
            "status": "error",
            "message": "Department not found"
        }