import csv
import io
import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.auth import require_officer
from app.config import READINESS_WEIGHTS
from app.database import get_db
from app.models import Interview, Resume, Skill, StudentProfile, StudentSkill, User

router = APIRouter(prefix="/officer", tags=["Placement Officer Portal"])


def _load_json(val, default):
    if not val:
        return default
    try:
        return json.loads(val)
    except json.JSONDecodeError:
        return default


def _compute_student_metrics(user: User, db: Session) -> dict:
    profile = user.profile
    interviews = (
        db.query(Interview)
        .filter(Interview.user_id == user.user_id, Interview.status == "completed")
        .order_by(Interview.completed_at.asc(), Interview.interview_id.asc())
        .all()
    )

    scores = [iv.overall_score for iv in interviews if iv.overall_score is not None]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    latest_score = round(scores[-1], 1) if scores else 0.0
    improvement = round(scores[-1] - scores[0], 1) if len(scores) >= 2 else 0.0

    tech_vals = []
    hr_vals = []
    subj_buckets = {}

    for iv in interviews:
        if not iv.report:
            continue
        if iv.report.technical_score is not None:
            tech_vals.append(iv.report.technical_score)
        if iv.report.hr_score is not None:
            hr_vals.append(iv.report.hr_score)
        for cat, sc in _load_json(iv.report.subject_scores, {}).items():
            subj_buckets.setdefault(cat, []).append(sc)

    tech_avg = round(sum(tech_vals) / len(tech_vals), 1) if tech_vals else avg_score
    hr_avg = round(sum(hr_vals) / len(hr_vals), 1) if hr_vals else avg_score
    subj_avg = {k: round(sum(v) / len(v), 1) for k, v in subj_buckets.items()}

    has_resume = db.query(Resume).filter(Resume.user_id == user.user_id).count() > 0
    skills_count = db.query(StudentSkill).filter(StudentSkill.user_id == user.user_id).count()
    profile_completeness = 0
    if profile and profile.cgpa and profile.cgpa > 0:
        profile_completeness += 30
    if has_resume:
        profile_completeness += 40
    if skills_count >= 3:
        profile_completeness += 30

    consistency_score = min(100.0, len(interviews) * 33.3)

    # Transparent, documented preparation indicator (NOT a definitive measure of employability)
    readiness_score = round(
        tech_avg * READINESS_WEIGHTS["technical_avg"]
        + hr_avg * READINESS_WEIGHTS["hr_avg"]
        + consistency_score * READINESS_WEIGHTS["interview_consistency"]
        + profile_completeness * READINESS_WEIGHTS["profile_completeness"],
        1,
    ) if interviews else round(profile_completeness * READINESS_WEIGHTS["profile_completeness"], 1)

    if readiness_score >= 72:
        status_band = "Ready"
    elif readiness_score >= 52:
        status_band = "Developing"
    else:
        status_band = "Needs Training"

    return {
        "user_id": user.user_id,
        "name": user.name,
        "email": user.email,
        "roll_number": profile.roll_number if profile else "",
        "branch": profile.branch if profile else "CSE",
        "cgpa": profile.cgpa if profile else 0.0,
        "graduation_year": profile.graduation_year if profile else 2027,
        "target_role": profile.target_role if profile else "",
        "interviews_completed": len(interviews),
        "avg_score": avg_score,
        "latest_score": latest_score,
        "technical_score": tech_avg,
        "hr_score": hr_avg,
        "improvement": improvement,
        "has_resume": has_resume,
        "skills_count": skills_count,
        "readiness_score": readiness_score,
        "status_band": status_band,
        "subject_scores": subj_avg,
        "weakest_subject": min(subj_avg, key=subj_avg.get) if subj_avg else "Not assessed",
    }


@router.get("/dashboard")
def get_officer_dashboard(
    branch: Optional[str] = Query(default=None),
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    students_q = db.query(User).filter(User.role == "student")
    students = students_q.all()

    metrics: List[dict] = [_compute_student_metrics(u, db) for u in students]
    if branch and branch.lower() != "all":
        metrics = [m for m in metrics if m["branch"].lower() == branch.lower()]

    total_students = len(metrics)
    total_interviews = sum(m["interviews_completed"] for m in metrics)
    active_students = [m for m in metrics if m["interviews_completed"] > 0]
    avg_readiness = round(sum(m["readiness_score"] for m in metrics) / total_students, 1) if total_students else 0.0
    avg_score = round(sum(m["avg_score"] for m in active_students) / len(active_students), 1) if active_students else 0.0

    band_counts = {"Ready": 0, "Developing": 0, "Needs Training": 0}
    branch_buckets = {}
    subject_buckets = {}

    for m in metrics:
        band_counts[m["status_band"]] = band_counts.get(m["status_band"], 0) + 1
        branch_buckets.setdefault(m["branch"], []).append(m["readiness_score"])
        for cat, sc in m["subject_scores"].items():
            subject_buckets.setdefault(cat, []).append(sc)

    subject_gap_data = [
        {"subject": cat, "avg_score": round(sum(vals) / len(vals), 1), "gap": round(max(0.0, 10.0 - sum(vals) / len(vals)), 1)}
        for cat, vals in subject_buckets.items()
    ]
    subject_gap_data.sort(key=lambda x: x["avg_score"])

    branch_averages = [
        {"branch": br, "avg_readiness": round(sum(vals) / len(vals), 1), "count": len(vals)}
        for br, vals in branch_buckets.items()
    ]

    all_branches = sorted({
        (p.branch or "CSE") for p in db.query(StudentProfile).all()
    })

    needs_training = sorted(
        [m for m in metrics if m["status_band"] == "Needs Training"],
        key=lambda x: x["readiness_score"],
    )
    top_prepared = sorted(metrics, key=lambda x: x["readiness_score"], reverse=True)[:5]

    return {
        "kpis": {
            "total_students": total_students,
            "total_interviews": total_interviews,
            "avg_readiness": avg_readiness,
            "avg_interview_score": avg_score,
            "ready_count": band_counts["Ready"],
            "developing_count": band_counts["Developing"],
            "needs_training_count": band_counts["Needs Training"],
        },
        "readiness_formula": READINESS_WEIGHTS,
        "readiness_note": (
            "Readiness score is a transparent preparation indicator (Technical 45% + HR 20% + "
            "Practice Consistency 20% + Profile Completeness 15%) — not a definitive measure of employability."
        ),
        "branches": all_branches,
        "band_distribution": band_counts,
        "branch_averages": branch_averages,
        "subject_skill_gaps": subject_gap_data,
        "students_needing_training": needs_training,
        "top_prepared": top_prepared,
        "all_students": sorted(metrics, key=lambda x: x["readiness_score"], reverse=True),
    }


@router.get("/students")
def list_students(
    search: Optional[str] = Query(default=None),
    branch: Optional[str] = Query(default=None),
    status_band: Optional[str] = Query(default=None),
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    students = db.query(User).filter(User.role == "student").all()
    metrics = [_compute_student_metrics(u, db) for u in students]

    if search:
        q = search.lower().strip()
        metrics = [
            m for m in metrics
            if q in m["name"].lower() or q in m["email"].lower() or q in (m["roll_number"] or "").lower()
        ]
    if branch and branch.lower() != "all":
        metrics = [m for m in metrics if m["branch"].lower() == branch.lower()]
    if status_band and status_band.lower() != "all":
        metrics = [m for m in metrics if m["status_band"].lower() == status_band.lower()]

    return sorted(metrics, key=lambda x: x["readiness_score"], reverse=True)


@router.get("/student/{user_id}")
def get_student_detail(
    user_id: int,
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.user_id == user_id, User.role == "student").first()
    if not user:
        raise HTTPException(status_code=404, detail="Student not found.")

    metrics = _compute_student_metrics(user, db)
    skills = (
        db.query(StudentSkill, Skill)
        .join(Skill, StudentSkill.skill_id == Skill.skill_id)
        .filter(StudentSkill.user_id == user.user_id)
        .all()
    )
    interviews = (
        db.query(Interview)
        .filter(Interview.user_id == user.user_id)
        .order_by(Interview.started_at.desc())
        .all()
    )
    latest_resume = (
        db.query(Resume)
        .filter(Resume.user_id == user.user_id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )

    return {
        "metrics": metrics,
        "skills": [
            {"name": sk.skill_name, "category": sk.category, "proficiency": link.proficiency}
            for link, sk in skills
        ],
        "resume_summary": {
            "filename": latest_resume.filename,
            "summary": latest_resume.summary,
            "projects": _load_json(latest_resume.extracted_projects, []),
        }
        if latest_resume
        else None,
        "interviews": [
            {
                "interview_id": iv.interview_id,
                "interview_type": iv.interview_type,
                "mode": iv.mode,
                "status": iv.status,
                "overall_score": iv.overall_score,
                "integrity_score": iv.integrity_score if iv.integrity_score is not None else 100.0,
                "proctor_flags": len(_load_json(iv.proctor_events, [])),
                "started_at": iv.started_at.isoformat() if iv.started_at else None,
            }
            for iv in interviews
        ],
    }


@router.get("/export")
def export_placement_csv(
    officer: User = Depends(require_officer),
    db: Session = Depends(get_db),
):
    students = db.query(User).filter(User.role == "student").all()
    metrics = sorted([_compute_student_metrics(u, db) for u in students], key=lambda x: x["readiness_score"], reverse=True)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Roll Number", "Name", "Email", "Branch", "CGPA",
        "Interviews Completed", "Avg Score (%)", "Technical (%)", "HR (%)",
        "Improvement", "Readiness Score", "Status Band", "Weakest Subject",
    ])
    for m in metrics:
        writer.writerow([
            m["roll_number"], m["name"], m["email"], m["branch"], m["cgpa"],
            m["interviews_completed"], m["avg_score"], m["technical_score"], m["hr_score"],
            m["improvement"], m["readiness_score"], m["status_band"], m["weakest_subject"],
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=placement_readiness_report.csv"},
    )
