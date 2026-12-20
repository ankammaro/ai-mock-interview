import json
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import RESUME_UPLOAD_DIR
from app.database import get_db
from app.models import Resume, Skill, StudentSkill, User
from app.services.ai_engine import generate_resume_question
from app.services.resume_parser import parse_resume

router = APIRouter(prefix="/resume", tags=["Resume Analyzer"])

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE_BYTES = 8 * 1024 * 1024  # 8 MB


def _serialize_resume(resume: Resume) -> dict:
    def _load(val, default):
        try:
            return json.loads(val) if val else default
        except json.JSONDecodeError:
            return default

    projects = _load(resume.extracted_projects, [])
    skills = _load(resume.extracted_skills, [])
    internships = _load(resume.extracted_internships, [])

    sample_q = generate_resume_question(
        projects=projects,
        skills=skills,
        internships=internships,
        difficulty="medium",
        already_asked_texts=[],
    )

    return {
        "resume_id": resume.resume_id,
        "filename": resume.filename,
        "extracted_name": resume.extracted_name,
        "education": _load(resume.extracted_education, []),
        "skills": skills,
        "languages": _load(resume.extracted_languages, []),
        "projects": projects,
        "internships": internships,
        "certifications": _load(resume.extracted_certifications, []),
        "summary": resume.summary,
        "text_preview": (resume.extracted_text or "")[:1200],
        "sample_personalized_question": sample_q["question_text"] if sample_q else None,
        "uploaded_at": resume.uploaded_at.isoformat() if resume.uploaded_at else None,
    }


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename = file.filename or "resume.pdf"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Please upload a PDF, DOCX, or TXT resume.",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="File too large. Maximum allowed size is 8 MB.")

    safe_name = f"user_{current_user.user_id}_{uuid.uuid4().hex[:8]}{ext}"
    saved_path = RESUME_UPLOAD_DIR / safe_name
    saved_path.write_bytes(content)

    try:
        parsed = parse_resume(saved_path)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not parse resume: {exc}")

    resume = Resume(
        user_id=current_user.user_id,
        filename=filename,
        file_path=str(saved_path),
        extracted_text=parsed["extracted_text"],
        extracted_name=parsed["extracted_name"],
        extracted_education=json.dumps(parsed["education"]),
        extracted_skills=json.dumps(parsed["skill_names"]),
        extracted_languages=json.dumps(parsed["languages"]),
        extracted_projects=json.dumps(parsed["projects"]),
        extracted_internships=json.dumps(parsed["internships"]),
        extracted_certifications=json.dumps(parsed["certifications"]),
        summary=parsed["summary"],
    )
    db.add(resume)

    # Sync newly discovered skills into student_skills without overwriting higher manual ratings
    for sk_info in parsed["skills"]:
        sk_name = sk_info["name"]
        sk_cat = sk_info["category"]
        skill_row = db.query(Skill).filter(Skill.skill_name.ilike(sk_name)).first()
        if not skill_row:
            skill_row = Skill(skill_name=sk_name, category=sk_cat)
            db.add(skill_row)
            db.flush()

        existing_link = (
            db.query(StudentSkill)
            .filter(
                StudentSkill.user_id == current_user.user_id,
                StudentSkill.skill_id == skill_row.skill_id,
            )
            .first()
        )
        if not existing_link:
            db.add(
                StudentSkill(
                    user_id=current_user.user_id,
                    skill_id=skill_row.skill_id,
                    proficiency=65,
                    source="resume",
                )
            )

    db.commit()
    db.refresh(resume)
    return _serialize_resume(resume)


@router.get("/analysis")
def get_resume_analysis(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    latest = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.user_id)
        .order_by(Resume.uploaded_at.desc(), Resume.resume_id.desc())
        .first()
    )
    if not latest:
        return {"has_resume": False, "analysis": None}
    return {"has_resume": True, "analysis": _serialize_resume(latest)}
