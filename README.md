# PrepPulse AI — AI-Powered Adaptive Mock Interview & Placement Readiness System

A full-stack final-year CSE project designed for college **Placement Departments**, featuring:

- **Student Portal**: Profile management, PDF/DOCX AI Resume Analyzer, personalized Text & Voice mock interviews, Adaptive Difficulty Engine, rubric-based feedback, performance reports, and improvement analytics.
- **Placement Officer Portal**: Department KPIs, readiness distribution, subject-wise skill gap analysis, priority training cohort, student drill-down reports, and CSV export.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, Chart.js, Lucide Icons |
| Backend | Python FastAPI, SQLAlchemy, Pydantic, JWT (`python-jose` + `bcrypt`) |
| Database | SQLite (default zero-setup) — 1-line switch to MySQL via `DATABASE_URL` |
| Resume Parsing | PyMuPDF (`fitz`), `python-docx`, NLP skill/project extraction |
| AI Engine | **Hybrid**: Built-in concept-rubric NLP evaluator + optional Gemini / OpenAI API |
| Voice | Browser `SpeechRecognition` + `SpeechSynthesis` + optional Whisper endpoint (`/interview/transcribe`) |

## Quick Start (Windows)

### Option 1 — One-Click Launcher
Double-click `start.bat` (after installing dependencies once).

### Option 2 — Manual Run
**1. Backend (port 8000)**
```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```
API docs: http://127.0.0.1:8000/docs

**2. Frontend (port 5173)**
```powershell
cd frontend
npm install
npm run dev
```
App URL: http://localhost:5173

## Demo Accounts (Seeded Automatically)

| Portal | Email | Password |
|---|---|---|
| **Student** (with resume + 3 interviews) | `arjun@college.edu` | `student123` |
| **Placement Officer** | `officer@college.edu` | `officer123` |

Additional demo students (`priya@college.edu`, `rohan@college.edu`, `sneha@college.edu`, `karthik@college.edu`, `ananya@college.edu` — password `student123`) populate department charts immediately.

## Optional Configuration (`backend/.env`)

Copy `backend/.env.example` to `backend/.env` to customize:
- **Switch to MySQL**: set `DATABASE_URL=mysql+pymysql://root:password@localhost:3306/ai_mock_interview` (and `pip install pymysql`)
- **Enable Gemini API**: set `GEMINI_API_KEY=...`
- **Enable OpenAI API**: set `OPENAI_API_KEY=...`
- **Adaptive thresholds**: `ADAPTIVE_EASY_MAX` (default `3.9`), `ADAPTIVE_SAME_MAX` (default `6.9`)
- **Enable local Whisper STT**: set `ENABLE_LOCAL_WHISPER=true` after installing `openai-whisper`

## Rubric & Transparency Notes

- **Answer Evaluation Weights**: Technical Correctness `40%` · Relevance `25%` · Completeness `20%` · Clarity `15%`
- **Voice Ethics**: Voice transcripts are evaluated strictly on answer content; voice tone/confidence/personality are never claimed to be judged automatically.
- **Placement Readiness Score**: `Technical 45% + HR 20% + Practice Consistency 20% + Profile Completeness 15%` — presented transparently as a preparation indicator, not a definitive measure of employability.

## Database Schema (11 Normalized Tables)

`users`, `student_profiles`, `resumes`, `skills`, `student_skills`, `questions`, `interviews`, `answers`, `evaluations`, `interview_reports`, `recommendations`

## Key API Endpoints

- `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `PUT /auth/profile`
- `POST /resume/upload`, `GET /resume/analysis`
- `GET /interview/config`, `POST /interview/start`, `POST /interview/next-question`, `POST /interview/submit-answer`, `POST /interview/transcribe`, `POST /interview/complete`, `GET /interview/history`, `GET /interview/report/{id}`
- `GET /student/dashboard`
- `GET /officer/dashboard`, `GET /officer/students`, `GET /officer/student/{id}`, `GET /officer/export`
