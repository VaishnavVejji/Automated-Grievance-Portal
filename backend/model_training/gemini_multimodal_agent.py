import google.generativeai as genai
from PIL import Image
import os
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-2.5-flash")

def analyze_complaint(text, image_path=None):
    prompt = f"""
You are an AI agent for a government grievance system.

Your task:
1. Identify the type of complaint from the text and/or image.
2. Assign it to the CORRECT responsible department based on the rules below.
3. Assign severity (LOW, MEDIUM, HIGH, CRITICAL).

Department Assignment Rules:
- **Electricity Board**: Power outages, streetlights not working, electrical poles damaged, transformer issues
- **Roads & Transport**: Potholes, road damage, traffic signals broken, road construction issues
- **Sanitation**: Garbage collection, waste disposal, sewage problems, cleanliness issues
- **Water Authority**: Water supply issues, pipe leaks, water quality problems, drainage
- **Fire & Emergency Services**: Fire hazards, smoke, burning, emergency rescue situations

Complaint text:
{text}

IMPORTANT: Analyze carefully and assign to the MOST APPROPRIATE department based on the primary issue.

Respond ONLY in valid JSON format with these exact keys:
issue_type, department, severity, justification
"""

    # Handle both text-only and text+image cases
    if image_path and image_path.strip():
        image = Image.open(image_path)
        response = model.generate_content(
            [prompt, image],
            generation_config={"temperature": 0.2}
        )
    else:
        response = model.generate_content(
            prompt,
            generation_config={"temperature": 0.2}
        )

    return response.text
