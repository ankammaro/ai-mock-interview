import json
import random
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import AUDIO_UPLOAD_DIR
from app.database import get_db
from app.models import (
    Answer,
    Evaluation,
    Interview,
    InterviewReport,
    Question,
    Recommendation,
    Resume,
    Skill,
    StudentSkill,
    User,
)
from app.schemas import (
    CompleteInterviewRequest,
    NextQuestionRequest,
    ProctorEventRequest,
    StartInterviewRequest,
    SubmitAnswerRequest,
    TTSRequest,
)
from app.services.adaptive_engine import compute_next_difficulty, get_thresholds, normalize_difficulty
from app.services.ai_engine import active_ai_provider, evaluate_answer, generate_resume_question
from app.services.tts_service import AVAILABLE_VOICES, DEFAULT_VOICE, normalize_voice, synthesize_speech_mp3
from app.services.voice_service import transcribe_audio_file

router = APIRouter(prefix="/interview", tags=["AI Interview Engine"])

TECHNICAL_CATEGORIES = ["Python", "DBMS", "SQL", "OOP", "DSA", "Web", "Projects"]


def _load_json(val: Optional[str], default):
    if not val:
        return default
    try:
        return json.loads(val)
    except json.JSONDecodeError:
        return default


def _get_allowed_categories(interview: Interview) -> List[str]:
    focus = _load_json(interview.focus_topics, [])
    if focus:
        return focus
    if interview.interview_type == "hr":
        return ["HR", "Projects"]
    if interview.interview_type == "technical":
        return TECHNICAL_CATEGORIES
    return TECHNICAL_CATEGORIES + ["HR"]


def _pick_next_question(db: Session, interview: Interview, user: User) -> Question:
    asked_answers = db.query(Answer).filter(Answer.interview_id == interview.interview_id).all()
    asked_ids = {a.question_id for a in asked_answers}
    asked_texts = [a.question.question_text for a in asked_answers if a.question]
    seq_no = len(asked_answers) + 1
    target_diff = normalize_difficulty(interview.current_difficulty)
    allowed_cats = _get_allowed_categories(interview)

    latest_resume = None
    resume_skills: List[str] = []
    if interview.use_resume or interview.interview_type == "resume":
        latest_resume = (
            db.query(Resume)
            .filter(Resume.user_id == user.user_id)
            .order_by(Resume.uploaded_at.desc(), Resume.resume_id.desc())
            .first()
        )
        if latest_resume:
            resume_skills = _load_json(latest_resume.extracted_skills, [])

    # Should this turn ask a direct resume-personalized question?
    ask_direct_resume = False
    if latest_resume:
        if interview.interview_type == "resume":
            ask_direct_resume = True
        elif interview.interview_type in ("mixed", "technical") and seq_no in (1, 2, 4, 6):
            ask_direct_resume = True

    if ask_direct_resume and latest_resume:
        projects = _load_json(latest_resume.extracted_projects, [])
        internships = _load_json(latest_resume.extracted_internships, [])
        certifications = _load_json(latest_resume.extracted_certifications, [])

        # In mixed/technical Q2/Q4, alternate between project/dynamic and matching skill bank questions
        if interview.interview_type == "resume" or seq_no in (1, 4, 6):
            dyn = generate_resume_question(
                projects, resume_skills, internships, target_diff, asked_texts, certifications
            )
            if dyn:
                q = Question(
                    category=dyn["category"],
                    topic=dyn["topic"],
                    difficulty=dyn["difficulty"],
                    question_text=dyn["question_text"],
                    reference_concepts=json.dumps(dyn["reference_concepts"]),
                    sample_answer=dyn["sample_answer"],
                    is_dynamic=True,
                )
                db.add(q)
                db.commit()
                db.refresh(q)
                return q

        # Try picking a bank question whose category matches a skill on the student's resume
        if resume_skills:
            matching_cats = [
                cat for cat in TECHNICAL_CATEGORIES
                if any(sk.lower() == cat.lower() or cat.lower() in sk.lower() for sk in resume_skills)
            ]
            if matching_cats:
                skill_candidates = (
                    db.query(Question)
                    .filter(
                        Question.is_dynamic == False,  # noqa: E712
                        Question.category.in_(matching_cats),
                        Question.difficulty == target_diff,
                        ~Question.question_id.in_(asked_ids) if asked_ids else True,
                    )
                    .all()
                )
                if skill_candidates:
                    return random.choice(skill_candidates)

    # For mixed interviews, gently interleave an HR question
    if interview.interview_type == "mixed" and seq_no == interview.total_questions:
        pool_cats = ["HR"]
    elif interview.interview_type == "mixed" and seq_no % 3 == 0:
        pool_cats = ["HR"]
    else:
        pool_cats = allowed_cats

    # Query exact category + difficulty match first (prefer curated non-dynamic questions)
    candidates = (
        db.query(Question)
        .filter(
            Question.is_dynamic == False,  # noqa: E712
            Question.category.in_(pool_cats),
            Question.difficulty == target_diff,
            ~Question.question_id.in_(asked_ids) if asked_ids else True,
        )
        .all()
    )

    if not candidates:
        candidates = (
            db.query(Question)
            .filter(
                Question.is_dynamic == False,  # noqa: E712
                Question.category.in_(pool_cats),
                ~Question.question_id.in_(asked_ids) if asked_ids else True,
            )
            .all()
        )

    if not candidates:
        candidates = (
            db.query(Question)
            .filter(
                Question.is_dynamic == False,  # noqa: E712
                ~Question.question_id.in_(asked_ids) if asked_ids else True,
            )
            .all()
        )

    if not candidates:
        candidates = db.query(Question).filter(Question.is_dynamic == False).all()  # noqa: E712

    return random.choice(candidates)


def _finalize_interview(db: Session, interview: Interview, force_status: Optional[str] = None) -> InterviewReport:
    existing_report = db.query(InterviewReport).filter(InterviewReport.interview_id == interview.interview_id).first()
    if existing_report and interview.status in ("completed", "terminated") and force_status is None:
        return existing_report

    answers = (
        db.query(Answer)
        .filter(Answer.interview_id == interview.interview_id)
        .order_by(Answer.sequence_no.asc())
        .all()
    )
    evals = [a.evaluation for a in answers if a.evaluation is not None]

    if not evals:
        total_score = 0.0
        c_avg = r_avg = comp_avg = cl_avg = 0.0
        subject_scores = {}
        tech_score = None
        hr_score = None
    else:
        c_avg = round(sum(e.correctness for e in evals) / len(evals), 1)
        r_avg = round(sum(e.relevance for e in evals) / len(evals), 1)
        comp_avg = round(sum(e.completeness for e in evals) / len(evals), 1)
        cl_avg = round(sum(e.clarity for e in evals) / len(evals), 1)
        total_score = round(sum(e.weighted_score for e in evals) / len(evals) * 10, 1)

        subject_buckets = {}
        tech_vals = []
        hr_vals = []
        for a in answers:
            if not a.evaluation:
                continue
            cat = a.question.category if a.question else "General"
            subject_buckets.setdefault(cat, []).append(a.evaluation.weighted_score)
            if cat.lower() == "hr":
                hr_vals.append(a.evaluation.weighted_score)
            else:
                tech_vals.append(a.evaluation.weighted_score)

        subject_scores = {k: round(sum(v) / len(v), 1) for k, v in subject_buckets.items()}
        tech_score = round(sum(tech_vals) / len(tech_vals) * 10, 1) if tech_vals else None
        hr_score = round(sum(hr_vals) / len(hr_vals) * 10, 1) if hr_vals else None

    strengths = [
        f"Strong performance in {cat} ({score:.1f}/10)"
        for cat, score in subject_scores.items()
        if score >= 7.0
    ]
    weaknesses = [
        f"Needs improvement in {cat} ({score:.1f}/10)"
        for cat, score in subject_scores.items()
        if score < 6.0
    ]

    if not strengths and total_score >= 55:
        strengths.append("Steady communication and willingness to explain core concepts.")
    if not weaknesses and evals:
        weaknesses.append("Challenge yourself with hard-level follow-up and system design questions.")

    if force_status == "terminated" or interview.status == "terminated":
        interview.status = "terminated"
        summary = (
            f"Interview AUTO-TERMINATED ({interview.termination_reason or 'Tab switching violation'}). "
            f"Answered {len(answers)} question(s) before termination. Rubric score so far: {total_score:.1f}/100."
        )
    else:
        interview.status = "completed"
        summary = (
            f"Completed {len(answers)} {interview.mode}-mode question(s) in a {interview.interview_type} interview. "
            f"Overall rubric score: {total_score:.1f}/100 (Correctness {c_avg}/10, Relevance {r_avg}/10, "
            f"Completeness {comp_avg}/10, Clarity {cl_avg}/10)."
        )
    interview.overall_score = total_score
    interview.completed_at = datetime.now(timezone.utc)

    if existing_report:
        report = existing_report
        report.total_score = total_score
        report.technical_score = tech_score
        report.hr_score = hr_score
        report.correctness_avg = c_avg
        report.relevance_avg = r_avg
        report.completeness_avg = comp_avg
        report.clarity_avg = cl_avg
        report.strengths = json.dumps(strengths)
        report.weaknesses = json.dumps(weaknesses)
        report.subject_scores = json.dumps(subject_scores)
        report.summary = summary
    else:
        report = InterviewReport(
            interview_id=interview.interview_id,
            total_score=total_score,
            technical_score=tech_score,
            hr_score=hr_score,
            correctness_avg=c_avg,
            relevance_avg=r_avg,
            completeness_avg=comp_avg,
            clarity_avg=cl_avg,
            strengths=json.dumps(strengths),
            weaknesses=json.dumps(weaknesses),
            subject_scores=json.dumps(subject_scores),
            summary=summary,
        )
        db.add(report)

    # Update skill proficiency & recommendations for weak topics
    for cat, score10 in subject_scores.items():
        if score10 < 6.5:
            existing_rec = (
                db.query(Recommendation)
                .filter(
                    Recommendation.user_id == interview.user_id,
                    Recommendation.recommended_topic == cat,
                )
                .first()
            )
            reason = f"Scored {score10:.1f}/10 in your latest {interview.interview_type} interview. Review core concepts and practice medium-level examples."
            priority = "high" if score10 < 4.5 else "medium"
            if existing_rec:
                existing_rec.reason = reason
                existing_rec.priority = priority
            else:
                db.add(
                    Recommendation(
                        user_id=interview.user_id,
                        recommended_topic=cat,
                        reason=reason,
                        priority=priority,
                    )
                )

        # Update evaluated student skill proficiency slightly toward observed performance
        sk = db.query(Skill).filter(Skill.skill_name.ilike(cat)).first()
        if sk:
            link = (
                db.query(StudentSkill)
                .filter(StudentSkill.user_id == interview.user_id, StudentSkill.skill_id == sk.skill_id)
                .first()
            )
            observed = int(round(score10 * 10))
            if link:
                link.proficiency = int(round(link.proficiency * 0.5 + observed * 0.5))
            else:
                db.add(
                    StudentSkill(
                        user_id=interview.user_id,
                        skill_id=sk.skill_id,
                        proficiency=observed,
                        source="evaluated",
                    )
                )

    db.commit()
    db.refresh(report)
    return report


@router.get("/config")
def get_interview_config():
    return {
        "ai_provider": active_ai_provider(),
        "adaptive_thresholds": get_thresholds(),
        "categories": TECHNICAL_CATEGORIES + ["HR"],
        "voices": AVAILABLE_VOICES,
        "default_voice": DEFAULT_VOICE,
    }


@router.get("/voices")
def list_voices():
    return {"voices": AVAILABLE_VOICES, "default_voice": DEFAULT_VOICE}


@router.post("/tts")
async def generate_tts(
    payload: TTSRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        audio_bytes = await synthesize_speech_mp3(payload.text, payload.voice_name)
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={"Cache-Control": "no-store"},
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Neural TTS temporarily unavailable: {exc}",
        )


@router.post("/proctor-event")
def log_proctor_event(
    payload: ProctorEventRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.interview_id == payload.interview_id).first()
    if not interview or interview.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    events = _load_json(interview.proctor_events, [])
    penalty_map = {
        "tab_switch": 20.0,
        "fullscreen_exit": 12.0,
        "paste_attempt": 8.0,
        "camera_off": 5.0,
    }
    penalty = penalty_map.get(payload.event_type, 3.0)
    events.append(
        {
            "type": payload.event_type,
            "detail": (payload.detail or payload.event_type.replace("_", " ").title())[:180],
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
    interview.proctor_events = json.dumps(events)
    interview.integrity_score = round(
        max(0.0, (interview.integrity_score if interview.integrity_score is not None else 100.0) - penalty), 1
    )

    max_switches = interview.max_tab_switches or 3
    tab_switch_count = sum(1 for e in events if e.get("type") == "tab_switch")
    terminated = interview.status == "terminated"

    if (
        payload.event_type == "tab_switch"
        and not terminated
        and interview.status == "in_progress"
        and tab_switch_count >= max_switches
    ):
        terminated = True
        interview.termination_reason = (
            f"Auto-terminated after {tab_switch_count}/{max_switches} tab switch violation(s)."
        )
        interview.integrity_score = min(interview.integrity_score, 20.0)
        db.commit()
        _finalize_interview(db, interview, force_status="terminated")
    else:
        db.commit()

    return {
        "ok": True,
        "event_count": len(events),
        "tab_switch_count": tab_switch_count,
        "max_tab_switches": max_switches,
        "warnings_left": max(0, max_switches - tab_switch_count),
        "terminated": terminated,
        "termination_reason": interview.termination_reason or "",
        "integrity_score": interview.integrity_score,
        "events": events[-10:],
    }


@router.get("/session/{interview_id}")
def get_interview_session(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.interview_id == interview_id).first()
    if not interview or (interview.user_id != current_user.user_id and current_user.role != "officer"):
        raise HTTPException(status_code=404, detail="Interview session not found.")
    events = _load_json(interview.proctor_events, [])
    return {
        "interview_id": interview.interview_id,
        "interview_type": interview.interview_type,
        "mode": interview.mode,
        "status": interview.status,
        "total_questions": interview.total_questions,
        "current_difficulty": interview.current_difficulty,
        "voice_name": interview.voice_name or DEFAULT_VOICE,
        "camera_enabled": bool(interview.camera_enabled),
        "audio_consent": bool(interview.audio_consent),
        "integrity_score": interview.integrity_score if interview.integrity_score is not None else 100.0,
        "max_tab_switches": interview.max_tab_switches or 3,
        "tab_switch_count": sum(1 for e in events if e.get("type") == "tab_switch"),
        "termination_reason": interview.termination_reason or "",
        "proctor_events": events,
        "ai_provider": interview.ai_provider,
    }


@router.post("/start")
def start_interview(
    payload: StartInterviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview_type = payload.interview_type.lower()
    if interview_type not in ("technical", "hr", "mixed", "resume"):
        interview_type = "mixed"
    mode = payload.mode.lower()
    if mode not in ("text", "voice"):
        mode = "voice"

    chosen_voice = normalize_voice(payload.voice_name)
    interview = Interview(
        user_id=current_user.user_id,
        interview_type=interview_type,
        mode=mode,
        status="in_progress",
        total_questions=payload.total_questions,
        focus_topics=json.dumps(payload.focus_topics),
        current_difficulty=normalize_difficulty(payload.initial_difficulty),
        use_resume=(True if interview_type == "resume" else payload.use_resume),
        audio_consent=payload.audio_consent if mode == "voice" else False,
        camera_enabled=payload.camera_enabled,
        voice_name=chosen_voice,
        max_tab_switches=payload.max_tab_switches,
        termination_reason="",
        proctor_events="[]",
        integrity_score=100.0,
        ai_provider=active_ai_provider(),
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)

    first_q = _pick_next_question(db, interview, current_user)
    greeting_label = "resume deep-dive" if interview_type == "resume" else interview_type
    return {
        "interview_id": interview.interview_id,
        "interview_type": interview.interview_type,
        "mode": interview.mode,
        "total_questions": interview.total_questions,
        "current_difficulty": interview.current_difficulty,
        "voice_name": chosen_voice,
        "camera_enabled": bool(interview.camera_enabled),
        "integrity_score": 100.0,
        "max_tab_switches": interview.max_tab_switches,
        "tab_switch_count": 0,
        "proctor_events": [],
        "ai_provider": interview.ai_provider,
        "adaptive_thresholds": get_thresholds(),
        "greeting": (
            f"Hi {current_user.name.split()[0]}! Welcome to your Berri AI {greeting_label} mock interview. "
            f"I have reviewed your resume and will ask {interview.total_questions} personalized adaptive questions. "
            "Let's begin with your first question."
            if interview.use_resume and first_q.is_dynamic
            else (
                f"Hi {current_user.name.split()[0]}! Welcome to your Berri AI {greeting_label} mock interview. "
                f"I'll ask {interview.total_questions} adaptive questions. Let's start with your first question."
            )
        ),
        "question": {
            "question_id": first_q.question_id,
            "sequence_no": 1,
            "category": first_q.category,
            "topic": first_q.topic,
            "difficulty": first_q.difficulty,
            "question_text": first_q.question_text,
            "is_resume_personalized": bool(first_q.is_dynamic),
        },
    }


@router.post("/next-question")
def next_question(
    payload: NextQuestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.interview_id == payload.interview_id).first()
    if not interview or (interview.user_id != current_user.user_id and current_user.role != "officer"):
        raise HTTPException(status_code=404, detail="Interview session not found.")

    answered_count = db.query(Answer).filter(Answer.interview_id == interview.interview_id).count()
    if interview.status in ("completed", "terminated") or answered_count >= interview.total_questions:
        report = _finalize_interview(db, interview)
        return {
            "done": True,
            "terminated": interview.status == "terminated",
            "report_id": report.report_id,
            "interview_id": interview.interview_id,
            "total_score": report.total_score,
        }

    q = _pick_next_question(db, interview, current_user)
    return {
        "done": False,
        "current_difficulty": interview.current_difficulty,
        "question": {
            "question_id": q.question_id,
            "sequence_no": answered_count + 1,
            "category": q.category,
            "topic": q.topic,
            "difficulty": q.difficulty,
            "question_text": q.question_text,
            "is_resume_personalized": bool(q.is_dynamic),
        },
    }


@router.post("/submit-answer")
def submit_answer(
    payload: SubmitAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.interview_id == payload.interview_id).first()
    if not interview or interview.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    if interview.status in ("completed", "terminated"):
        raise HTTPException(status_code=400, detail="This interview is no longer active.")

    question = db.query(Question).filter(Question.question_id == payload.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    asked_count = db.query(Answer).filter(Answer.interview_id == interview.interview_id).count()
    ref_concepts = _load_json(question.reference_concepts, [])

    combined_answer = payload.answer_text.strip()
    if payload.code_snippet and payload.code_snippet.strip():
        combined_answer = f"{combined_answer}\n\nCode Snippet:\n{payload.code_snippet.strip()}"

    eval_result = evaluate_answer(
        question_text=question.question_text,
        category=question.category,
        difficulty=question.difficulty,
        answer_text=combined_answer,
        reference_concepts=ref_concepts,
        sample_answer=question.sample_answer,
        transcript_source=payload.transcript_source,
    )

    next_diff, adapt_action, adapt_reason = compute_next_difficulty(
        interview.current_difficulty,
        eval_result["weighted_score"],
    )

    answer = Answer(
        interview_id=interview.interview_id,
        question_id=question.question_id,
        sequence_no=asked_count + 1,
        difficulty_asked=question.difficulty,
        next_difficulty=next_diff,
        adaptation_reason=adapt_reason,
        answer_text=payload.answer_text.strip(),
        code_snippet=(payload.code_snippet or "").strip(),
        audio_path=payload.audio_path,
        duration_seconds=payload.duration_seconds,
        transcript_source=payload.transcript_source,
    )
    db.add(answer)
    db.flush()

    evaluation = Evaluation(
        answer_id=answer.answer_id,
        correctness=eval_result["correctness"],
        relevance=eval_result["relevance"],
        completeness=eval_result["completeness"],
        clarity=eval_result["clarity"],
        weighted_score=eval_result["weighted_score"],
        feedback=eval_result["feedback"],
        verdict=eval_result.get("verdict", "related"),
        verdict_label=eval_result.get("verdict_label", "Evaluated"),
        detected_errors=json.dumps(eval_result.get("detected_errors", [])),
        matched_concepts=json.dumps(eval_result.get("matched_concepts", [])),
        missing_concepts=json.dumps(eval_result["missing_concepts"]),
        improved_answer=eval_result["improved_answer"],
        mistake_explanation=eval_result["mistake_explanation"],
        communication_note=eval_result["communication_note"],
        evaluator_source=eval_result["evaluator_source"],
    )
    db.add(evaluation)

    interview.current_difficulty = next_diff
    db.commit()

    is_last = (asked_count + 1) >= interview.total_questions
    if is_last:
        _finalize_interview(db, interview)

    score_val = eval_result["weighted_score"]
    verdict = eval_result.get("verdict", "related")
    errors = eval_result.get("detected_errors") or []
    clean_correct = (eval_result.get("correct_answer") or "").replace("**", "")

    if verdict == "incorrect":
        first_err = errors[0].replace("**", "") if errors else "That answer was not quite right."
        if is_last:
            verbal_bridge = (
                f"Small correction: {first_err} The correct answer is: {clean_correct[:220]} "
                f"You scored {score_val} out of 10 on this final question. Let's open your full report!"
            )
        else:
            verbal_bridge = (
                f"Small correction: {first_err} Here is the right idea: {clean_correct[:200]} "
                f"Let's keep practicing with an {next_diff} question next."
            )
    elif verdict == "related":
        if is_last:
            verbal_bridge = (
                f"Good related answer! Even without exact keywords, you captured the main idea and scored {score_val} out of 10. "
                "Let's open your full scorecard!"
            )
        else:
            verbal_bridge = (
                f"Good related answer! I accepted your explanation and scored it {score_val} out of 10. "
                f"Check the refined answer below, and let's move to the next {next_diff} question."
            )
    elif is_last:
        verbal_bridge = (
            f"Excellent job! You scored {score_val} out of 10 on this final answer. "
            "Let's open your full scorecard and integrity report."
        )
    elif adapt_action == "increase":
        verbal_bridge = (
            f"Great response! You scored {score_val} out of 10. "
            f"Let's raise the difficulty to {next_diff} for the next question."
        )
    elif adapt_action == "mastery":
        verbal_bridge = (
            f"Strong mastery! You scored {score_val} out of 10. "
            "Let's stay at hard difficulty for the next question."
        )
    else:
        verbal_bridge = (
            f"Nice accurate answer! You scored {score_val} out of 10. "
            f"Let's continue at {next_diff} level."
        )

    return {
        "answer_id": answer.answer_id,
        "sequence_no": answer.sequence_no,
        "is_last": is_last,
        "verbal_bridge": verbal_bridge,
        "evaluation": eval_result,
        "adaptive": {
            "previous_difficulty": question.difficulty,
            "next_difficulty": next_diff,
            "action": adapt_action,
            "reason": adapt_reason,
        },
    }


@router.post("/transcribe")
async def transcribe_voice(
    audio: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    ext = Path(audio.filename or "recording.webm").suffix.lower() or ".webm"
    safe_name = f"u{current_user.user_id}_{uuid.uuid4().hex[:8]}{ext}"
    out_path = AUDIO_UPLOAD_DIR / safe_name
    data = await audio.read()
    out_path.write_bytes(data)

    result = transcribe_audio_file(out_path)
    result["audio_path"] = str(out_path)
    return result


@router.post("/complete")
def complete_interview(
    payload: CompleteInterviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.interview_id == payload.interview_id).first()
    if not interview or interview.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    report = _finalize_interview(db, interview)
    return {"interview_id": interview.interview_id, "report_id": report.report_id, "total_score": report.total_score}


@router.get("/history")
def get_interview_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Interview)
        .filter(Interview.user_id == current_user.user_id)
        .order_by(Interview.started_at.desc())
        .all()
    )
    return [
        {
            "interview_id": iv.interview_id,
            "interview_type": iv.interview_type,
            "mode": iv.mode,
            "status": iv.status,
            "total_questions": iv.total_questions,
            "answered_questions": len(iv.answers),
            "overall_score": iv.overall_score,
            "current_difficulty": iv.current_difficulty,
            "started_at": iv.started_at.isoformat() if iv.started_at else None,
            "completed_at": iv.completed_at.isoformat() if iv.completed_at else None,
        }
        for iv in rows
    ]


@router.get("/report/{interview_id}")
def get_interview_report(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = db.query(Interview).filter(Interview.interview_id == interview_id).first()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if interview.user_id != current_user.user_id and current_user.role != "officer":
        raise HTTPException(status_code=403, detail="Access denied to this report.")

    report = interview.report
    if not report:
        report = _finalize_interview(db, interview)

    qa_items = []
    for ans in interview.answers:
        ev = ans.evaluation
        qa_items.append(
            {
                "sequence_no": ans.sequence_no,
                "category": ans.question.category if ans.question else "General",
                "topic": ans.question.topic if ans.question else "",
                "difficulty_asked": ans.difficulty_asked,
                "next_difficulty": ans.next_difficulty,
                "adaptation_reason": ans.adaptation_reason,
                "question_text": ans.question.question_text if ans.question else "",
                "is_resume_personalized": bool(ans.question.is_dynamic) if ans.question else False,
                "answer_text": ans.answer_text,
                "code_snippet": ans.code_snippet or "",
                "transcript_source": ans.transcript_source,
                "evaluation": {
                    "correctness": ev.correctness,
                    "relevance": ev.relevance,
                    "completeness": ev.completeness,
                    "clarity": ev.clarity,
                    "weighted_score": ev.weighted_score,
                    "verdict": ev.verdict or ("correct" if ev.weighted_score >= 7 else ("related" if ev.weighted_score >= 4.5 else "incorrect")),
                    "verdict_label": ev.verdict_label or "Evaluated",
                    "detected_errors": _load_json(ev.detected_errors, []),
                    "matched_concepts": _load_json(ev.matched_concepts, []),
                    "feedback": ev.feedback,
                    "missing_concepts": _load_json(ev.missing_concepts, []),
                    "improved_answer": ev.improved_answer,
                    "correct_answer": ev.improved_answer,
                    "mistake_explanation": ev.mistake_explanation,
                    "communication_note": ev.communication_note,
                    "evaluator_source": ev.evaluator_source,
                }
                if ev
                else None,
            }
        )

    return {
        "interview": {
            "interview_id": interview.interview_id,
            "student_name": interview.user.name if interview.user else "",
            "student_email": interview.user.email if interview.user else "",
            "interview_type": interview.interview_type,
            "mode": interview.mode,
            "status": interview.status,
            "total_questions": interview.total_questions,
            "ai_provider": interview.ai_provider,
            "voice_name": interview.voice_name or DEFAULT_VOICE,
            "camera_enabled": bool(interview.camera_enabled),
            "integrity_score": interview.integrity_score if interview.integrity_score is not None else 100.0,
            "max_tab_switches": interview.max_tab_switches or 3,
            "termination_reason": interview.termination_reason or "",
            "proctor_events": _load_json(interview.proctor_events, []),
            "started_at": interview.started_at.isoformat() if interview.started_at else None,
            "completed_at": interview.completed_at.isoformat() if interview.completed_at else None,
        },
        "report": {
            "total_score": report.total_score,
            "technical_score": report.technical_score,
            "hr_score": report.hr_score,
            "correctness_avg": report.correctness_avg,
            "relevance_avg": report.relevance_avg,
            "completeness_avg": report.completeness_avg,
            "clarity_avg": report.clarity_avg,
            "strengths": _load_json(report.strengths, []),
            "weaknesses": _load_json(report.weaknesses, []),
            "subject_scores": _load_json(report.subject_scores, {}),
            "summary": report.summary,
        },
        "questions_and_answers": qa_items,
    }
