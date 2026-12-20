from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.config import CORS_ORIGINS
from app.database import Base, SessionLocal, engine
from app.routers import auth_router, interview_router, officer_router, resume_router, student_router
from app.seed import seed_database
from app.services.ai_engine import active_ai_provider


def _ensure_new_columns():
    """Lightweight safe migration for existing SQLite databases when new columns are added."""
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    migrations = [
        ("interviews", "camera_enabled", "BOOLEAN DEFAULT 0"),
        ("interviews", "voice_name", "VARCHAR(60) DEFAULT 'en-IN-NeerjaNeural'"),
        ("interviews", "proctor_events", "TEXT DEFAULT '[]'"),
        ("interviews", "integrity_score", "FLOAT DEFAULT 100.0"),
        ("answers", "code_snippet", "TEXT DEFAULT ''"),
        ("evaluations", "verdict", "VARCHAR(30) DEFAULT 'related'"),
        ("evaluations", "verdict_label", "VARCHAR(80) DEFAULT 'Evaluated'"),
        ("evaluations", "detected_errors", "TEXT DEFAULT '[]'"),
        ("evaluations", "matched_concepts", "TEXT DEFAULT '[]'"),
        ("interviews", "max_tab_switches", "INTEGER DEFAULT 3"),
        ("interviews", "termination_reason", "VARCHAR(255) DEFAULT ''"),
    ]
    with engine.begin() as conn:
        for table, col, ddl in migrations:
            if table in tables:
                existing_cols = {c["name"] for c in inspector.get_columns(table)}
                if col not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_new_columns()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="AI Mock Interview & Student Placement Readiness System",
    version="1.0.0",
    description="Adaptive AI interview engine with resume analysis, rubric-based evaluation, voice support, and placement officer analytics.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$|^https://.*\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(resume_router.router)
app.include_router(interview_router.router)
app.include_router(student_router.router)
app.include_router(officer_router.router)


@app.get("/")
def root():
    return {
        "name": "AI Mock Interview & Placement Readiness API",
        "status": "running",
        "ai_provider": active_ai_provider(),
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok", "ai_provider": active_ai_provider()}
