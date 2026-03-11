"""
gemini_service.py
Uses Gemini to classify complaints by category AND priority.
Works with text-only, image-only, or combined complaints.
"""
import google.generativeai as genai
import os
import time
from dotenv import load_dotenv
from PIL import Image
import io

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Use stable flash model
model = genai.GenerativeModel("gemini-2.0-flash")

VALID_CATEGORIES = [
    "Pothole",
    "Water Leakage",
    "Power Failure",
    "Streetlight Issue",
    "Sanitation Issue",
    "Invalid Complaint",
]

VALID_PRIORITIES = ["High", "Medium", "Low"]

# ── Direct image label → category mapping ───────────────────
# Labels come from the local image classification model
IMAGE_LABEL_MAP = {
    "streetlight": "Streetlight Issue",
    "electricity": "Power Failure",
    "garbage":     "Sanitation Issue",
    "sewage":      "Sanitation Issue",
    "roads":       "Pothole",
    "water":       "Water Leakage",
}

# ── Keyword-based category fallback ─────────────────────────
def _keyword_fallback(text: str) -> str:
    t = text.lower()
    # English keywords
    if any(w in t for w in ["water", "leak", "pipe", "tap", "drain", "flood", "burst"]):
        return "Water Leakage"
    if any(w in t for w in ["streetlight", "street light", "lamp post", "lamp"]):
        return "Streetlight Issue"
    if any(w in t for w in ["light", "electric", "current", "power", "voltage", "blackout", "outage"]):
        return "Power Failure"
    if any(w in t for w in ["road", "pothole", "pit", "crater", "tar", "asphalt", "bump"]):
        return "Pothole"
    if any(w in t for w in ["garbage", "waste", "trash", "sewage", "poop", "smell", "sanit", "dirt", "litter", "clean", "stink"]):
        return "Sanitation Issue"

    # Malayalam
    if any(w in t for w in ["വെള്ളം", "പൈപ്പ്", "ചോർ", "ടാപ്പ്", "വെള്ളപ്പൊക്കം", "കുഴൽ", "ജലം"]):
        return "Water Leakage"
    if any(w in t for w in ["വിളക്ക്", "തെരുവ് വിളക്ക്", "ലൈറ്റ് പോസ്റ്റ്"]):
        return "Streetlight Issue"
    if any(w in t for w in ["വൈദ്യുതി", "കറന്റ്", "ബ്ലാക്ക്ഔട്ട്", "പവർ", "ഇലക്ട്രിക്"]):
        return "Power Failure"
    if any(w in t for w in ["കുഴി", "റോഡ്", "ടാർ", "ആസ്ഫാൽറ്റ്", "പൊട്ടൽ", "നിരത്ത്"]):
        return "Pothole"
    if any(w in t for w in ["മാലിന്യം", "ചപ്പ്", "ചവർ", "മലിനം", "ദുർഗന്ധം", "മലം", "ശുചീകരണം"]):
        return "Sanitation Issue"

    # Hindi
    if any(w in t for w in ["पानी", "पाइप", "रिसाव", "नल", "बाढ़", "जल", "रिसना"]):
        return "Water Leakage"
    if any(w in t for w in ["स्ट्रीट लाइट", "लैंप पोस्ट", "बत्ती"]):
        return "Streetlight Issue"
    if any(w in t for w in ["बिजली", "करंट", "ब्लैकआउट", "विद्युत", "पावर"]):
        return "Power Failure"
    if any(w in t for w in ["गड्ढा", "सड़क", "खड्डा", "टार", "सड़क"]):
        return "Pothole"
    if any(w in t for w in ["कचरा", "गंदगी", "सीवेज", "बदबू", "सफाई", "मल"]):
        return "Sanitation Issue"

    # Tamil
    if any(w in t for w in ["தண்ணீர்", "குழாய்", "கசிவு", "வெள்ளம்", "நீர்"]):
        return "Water Leakage"
    if any(w in t for w in ["தெரு விளக்கு", "விளக்கு", "லேம்ப்"]):
        return "Streetlight Issue"
    if any(w in t for w in ["மின்சாரம்", "மின்", "கரண்ட்", "பவர்"]):
        return "Power Failure"
    if any(w in t for w in ["குழி", "சாலை", "பள்ளம்", "தார்"]):
        return "Pothole"
    if any(w in t for w in ["குப்பை", "கழிவு", "சாக்கடை", "அழுக்கு", "துர்நாற்றம்"]):
        return "Sanitation Issue"

    # Telugu
    if any(w in t for w in ["నీళ్ళు", "పైపు", "లీక్", "వరద", "జలం"]):
        return "Water Leakage"
    if any(w in t for w in ["వీధి దీపం", "దీపం", "లైటు"]):
        return "Streetlight Issue"
    if any(w in t for w in ["కరెంటు", "విద్యుత్", "పవర్", "బ్లాకౌట్"]):
        return "Power Failure"
    if any(w in t for w in ["గుంత", "రోడ్డు", "రహదారి", "టార్"]):
        return "Pothole"
    if any(w in t for w in ["చెత్త", "వ్యర్థాలు", "మురుగు", "దుర్వాసన", "పరిశుభ్రత"]):
        return "Sanitation Issue"

    # Kannada
    if any(w in t for w in ["ನೀರು", "ಪೈಪ್", "ಸೋರಿಕೆ", "ಪ್ರವಾಹ", "ಜಲ"]):
        return "Water Leakage"
    if any(w in t for w in ["ಬೀದಿ ದೀಪ", "ದೀಪ", "ಲ್ಯಾಂಪ್"]):
        return "Streetlight Issue"
    if any(w in t for w in ["ವಿದ್ಯುತ್", "ಕರೆಂಟ್", "ಪವರ್", "ಬ್ಲ್ಯಾಕ್ಔಟ್"]):
        return "Power Failure"
    if any(w in t for w in ["ಗುಂಡಿ", "ರಸ್ತೆ", "ರೋಡ್", "ಟಾರ್"]):
        return "Pothole"
    if any(w in t for w in ["ಕಸ", "ತ್ಯಾಜ್ಯ", "ಓಡಾಟ", "ದುರ್ವಾಸನೆ", "ಸ್ವಚ್ಛತೆ"]):
        return "Sanitation Issue"

    # Bengali
    if any(w in t for w in ["জল", "পানি", "পাইপ", "লিক", "বন্যা"]):
        return "Water Leakage"
    if any(w in t for w in ["রাস্তার আলো", "বাতি", "ল্যাম্প"]):
        return "Streetlight Issue"
    if any(w in t for w in ["বিদ্যুৎ", "কারেন্ট", "পাওয়ার", "ব্ল্যাকআউট"]):
        return "Power Failure"
    if any(w in t for w in ["গর্ত", "রাস্তা", "পিচ", "ডামর"]):
        return "Pothole"
    if any(w in t for w in ["আবর্জনা", "ময়লা", "নর্দমা", "দুর্গন্ধ", "পরিষ্কার"]):
        return "Sanitation Issue"

    # Marathi
    if any(w in t for w in ["पाणी", "पाईप", "गळती", "पूर", "जल"]):
        return "Water Leakage"
    if any(w in t for w in ["रस्त्यावरचा दिवा", "दिवा", "लॅम्प"]):
        return "Streetlight Issue"
    if any(w in t for w in ["वीज", "करंट", "विजेचा", "पॉवर", "ब्लॅकआउट"]):
        return "Power Failure"
    if any(w in t for w in ["खड्डा", "रस्ता", "डांबर", "भेग"]):
        return "Pothole"
    if any(w in t for w in ["कचरा", "घाण", "सांडपाणी", "दुर्गंधी", "स्वच्छता"]):
        return "Sanitation Issue"

    # Gujarati
    if any(w in t for w in ["પાણી", "પાઇપ", "લીક", "પૂર", "જળ"]):
        return "Water Leakage"
    if any(w in t for w in ["શેરી લાઇટ", "દીવો", "લેમ્પ"]):
        return "Streetlight Issue"
    if any(w in t for w in ["વીજળી", "કરંટ", "પાવર", "બ્લેકઆઉટ"]):
        return "Power Failure"
    if any(w in t for w in ["ખાડો", "રસ્તો", "ટાર", "ડામર"]):
        return "Pothole"
    if any(w in t for w in ["કચરો", "ગંદકી", "ગટર", "દુર્ગંધ", "સ્વચ્છતા"]):
        return "Sanitation Issue"

    return "Invalid Complaint"

# ── Rule-based priority by category ─────────────────────────
def _priority_for_category(category: str) -> str:
    if category in ("Pothole", "Water Leakage", "Power Failure"):
        return "High"
    if category in ("Streetlight Issue", "Sanitation Issue"):
        return "Medium"
    return "Low"

def _best_fallback(text: str, image_label: str = None) -> str:
    """Try image label mapping first, then keyword text matching."""
    if image_label:
        label_lower = image_label.lower().strip()
        # Direct map
        for key, cat in IMAGE_LABEL_MAP.items():
            if key in label_lower:
                return cat
        # Also try keyword on the label itself
        kw = _keyword_fallback(image_label)
        if kw != "Invalid Complaint":
            return kw
    # Fall back to text keywords
    return _keyword_fallback(text) if text else "Invalid Complaint"

def gemini_prescreen_image(image_bytes: bytes) -> bool:
    """
    Fast binary gate: ask Gemini ONLY "Is this a public civic infrastructure photo?"
    Returns True if the image is a valid civic complaint photo, False otherwise.
    Raises RuntimeError if the Gemini call itself fails (caller treats as rejection).
    """
    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception:
        return False

    prescreen_prompt = """You are a strict image validator for a government civic grievance portal.

Look at this image and answer with ONLY the single word YES or NO.

Answer YES only if the image CLEARLY shows one of these public infrastructure problems:
- A pothole or road damage on a public road
- A broken or leaking pipe, water supply problem, or flooding
- A power outage, fallen electrical wire, or broken electrical infrastructure
- A broken or non-functioning streetlight or lamp post  
- Overflowing garbage, an illegal dump site, or sewage in a public area

Answer NO for EVERYTHING else, including:
- A person, face, selfie, or portrait (even partially visible)
- Animals, food, indoor scenes, household objects
- Vehicles (unless showing road damage)
- Nature, sky, trees (without a civic issue)
- Screenshots, text, documents
- Anything unclear or unrelated to public infrastructure

Your answer must be exactly one word: YES or NO"""

    try:
        response = model.generate_content([prescreen_prompt, image])
        answer = response.text.strip().upper()
        print(f"[Prescreen] Gemini image gate answer: {answer!r}")
        return answer.startswith("YES")
    except Exception as e:
        print(f"[Prescreen] Gemini image gate failed: {e}")
        raise RuntimeError(f"Image pre-screen failed: {e}")



def gemini_classify(text: str, image_label: str = None, image_bytes: bytes = None):
    """
    Returns (category, priority) using Gemini.
    Falls back to keyword/rule-based logic on failure.
    """
    image_context = f"\nLocal image classifier label: {image_label}" if image_label else ""
    # When no text, tell Gemini it's an image-only complaint
    complaint_text = text if text else "[No text provided — classify based on the image only]"


    prompt = f"""You are an AI classifier for a government civic grievance portal in Kerala, India.
Your job is to classify whether a submission is a REAL civic complaint about a PUBLIC INFRASTRUCTURE issue.

VALID categories (return ONLY one of these):
  Pothole | Water Leakage | Power Failure | Streetlight Issue | Sanitation Issue | Invalid Complaint

For TEXT complaints — classify generously if it relates to any public infrastructure:
  - Pothole, road damage, crater, speed bump, tar, asphalt → Pothole
  - Water leak, burst pipe, no water supply, flooding, drainage, sewage → Water Leakage
  - Power cut, no electricity, transformer blast/failure, blackout, short circuit → Power Failure
  - Streetlight not working, broken lamp post, dark road → Streetlight Issue
  - Garbage, waste, trash, dirty area, foul smell, open drain → Sanitation Issue
  - Mark as Invalid Complaint ONLY if the text is completely unrelated to any public infrastructure
    (e.g. personal disputes, movie reviews, exam results, sports commentary)
  - The complaint may be in ANY Indian language — classify based on meaning, not language

For IMAGE-only submissions (no text) — be strict:
  - Reject selfies, faces, portraits, animals, food, indoor scenes, screenshots, random objects
  - Only accept images that CLEARLY show infrastructure damage or issues
  - When in doubt about the image → Invalid Complaint

Complaint text: {complaint_text}{image_context}

Respond with EXACTLY two lines only:
Line 1: Category (one of the 6 options above)
Line 2: Priority — High | Medium | Low

Priority rules:
  High → immediate danger (pothole, burst pipe, power outage, transformer blast, sewage overflow)
  Medium → quality-of-life issue (streetlight, garbage, minor leak)
  Low → non-urgent or unclear"""

    contents = [prompt]
    if image_bytes:
        try:
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            contents = [prompt, image]
        except Exception:
            pass  # proceed without image if PIL fails

    for attempt in range(2):
        try:
            response = model.generate_content(
                contents,
                generation_config={"temperature": 0.1, "max_output_tokens": 20}
            )
            lines = [l.strip() for l in response.text.strip().splitlines() if l.strip()]

            # Parse category
            category = "Invalid Complaint"
            for line in lines:
                for cat in VALID_CATEGORIES:
                    if cat.lower() in line.lower():
                        category = cat
                        break
                if category != "Invalid Complaint":
                    break

            # Parse priority
            priority = "Medium"
            for line in lines:
                for p in VALID_PRIORITIES:
                    if p.lower() in line.lower():
                        priority = p
                        break

            print(f"[Gemini] Category={category}, Priority={priority}")
            return category, priority

        except Exception as e:
            err = str(e)
            if "429" in err and attempt == 0:
                print("Gemini rate limited. Retrying in 5s...")
                time.sleep(5)
                continue
            print(f"[Gemini] Failed (attempt {attempt+1}): {e}")
            print("[Gemini] Falling back to image-label/keyword logic.")
            cat = _best_fallback(text, image_label)
            return cat, _priority_for_category(cat)

    cat = _best_fallback(text, image_label)
    return cat, _priority_for_category(cat)


# Keep backward compat for anything still importing gemini_reason
def gemini_reason(text, image_label=None, image_bytes=None):
    cat, _ = gemini_classify(text, image_label, image_bytes)
    return cat


# ── Resolution suggestions ───────────────────────────────────
_FALLBACK_STEPS = {
    "Pothole": [
        "Dispatch PWD inspection team to the reported location within 4 hours",
        "Install warning signs and safety barriers around the pothole immediately",
        "Schedule road repair crew with materials for earliest available slot",
        "Update citizen via portal once repair is completed and sign off",
    ],
    "Water Leakage": [
        "Dispatch Kerala Water Authority emergency team to shut off the leak",
        "Restore water supply to affected households while repair is in progress",
        "Complete pipeline repair and test pressure before reopening",
        "Inspect surrounding pipes for hidden damage and log inspection report",
    ],
    "Power Failure": [
        "Alert KSEB sub-division engineer responsible for the reported location",
        "Dispatch lineman team to identify and isolate the fault within 2 hours",
        "Restore power supply in phases; prioritise hospitals and critical services",
        "Conduct post-restoration quality check and document root cause",
    ],
    "Streetlight Issue": [
        "Assign electrician from local PWD/KSEB to inspect the lamp post",
        "Replace faulty bulb, driver unit, or fuse as applicable",
        "Check entire street for other non-functional lights on the same circuit",
        "Schedule routine maintenance review for the locality",
    ],
    "Sanitation Issue": [
        "Deploy Kerala Suchitwa Mission / local body sanitation team immediately",
        "Clear garbage / sewage and sanitise the affected area within 24 hours",
        "Identify if regular waste collection schedule is being missed and rectify",
        "Warn/penalise the responsible party if illegal dumping is confirmed",
    ],
    "Invalid Complaint": [
        "Review the complaint description and contact the citizen for clarification",
        "Re-route to the correct department if a valid civic issue is identified",
        "Close the complaint with appropriate resolution notes if non-civic",
        "Log the interaction for quality review purposes",
    ],
}

def get_resolution_suggestions(complaint: dict) -> list[str]:
    """Use Gemini to produce 4 concrete resolution steps for the official."""
    cat  = complaint.get("category", "Unknown")
    text = complaint.get("text", "")[:500]
    dept = complaint.get("department", "Concerned Department")
    loc  = complaint.get("location", "reported location")

    prompt = f"""You are an AI advisor for the Kerala State Grievance Redressal System.

A citizen complaint has been escalated and the {dept} department must resolve it.

Complaint Category: {cat}
Location: {loc}
Citizen Description: {text}

Generate EXACTLY 4 numbered, specific, actionable steps for the {dept} to resolve this complaint within 24-48 hours.
Be direct and operational — avoid vague language like "ensure" or "check". Use language officials can act on immediately.
Reply with ONLY the 4 numbered steps, nothing else."""

    try:
        response = model.generate_content(prompt, generation_config={"temperature": 0.3, "max_output_tokens": 300})
        lines = [l.strip() for l in response.text.strip().splitlines() if l.strip()]
        steps = []
        for line in lines:
            # strip leading numbers/dots
            clean = line.lstrip("0123456789.-) ").strip()
            if clean:
                steps.append(clean)
        if len(steps) >= 3:
            return steps[:4]
    except Exception as e:
        print(f"[Gemini] Resolution suggestions failed: {e}")

    return _FALLBACK_STEPS.get(cat, _FALLBACK_STEPS["Invalid Complaint"])


# ── Escalation narrative ──────────────────────────────────────
def get_escalation_analysis(complaint: dict, reason: str = None, level: str = "Escalated") -> str:
    """
    Gemini writes a contextual explanation of WHY this complaint was escalated,
    the impact on citizens, and what outcome is required for closure.
    Returns a 3-4 sentence HTML-safe paragraph.
    """
    cat    = complaint.get("category", "Unknown")
    text   = complaint.get("text", "")[:500]
    dept   = complaint.get("department", "the concerned department")
    loc    = complaint.get("location", "the reported area")
    r      = reason or complaint.get("escalation_reason", "No action was taken within the required time.")

    urgency = "CRITICAL — requires District Collector intervention" if level == "Critical" else "requires Department Head intervention"

    prompt = f"""You are a senior officer at the Kerala State Grievance Redressal Authority.

A citizen complaint has been escalated to {urgency}.

Details:
- Category: {cat}
- Department responsible: {dept}
- Location: {loc}
- Escalation reason given: {r}
- Citizen complaint text: {text}

Write a 3-4 sentence professional paragraph (plain text, no markdown, no bullet points) that:
1. Clearly states why this complaint has been escalated (using the reason and context above)
2. Describes the impact on the citizen / public if unresolved
3. States the expected outcome — what "resolved" looks like for this specific complaint

Be direct. Use formal government language. Do not use vague phrases like "appropriate action"."""

    try:
        resp = model.generate_content(prompt, generation_config={"temperature": 0.4, "max_output_tokens": 200})
        return resp.text.strip()
    except Exception as e:
        print(f"[Gemini] Escalation analysis failed: {e}")
        return (
            f"This complaint regarding <strong>{cat}</strong> at {loc} has been escalated because: {r}. "
            f"Continued inaction directly affects the quality of life of citizens in the area. "
            f"The {dept} is required to take immediate, documented action and mark the complaint as Resolved "
            f"with proof of work completed within the stipulated timeframe."
        )