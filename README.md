# HealthLens — Patient Blood Analysis Application

A health prediction application that collects patient blood test results and uses the **Google Gemini API** to generate intelligent health risk assessments.

## Features

- ✅ **Full CRUD** — Create, Read, Update, Delete patient records
- 🤖 **AI-Powered** — Claude API generates health risk assessments from blood values
- 🔒 **Validation** — Email format, future-date guard, positive-numeric checks
- 💾 **Persistent Storage** — SQLite database via Python/FastAPI
- 📊 **Dashboard Stats** — At-a-glance counts of high-risk markers
- 🔍 **Search** — Filter patients by name or email
- 📱 **Responsive** — Works on desktop and mobile

## Tech Stack

| Layer     | Technology               |
|-----------|--------------------------|
| Backend   | Python 3.11 + FastAPI    |
| Database  | SQLite (via stdlib)      |
| Frontend  | Vanilla HTML/CSS/JS      |
| AI/ML API | Google Gemini API        |

## Setup

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/health-prediction-app.git
cd health-prediction-app
```

### 2. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure the API key
```bash
cp .env.example .env
# Edit .env and set your Google Gemini API key:
# GEMINI_API_KEY=AIza...
```

> **No API key?** The app works without one — it falls back to a built-in rule-based engine that flags abnormal values automatically. Get a free key at [aistudio.google.com](https://aistudio.google.com/app/apikey).

### 4. Run the app
```bash
# Option A: set env var inline (Linux/Mac)
GEMINI_API_KEY=AIza... uvicorn main:app --reload

# Option B: use python-dotenv (install separately)
pip install python-dotenv
uvicorn main:app --reload
```

Open your browser at **http://localhost:8000**

## API Endpoints

| Method | Path                    | Description            |
|--------|-------------------------|------------------------|
| GET    | `/api/patients`         | List all patients      |
| GET    | `/api/patients?search=` | Search by name/email   |
| POST   | `/api/patients`         | Create + AI assessment |
| GET    | `/api/patients/{id}`    | Get single patient     |
| PUT    | `/api/patients/{id}`    | Update patient         |
| DELETE | `/api/patients/{id}`    | Delete patient         |

## Blood Test Normal Ranges

| Marker      | Normal Range                          |
|-------------|---------------------------------------|
| Glucose     | 70–99 mg/dL (fasting)                 |
| Haemoglobin | 12.0–15.5 g/dL (F) / 13.5–17.5 (M)  |
| Cholesterol | < 200 mg/dL (desirable)               |

## Project Structure

```
health-prediction-app/
├── main.py           # FastAPI backend + all routes
├── requirements.txt  # Python dependencies
├── .env.example      # API key template (safe to commit)
├── .gitignore        # Excludes .env and *.db
└── static/
    └── index.html    # Single-file frontend (HTML/CSS/JS)
```

## Security Notes

- **API key**: stored only in `.env` (gitignored). Never hardcoded.
- **Database**: `patients.db` is gitignored to protect patient data in dev.
- For production: use PostgreSQL, add authentication, and enable HTTPS.
# Health.ai
