# 🏛️ Automated Grievance Portal
### AI-Powered Civic Complaint System for Kerala, India

A full-stack intelligent grievance redressal portal that allows citizens to submit civic complaints via **text, image, or voice**, automatically classifies and routes them to the correct government department, and escalates unresolved issues — powered by a combination of **Google Gemini AI**, **OpenAI Whisper**, **BERT-based local ML models**, and a **rule-based fallback engine**.

---

## 🌟 Key Features

- 🗣️ **Multi-modal Complaint Submission** — Text, image upload, or live voice recording
- 🤖 **AI-Powered Classification** — Gemini 2.0 Flash + local BERT models classify complaints into categories
- 🎙️ **Voice-to-Text Transcription** — OpenAI Whisper (base model, runs locally) converts voice complaints to text in real-time, supporting any language
- 🖼️ **Image Validation & Classification** — Local CNN image classifier pre-screens images; Gemini verifies civic relevance (rejects selfies, food photos, etc.)
- 📊 **Automatic Priority Assignment** — High / Medium / Low priority set by Gemini, with rule-based and BERT-based fallbacks
- 🏢 **Smart Department Routing** — Complaints automatically routed to PWD, KSEB, Kerala Water Authority, etc.
- 🤖 **Agentic AI Post-Processing** — Gemini function-calling agent runs after each submission to triage, group duplicates, and adjust priorities
- 📧 **Automated Escalation Emails** — Unresolved complaints auto-escalate with Gemini-written narrative reports
- 👥 **Multi-Department Collaboration** — Complaints can be referred to multiple departments; resolved only when all departments sign off
- 📱 **Citizen & Officer Dashboards** — Separate UIs for citizens (track status) and department officials (manage complaints)
- 🌐 **Multi-language Support** — Complaint text accepted in English, Malayalam, Hindi, Tamil, Telugu, Kannada, Bengali, Marathi, Gujarati

---

## 🧠 AI & ML Stack

### 1. Google Gemini 2.0 Flash (Primary Intelligence)
- **Complaint Classification** — Categorises into: Pothole, Water Leakage, Power Failure, Streetlight Issue, Sanitation Issue, or Invalid Complaint
- **Priority Assessment** — Sets High / Medium / Low priority with context-aware reasoning
- **Image Pre-screening** — Binary YES/NO gate to reject irrelevant images before full classification
- **Agentic Triage** — Runs as a function-calling agent post-submission: groups similar complaints, adjusts priorities, cross-refers departments
- **Escalation Report Writing** — Generates formal, department-specific escalation narratives and resolution steps
- **Multi-language Understanding** — Natively understands complaints written in any Indian language

### 2. OpenAI Whisper (Local Voice-to-Text)
- **Model**: `whisper-base` (~74 MB, runs entirely on CPU locally — no API key needed)
- **Usage**: Transcribes voice complaint recordings (`.webm`, `.wav`, `.mp3`) uploaded by citizens
- **Integration**: Runs via `transcribe_service.py`; uses `imageio-ffmpeg` for audio format handling without a system FFmpeg install
- **Language Detection**: Auto-detects the spoken language and transcribes without translating (e.g., Malayalam stays Malayalam)
- **Live Transcription**: Frontend also uses the browser's native `SpeechRecognition` API for real-time in-browser transcription as the citizen speaks

### 3. BERT-based Local Models (Trained Locally)
- **Complaint Category Classifier** — DistilBERT fine-tuned on civic complaint text data (`voice to text/prjt/category_model/`)
- **Priority Classifier** — DistilBERT fine-tuned to predict High / Medium / Low priority from complaint text (`voice to text/prjt/priority_model/`)
- **Text Fusion Model** — Combines text and image-derived features for joint inference (`text_model.py`, `fusion_model.py`)
- **Training Data**: Custom CSV dataset of civic complaints (`text_comp.csv`, `complaints_dataset.csv`)
- **Usage**: These models serve as **offline fallbacks** via `category_service.py` and `priority_service.py` — activated automatically when Gemini is unavailable or rate-limited

### 4. Image Classification Model (Local CNN)
- **Architecture**: Fine-tuned image classifier (`image_service.py` via `predict_image()`)
- **Categories**: streetlight, electricity, garbage, sewage, roads, water
- **Label Mapping**: Output labels mapped to civic categories (e.g., "electricity" → "Power Failure")
- **Training Data**: Dataset of civic infrastructure images (`backend/models/image/image_dataset/`)
- **Usage**: Runs locally on every image submission as a first-pass label; passed to Gemini as context for final classification

### 5. Rule-based Fallback Engine
- **Keyword Matching** (`_keyword_fallback` in `gemini_service.py`): Multi-language keyword lists covering 9 Indian languages
- **Category-to-Priority Rules** (`_priority_for_category`): Deterministic priority assignment by category
- **Zero dependencies**: Works without any internet or GPU — pure Python logic

---

## 🏗️ Architecture Overview

```
Citizen Submits Complaint
        │
        ├── Text Input ──────────────────────────────────┐
        ├── Image Upload → Local CNN → image_label ──────┤
        └── Voice Note → Whisper (local) → transcript ───┘
                                                         │
                              ┌──────────────────────────▼──────────────────────────┐
                              │              Gemini 2.0 Flash                       │
                              │  classify(text + image_label + image_bytes)          │
                              │  → category + priority (20s timeout)                │
                              └──────────────────┬──────────────────────────────────┘
                                                 │  Fallback if Gemini fails/times out
                                     ┌───────────▼───────────┐
                                     │  BERT Models + Keywords│
                                     │  category_service.py  │
                                     │  priority_service.py  │
                                     └───────────┬───────────┘
                                                 │
                              ┌──────────────────▼──────────────────┐
                              │         Department Router            │
                              │  route_department(category)          │
                              │  → PWD / KSEB / KWA / LSG / etc.    │
                              └──────────────────┬──────────────────┘
                                                 │
                              ┌──────────────────▼──────────────────┐
                              │      Supabase (PostgreSQL DB)        │
                              │      Store complaint record          │
                              └──────────────────┬──────────────────┘
                                                 │  (background thread)
                              ┌──────────────────▼──────────────────┐
                              │       Gemini Agentic Triage          │
                              │  grievance_agent.py — function calls │
                              │  • group_similar_complaints          │
                              │  • update_priority                   │
                              │  • escalate_complaint                │
                              │  • check_department_workload         │
                              └──────────────────────────────────────┘
```

---

## 🔧 Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python, FastAPI |
| **Database** | Supabase (PostgreSQL) |
| **Primary AI** | Google Gemini 2.0 Flash (`google-generativeai`) |
| **Voice-to-Text** | OpenAI Whisper (local, `base` model) |
| **BERT Models** | HuggingFace Transformers (DistilBERT) |
| **Image Processing** | PIL / Pillow |
| **Email Service** | SMTP (Gmail) via `email_service.py` |
| **Scheduling** | APScheduler (auto-escalation checks) |
| **Frontend** | Vanilla HTML, CSS, JavaScript |
| **Audio** | `imageio-ffmpeg` (bundled FFmpeg), Web Speech API |

---

## 📁 Project Structure

```
project/
├── backend/
│   ├── main.py                  # FastAPI app — all API routes
│   ├── auth_routes.py           # Login / register endpoints
│   ├── database.py              # Supabase connection
│   ├── escalation.py            # Auto-escalation scheduler
│   ├── email_service.py         # Escalation email notifications
│   ├── services/
│   │   ├── gemini_service.py    # Gemini classify, prescreen, agent prompts
│   │   ├── transcribe_service.py# Whisper voice-to-text
│   │   ├── image_service.py     # Local CNN image classifier
│   │   ├── category_service.py  # BERT category fallback
│   │   ├── priority_service.py  # BERT priority fallback
│   │   ├── routing_service.py   # Category → Department mapping
│   │   └── grievance_agent.py   # Gemini function-calling triage agent
│   └── model_training/          # Training scripts & test images
│
├── frontend/
│   ├── index.html               # Citizen complaint portal UI
│   ├── dashboard.html           # Department officer dashboard
│   ├── app.js                   # Citizen portal logic
│   ├── dashboard.js             # Officer dashboard logic
│   ├── style.css                # Citizen portal styles
│   └── dashboard.css            # Officer dashboard styles
│
├── voice to text/prjt/          # BERT voice/text model training workspace
│   ├── speech_to_text.py        # Whisper integration prototype
│   ├── text_model.py            # DistilBERT text classifier training
│   ├── fusion_model.py          # Text + image feature fusion
│   ├── category_model/          # Trained BERT category model weights
│   ├── priority_model/          # Trained BERT priority model weights
│   └── tokenizer/               # Saved DistilBERT tokenizer
│
├── mail-callsrc/                # Email/call service source
└── .gitignore
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- A Supabase project with the `complaints` and `users` tables set up
- A Google Gemini API key
- A Gmail account for sending escalation emails

### Setup

```bash
# 1. Clone the repository
git clone https://github.com/VaishnavVejji/Automated-Grievance-Portal.git
cd Automated-Grievance-Portal

# 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows

# 3. Install dependencies
pip install fastapi uvicorn supabase python-dotenv \
            google-generativeai openai-whisper \
            imageio-ffmpeg transformers torch \
            pillow python-multipart apscheduler

# 4. Create backend/.env with your credentials
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
GEMINI_API_KEY=your-gemini-api-key
EMAIL_SENDER=your-gmail@gmail.com
EMAIL_PASSWORD=your-app-password

# 5. Run the backend
cd backend
uvicorn main:app --reload --port 8000

# 6. Open frontend/index.html in your browser
```

---

## 📋 Complaint Categories & Routing

| Category | Department | Default Priority |
|---|---|---|
| Pothole | Public Works Department (PWD) | High |
| Water Leakage | Kerala Water Authority (KWA) | High |
| Power Failure | KSEB | High |
| Streetlight Issue | Local Self Government (LSG) | Medium |
| Sanitation Issue | Kerala Suchitwa Mission | Medium |

---

## 🔄 Complaint Lifecycle

```
Submitted → Pending → In-Progress → Resolved
                  ↓
              Escalated → (email to Dept. Head)
                  ↓
              Critical  → (email to District Collector)
```

- **Auto-escalation**: APScheduler checks every few minutes; unresolved complaints escalate automatically
- **Manual escalation**: Officers can escalate directly from the dashboard
- **Duplicate merging**: Officers can mark complaints as duplicates of each other
- **Cross-department referral**: Complaints can be referred to multiple departments; only fully resolved when all departments confirm

---

## 📝 License

MIT License — free to use, modify, and distribute.
