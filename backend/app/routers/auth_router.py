import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import create_access_token, get_current_user, hash_password, verify_password
from app.database import get_db
from app.models import Skill, StudentProfile, StudentSkill, User
from app.schemas import LoginRequest, ProfileUpdateRequest, RegisterRequest

router = APIRouter(prefix="/auth", tags=["Authentication"])


def serialize_user(user: User, db: Session) -> dict:
    profile = user.profile
    skills = []
    if user.role == "student":
        rows = (
            db.query(StudentSkill, Skill)
            .join(Skill, StudentSkill.skill_id == Skill.skill_id)
            .filter(StudentSkill.user_id == user.user_id)
            .all()
        )
        skills = [
            {
                "skill_id": sk.skill_id,
                "name": sk.skill_name,
                "category": sk.category,
                "proficiency": link.proficiency,
                "source": link.source,
            }
            for link, sk in rows
        ]

    certs = []
    if profile and profile.certifications_text:
        try:
            parsed = json.loads(profile.certifications_text)
            certs = parsed if isinstance(parsed, list) else []
        except json.JSONDecodeError:
            certs = [c.strip() for c in profile.certifications_text.split(",") if c.strip()]

    return {
        "user_id": user.user_id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "profile": {
            "roll_number": profile.roll_number if profile else "",
            "branch": profile.branch if profile else "CSE",
            "cgpa": profile.cgpa if profile else 0.0,
            "graduation_year": profile.graduation_year if profile else 2027,
            "phone": profile.phone if profile else "",
            "bio": profile.bio if profile else "",
            "target_role": profile.target_role if profile else "Software Engineer",
            "certifications": certs,
        }
        if profile or user.role == "student"
        else None,
        "skills": skills,
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    role = payload.role.lower() if payload.role.lower() in ("student", "officer") else "student"
    user = User(
        name=payload.name.strip(),
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role=role,
    )
    db.add(user)
    db.flush()

    if role == "student":
        db.add(
            StudentProfile(
                user_id=user.user_id,
                branch=payload.branch.strip() or "CSE",
                roll_number=payload.roll_number.strip(),
                cgpa=payload.cgpa,
                graduation_year=payload.graduation_year,
            )
        )

    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.user_id), "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user, db)}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token = create_access_token({"sub": str(user.user_id), "role": user.role})
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user, db)}


@router.get("/me")
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return serialize_user(current_user, db)


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.name is not None and payload.name.strip():
        current_user.name = payload.name.strip()

    profile = current_user.profile
    if current_user.role == "student" and profile is None:
        profile = StudentProfile(user_id=current_user.user_id)
        db.add(profile)
        db.flush()

    if profile is not None:
        if payload.roll_number is not None:
            profile.roll_number = payload.roll_number.strip()
        if payload.branch is not None:
            profile.branch = payload.branch.strip()
        if payload.cgpa is not None:
            profile.cgpa = payload.cgpa
        if payload.graduation_year is not None:
            profile.graduation_year = payload.graduation_year
        if payload.phone is not None:
            profile.phone = payload.phone.strip()
        if payload.bio is not None:
            profile.bio = payload.bio.strip()
        if payload.target_role is not None:
            profile.target_role = payload.target_role.strip()
        if payload.certifications is not None:
            profile.certifications_text = json.dumps(payload.certifications)

    if payload.skills is not None and current_user.role == "student":
        db.query(StudentSkill).filter(StudentSkill.user_id == current_user.user_id).delete()
        seen = set()
        for item in payload.skills:
            name = str(item.get("name", "")).strip()
            if not name or name.lower() in seen:
                continue
            seen.add(name.lower())
            category = str(item.get("category", "Technical")).strip() or "Technical"
            proficiency = max(0, min(100, int(item.get("proficiency", 65))))

            sk = db.query(Skill).filter(Skill.skill_name.ilike(name)).first()
            if not sk:
                sk = Skill(skill_name=name, category=category)
                db.add(sk)
                db.flush()
            db.add(
                StudentSkill(
                    user_id=current_user.user_id,
                    skill_id=sk.skill_id,
                    proficiency=proficiency,
                    source=str(item.get("source", "manual")),
                )
            )

    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user, db)
