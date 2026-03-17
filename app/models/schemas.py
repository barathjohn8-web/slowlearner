from typing import List, Optional
from pydantic import BaseModel, Field


class TopicsInput(BaseModel):
    student_name: Optional[str] = ""
    subject: Optional[str] = ""
    topics: List[str]
    difficulty_preference: Optional[str] = ""


class MCQItem(BaseModel):
    question: str
    options: List[str]
    answer: Optional[str] = None


class WritingItem(BaseModel):
    prompt: str
    max_words: Optional[int] = 200


class StartTestResponse(BaseModel):
    mcq: List[MCQItem]
    writing_test: List[WritingItem]


class SubmitAnswersRequest(BaseModel):
    student_name: Optional[str] = ""
    mcq_questions: Optional[List[MCQItem]] = Field(default_factory=list)
    mcq_answers: Optional[List[str]] = Field(default_factory=list)
    writing_prompts: Optional[List[str]] = Field(default_factory=list)
    writing_answers: Optional[List[str]] = Field(default_factory=list)


class EvaluationResponse(BaseModel):
    mcq_score: int
    writing_score: int
    total_score: int
    weak_topics: List[str] = Field(default_factory=list)


class ReportResponse(BaseModel):
    teacher_report: str
    student_summary: str
    recommendations: List[str]


class LearnerDetectionResponse(BaseModel):
    learner_type: str
    confidence_level: str
    risk_level: str
    improvement_topics: List[str]
