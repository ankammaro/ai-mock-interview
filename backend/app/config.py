import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

UPLOAD_DIR = BASE_DIR / "uploads"
RESUME_UPLOAD_DIR = UPLOAD_DIR / "resumes"
AUDIO_UPLOAD_DIR = UPLOAD_DIR / "audio"

RESUME_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'ai_mock_interview.db').as_posix()}")

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-ai-mock-interview-placement-2026")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

ADAPTIVE_EASY_MAX = float(os.getenv("ADAPTIVE_EASY_MAX", "3.9"))
ADAPTIVE_SAME_MAX = float(os.getenv("ADAPTIVE_SAME_MAX", "6.9"))

ENABLE_LOCAL_WHISPER = os.getenv("ENABLE_LOCAL_WHISPER", "false").lower() == "true"
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
    ).split(",")
    if origin.strip()
]

# Rubric weights (sum = 1.0)
RUBRIC_WEIGHTS = {
    "correctness": 0.40,
    "relevance": 0.25,
    "completeness": 0.20,
    "clarity": 0.15,
}

# Transparent Placement Readiness formula weights
READINESS_WEIGHTS = {
    "technical_avg": 0.45,
    "hr_avg": 0.20,
    "interview_consistency": 0.20,
    "profile_completeness": 0.15,
}
