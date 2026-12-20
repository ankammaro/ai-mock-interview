from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="student")  # student | officer
    created_at = Column(DateTime, default=utcnow)

    profile = relationship("StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    student_skills = relationship("StudentSkill", back_populates="user", cascade="all, delete-orphan")
    interviews = relationship("Interview", back_populates="user", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="user", cascade="all, delete-orphan")


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    profile_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), unique=True, nullable=False)
    roll_number = Column(String(40), default="")
    branch = Column(String(80), default="CSE")
    cgpa = Column(Float, default=0.0)
    graduation_year = Column(Integer, default=2027)
    phone = Column(String(30), default="")
    bio = Column(Text, default="")
    certifications_text = Column(Text, default="")  # JSON list or comma-separated
    target_role = Column(String(120), default="Software Engineer")
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="profile")


class Resume(Base):
    __tablename__ = "resumes"

    resume_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    extracted_text = Column(Text, default="")
    extracted_name = Column(String(120), default="")
    extracted_education = Column(Text, default="[]")       # JSON list
    extracted_skills = Column(Text, default="[]")          # JSON list
    extracted_languages = Column(Text, default="[]")       # JSON list
    extracted_projects = Column(Text, default="[]")        # JSON list of dicts
    extracted_internships = Column(Text, default="[]")     # JSON list
    extracted_certifications = Column(Text, default="[]")  # JSON list
    summary = Column(Text, default="")
    uploaded_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="resumes")


class Skill(Base):
    __tablename__ = "skills"

    skill_id = Column(Integer, primary_key=True, index=True)
    skill_name = Column(String(100), unique=True, nullable=False, index=True)
    category = Column(String(60), nullable=False, default="Technical")  # Programming | Database | Core CS | Web | AI/ML | Soft Skill

    student_links = relationship("StudentSkill", back_populates="skill", cascade="all, delete-orphan")


class StudentSkill(Base):
    __tablename__ = "student_skills"
    __table_args__ = (UniqueConstraint("user_id", "skill_id", name="uq_user_skill"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = Column(Integer, ForeignKey("skills.skill_id", ondelete="CASCADE"), nullable=False, index=True)
    proficiency = Column(Integer, default=60)  # 0-100
    source = Column(String(30), default="manual")  # manual | resume | evaluated

    user = relationship("User", back_populates="student_skills")
    skill = relationship("Skill", back_populates="student_links")


class Question(Base):
    __tablename__ = "questions"

    question_id = Column(Integer, primary_key=True, index=True)
    category = Column(String(60), nullable=False, index=True)    # Python | DBMS | SQL | OOP | DSA | HR | Projects | Web
    topic = Column(String(100), nullable=False, default="")
    difficulty = Column(String(20), nullable=False, default="easy")  # easy | medium | hard
    question_text = Column(Text, nullable=False)
    reference_concepts = Column(Text, default="[]")  # JSON list of key concepts
    sample_answer = Column(Text, default="")
    is_dynamic = Column(Boolean, default=False)      # True for LLM/resume generated questions
    created_at = Column(DateTime, default=utcnow)

    answers = relationship("Answer", back_populates="question")


class Interview(Base):
    __tablename__ = "interviews"

    interview_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    interview_type = Column(String(30), nullable=False, default="mixed")  # technical | hr | mixed
    mode = Column(String(20), nullable=False, default="text")             # text | voice
    status = Column(String(30), nullable=False, default="in_progress")    # in_progress | completed
    total_questions = Column(Integer, default=6)
    focus_topics = Column(Text, default="[]")         # JSON list
    current_difficulty = Column(String(20), default="easy")
    use_resume = Column(Boolean, default=True)
    audio_consent = Column(Boolean, default=False)
    camera_enabled = Column(Boolean, default=False)
    voice_name = Column(String(60), default="en-IN-NeerjaNeural")
    proctor_events = Column(Text, default="[]")       # JSON list of {type, detail, timestamp}
    integrity_score = Column(Float, default=100.0)    # 0-100 session focus score
    max_tab_switches = Column(Integer, default=3)     # 1 = strict exam mode, 3 = standard (2 warnings -> stop on 3rd)
    termination_reason = Column(String(255), default="")
    ai_provider = Column(String(40), default="hybrid_local")
    overall_score = Column(Float, nullable=True)      # 0-100
    started_at = Column(DateTime, default=utcnow)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="interviews")
    answers = relationship("Answer", back_populates="interview", cascade="all, delete-orphan", order_by="Answer.sequence_no")
    report = relationship("InterviewReport", back_populates="interview", uselist=False, cascade="all, delete-orphan")


class Answer(Base):
    __tablename__ = "answers"

    answer_id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.interview_id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("questions.question_id", ondelete="CASCADE"), nullable=False)
    sequence_no = Column(Integer, default=1)
    difficulty_asked = Column(String(20), default="easy")
    next_difficulty = Column(String(20), nullable=True)
    adaptation_reason = Column(String(255), default="")
    answer_text = Column(Text, default="")
    code_snippet = Column(Text, default="")
    audio_path = Column(String(500), nullable=True)
    duration_seconds = Column(Float, nullable=True)
    transcript_source = Column(String(40), default="typed")  # typed | browser_stt | whisper
    answered_at = Column(DateTime, default=utcnow)

    interview = relationship("Interview", back_populates="answers")
    question = relationship("Question", back_populates="answers")
    evaluation = relationship("Evaluation", back_populates="answer", uselist=False, cascade="all, delete-orphan")


class Evaluation(Base):
    __tablename__ = "evaluations"

    evaluation_id = Column(Integer, primary_key=True, index=True)
    answer_id = Column(Integer, ForeignKey("answers.answer_id", ondelete="CASCADE"), unique=True, nullable=False)
    correctness = Column(Float, default=0.0)     # 0-10 (weight 40%)
    relevance = Column(Float, default=0.0)       # 0-10 (weight 25%)
    completeness = Column(Float, default=0.0)    # 0-10 (weight 20%)
    clarity = Column(Float, default=0.0)         # 0-10 (weight 15%)
    weighted_score = Column(Float, default=0.0)  # 0-10
    feedback = Column(Text, default="")
    verdict = Column(String(30), default="related")       # correct | related | incorrect
    verdict_label = Column(String(80), default="Evaluated")
    detected_errors = Column(Text, default="[]")          # JSON list of factual mistakes
    matched_concepts = Column(Text, default="[]")         # JSON list of credited concepts
    missing_concepts = Column(Text, default="[]")         # JSON list
    improved_answer = Column(Text, default="")
    mistake_explanation = Column(Text, default="")
    communication_note = Column(Text, default="")     # Separate from technical correctness
    evaluator_source = Column(String(40), default="hybrid_rubric")
    evaluated_at = Column(DateTime, default=utcnow)

    answer = relationship("Answer", back_populates="evaluation")


class InterviewReport(Base):
    __tablename__ = "interview_reports"

    report_id = Column(Integer, primary_key=True, index=True)
    interview_id = Column(Integer, ForeignKey("interviews.interview_id", ondelete="CASCADE"), unique=True, nullable=False)
    total_score = Column(Float, default=0.0)         # 0-100
    technical_score = Column(Float, nullable=True)   # 0-100
    hr_score = Column(Float, nullable=True)          # 0-100
    correctness_avg = Column(Float, default=0.0)     # 0-10
    relevance_avg = Column(Float, default=0.0)       # 0-10
    completeness_avg = Column(Float, default=0.0)    # 0-10
    clarity_avg = Column(Float, default=0.0)         # 0-10
    strengths = Column(Text, default="[]")           # JSON list
    weaknesses = Column(Text, default="[]")          # JSON list
    subject_scores = Column(Text, default="{}")      # JSON dict
    summary = Column(Text, default="")
    generated_at = Column(DateTime, default=utcnow)

    interview = relationship("Interview", back_populates="report")


class Recommendation(Base):
    __tablename__ = "recommendations"

    recommendation_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    recommended_topic = Column(String(120), nullable=False)
    reason = Column(Text, default="")
    priority = Column(String(20), default="medium")  # high | medium | low
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="recommendations")
