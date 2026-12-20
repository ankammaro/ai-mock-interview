import json
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Interview, Recommendation, Resume, Skill, StudentSkill, User

router = APIRouter(prefix="/student", tags=["Student Analytics"])


def _load_json(val, default):
    if not val:
        return default
    try:
        return json.loads(val)
    except json.JSONDecodeError:
        return default


@router.get("/dashboard")
def get_student_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interviews = (
        db.query(Interview)
        .filter(Interview.user_id == current_user.user_id, Interview.status == "completed")
        .order_by(Interview.completed_at.asc(), Interview.interview_id.asc())
        .all()
    )

    scores = [iv.overall_score for iv in interviews if iv.overall_score is not None]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    latest_score = round(scores[-1], 1) if scores else 0.0
    best_score = round(max(scores), 1) if scores else 0.0
    improvement = round(scores[-1] - scores[0], 1) if len(scores) >= 2 else 0.0

    tech_scores = []
    hr_scores = []
    subject_buckets = {}
    rubric_totals = {"correctness": [], "relevance": [], "completeness": [], "clarity": []}
    score_trend = []

    for iv in interviews:
        rep = iv.report
        if not rep:
            continue
        if rep.technical_score is not None:
            tech_scores.append(rep.technical_score)
        if rep.hr_score is not None:
            hr_scores.append(rep.hr_score)
        rubric_totals["correctness"].append(rep.correctness_avg)
        rubric_totals["relevance"].append(rep.relevance_avg)
        rubric_totals["completeness"].append(rep.completeness_avg)
        rubric_totals["clarity"].append(rep.clarity_avg)

        subj = _load_json(rep.subject_scores, {})
        for cat, sc in subj.items():
            subject_buckets.setdefault(cat, []).append(sc)

        label_date = iv.completed_at.strftime("%b %d") if iv.completed_at else f"#{iv.interview_id}"
        score_trend.append(
            {
                "interview_id": iv.interview_id,
                "label": f"{label_date} ({iv.interview_type.title()})",
                "score": round(rep.total_score, 1),
                "mode": iv.mode,
                "type": iv.interview_type,
            }
        )

    subject_averages = {
        cat: round(sum(vals) / len(vals), 1)
        for cat, vals in subject_buckets.items()
    }
    strong_subjects = [
        {"subject": k, "score": v}
        for k, v in sorted(subject_averages.items(), key=lambda x: x[1], reverse=True)
        if v >= 7.0
    ]
    weak_subjects = [
        {"subject": k, "score": v}
        for k, v in sorted(subject_averages.items(), key=lambda x: x[1])
        if v < 6.5
    ]

    rubric_avg = {
        k: round(sum(v) / len(v), 1) if v else 0.0
        for k, v in rubric_totals.items()
    }

    recs = (
        db.query(Recommendation)
        .filter(Recommendation.user_id == current_user.user_id)
        .order_by(Recommendation.created_at.desc())
        .limit(6)
        .all()
    )

    skills_rows = (
        db.query(StudentSkill, Skill)
        .join(Skill, StudentSkill.skill_id == Skill.skill_id)
        .filter(StudentSkill.user_id == current_user.user_id)
        .all()
    )

    has_resume = db.query(Resume).filter(Resume.user_id == current_user.user_id).count() > 0

    return {
        "summary": {
            "total_interviews": len(interviews),
            "overall_score": avg_score,
            "latest_score": latest_score,
            "best_score": best_score,
            "improvement": improvement,
            "technical_score": round(sum(tech_scores) / len(tech_scores), 1) if tech_scores else 0.0,
            "hr_score": round(sum(hr_scores) / len(hr_scores), 1) if hr_scores else 0.0,
            "has_resume": has_resume,
            "skills_count": len(skills_rows),
        },
        "score_trend": score_trend,
        "subject_scores": subject_averages,
        "strong_subjects": strong_subjects,
        "weak_subjects": weak_subjects,
        "rubric_breakdown": rubric_avg,
        "recommendations": [
            {
                "id": r.recommendation_id,
                "topic": r.recommended_topic,
                "reason": r.reason,
                "priority": r.priority,
            }
            for r in recs
        ],
        "recent_interviews": [
            {
                "interview_id": iv.interview_id,
                "interview_type": iv.interview_type,
                "mode": iv.mode,
                "overall_score": iv.overall_score,
                "completed_at": iv.completed_at.isoformat() if iv.completed_at else None,
            }
            for iv in reversed(interviews[-6:])
        ],
    }
