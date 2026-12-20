from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------
class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="student")
    branch: str = Field(default="CSE")
    roll_number: str = Field(default="")
    cgpa: float = Field(default=0.0, ge=0.0, le=10.0)
    graduation_year: int = Field(default=2027, ge=2020, le=2035)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    roll_number: Optional[str] = None
    branch: Optional[str] = None
    cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    graduation_year: Optional[int] = Field(default=None, ge=2020, le=2035)
    phone: Optional[str] = None
    bio: Optional[str] = None
    target_role: Optional[str] = None
    certifications: Optional[List[str]] = None
    skills: Optional[List[Dict[str, Any]]] = None  # [{"name": "Python", "category": "Programming", "proficiency": 80}]


# ---------- Interview ----------
class StartInterviewRequest(BaseModel):
    interview_type: str = Field(default="mixed")  # technical | hr | mixed
    mode: str = Field(default="voice")            # text | voice
    total_questions: int = Field(default=6, ge=3, le=12)
    focus_topics: List[str] = Field(default_factory=list)
    use_resume: bool = True
    audio_consent: bool = False
    camera_enabled: bool = False
    voice_name: str = Field(default="en-IN-NeerjaNeural")
    max_tab_switches: int = Field(default=3, ge=1, le=5)
    initial_difficulty: str = Field(default="easy")  # easy | medium | hard


class NextQuestionRequest(BaseModel):
    interview_id: int


class SubmitAnswerRequest(BaseModel):
    interview_id: int
    question_id: int
    answer_text: str = Field(..., min_length=1)
    code_snippet: Optional[str] = ""
    transcript_source: str = Field(default="typed")
    duration_seconds: Optional[float] = None
    audio_path: Optional[str] = None


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1200)
    voice_name: str = Field(default="en-IN-NeerjaNeural")


class ProctorEventRequest(BaseModel):
    interview_id: int
    event_type: str = Field(..., min_length=2, max_length=50)  # tab_switch | paste_attempt | camera_off | fullscreen_exit
    detail: str = Field(default="")


class CompleteInterviewRequest(BaseModel):
    interview_id: int
