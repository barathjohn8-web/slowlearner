"""Extended routes with database persistence for tests and reports."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.models import schemas
from app.models.schemas import LearnerDetectionResponse
from app.agents.report_generator import generate_teacher_report, whatsapp_draft
from app.db.session import get_db
from app.services import crud

router = APIRouter()


@router.post("/start-test", response_model=schemas.StartTestResponse)
def start_test(payload: schemas.TopicsInput):
    # Lazy import to avoid pulling in RAG/embeddings at module import time
    from app.agents.question_generator import generator as qgen

    seed_docs = [f"Topic: {t}. Basic notes about {t}." for t in payload.topics]
    qgen.seed_knowledge(seed_docs)
    test = qgen.generate_for_topics(payload.topics, student_name=payload.student_name, difficulty=payload.difficulty_preference or "basic")
    return test


@router.post("/submit-answers", response_model=schemas.EvaluationResponse)
def submit_answers(payload: schemas.SubmitAnswersRequest):
    # Use the evaluator agent to score MCQs and writing answers
    from app.agents.evaluator import evaluator

    mcq_score = evaluator.grade_mcqs(payload.mcq_questions or [], payload.mcq_answers or [])
    writing_score_0_10 = evaluator.score_writings(payload.writing_prompts or [], payload.writing_answers or [])
    # convert writing score to 0-100 for compatibility in total calculation
    writing_score = int(writing_score_0_10 * 10)
    total_score = int(round((mcq_score + writing_score) / 2))
    # weak_topics detection is scaffolded empty list; advanced detection will be added later
    return schemas.EvaluationResponse(mcq_score=mcq_score, writing_score=writing_score_0_10, total_score=total_score, weak_topics=[])


@router.get("/get-report", response_model=schemas.ReportResponse)
def get_report(student_name: str):
    rpt = generate_teacher_report(
        student_name=student_name,
        subject=None,
        mcq_score=0,
        writing_score_0_10=0,
        total_score=0,
        weak_topics=[],
        improvement_topics=[],
    )
    return schemas.ReportResponse(
        teacher_report=rpt["teacher_report"],
        student_summary=rpt["student_summary"],
        recommendations=rpt["recommendations"],
    )


@router.post("/generate-report", response_model=schemas.ReportResponse)
def generate_report(student_name: str, subject: str | None = None, mcq_score: int = 0, writing_score_0_10: int = 0, weak_topics: list[str] | None = None, improvement_topics: list[str] | None = None):
    weak_topics = weak_topics or []
    improvement_topics = improvement_topics or []
    writing_score = writing_score_0_10 * 10
    total_score = int(round((mcq_score + writing_score) / 2))
    rpt = generate_teacher_report(student_name, subject, mcq_score, writing_score_0_10, total_score, weak_topics, improvement_topics)
    return schemas.ReportResponse(teacher_report=rpt["teacher_report"], student_summary=rpt["student_summary"], recommendations=rpt["recommendations"])


@router.post("/whatsapp-draft")
def get_whatsapp_draft(student_name: str, total_score: int, status: str, weak_topics: list[str] | None = None):
    weak_topics = weak_topics or []
    top_rec = None
    draft = whatsapp_draft(student_name, total_score, status, weak_topics, top_rec)
    return {"draft": draft}


@router.post("/generate-report-from-answers", response_model=schemas.ReportResponse)
def generate_report_from_answers(payload: schemas.SubmitAnswersRequest, subject: str | None = None):
    """End-to-end: evaluate answers, detect learner type, and produce a teacher report."""
    from app.agents.evaluator import evaluator
    from app.agents.detector import detector

    mcq_score = evaluator.grade_mcqs(payload.mcq_questions or [], payload.mcq_answers or [])
    writing_score_0_10 = evaluator.score_writings(payload.writing_prompts or [], payload.writing_answers or [])

    det = detector.analyze(payload.mcq_questions or [], payload.mcq_answers or [], payload.writing_prompts or [], payload.writing_answers or [])

    total_score = det.get("total_score", int(round((mcq_score + (writing_score_0_10 * 10)) / 2)))
    rpt = generate_teacher_report(payload.student_name or "", subject, mcq_score, writing_score_0_10, total_score, det.get("mcq_weak_topics", []) or [], det.get("improvement_topics", []))

    # also produce a whatsapp draft (not returned in response_model to keep schema stable)
    draft = whatsapp_draft(payload.student_name or "", total_score, det.get("learner_type", ""), det.get("improvement_topics", []), None)

    return schemas.ReportResponse(teacher_report=rpt["teacher_report"], student_summary=rpt["student_summary"], recommendations=rpt["recommendations"])


@router.post("/detect-learner", response_model=LearnerDetectionResponse)
def detect_learner(payload: schemas.SubmitAnswersRequest):
    from app.agents.detector import detector

    res = detector.analyze(payload.mcq_questions or [], payload.mcq_answers or [], payload.writing_prompts or [], payload.writing_answers or [])
    return LearnerDetectionResponse(
        learner_type=res["learner_type"],
        confidence_level=res["confidence_level"],
        risk_level=res["risk_level"],
        improvement_topics=res["improvement_topics"],
    )


@router.post("/save-test-flow")
def save_test_flow(payload: schemas.SubmitAnswersRequest, subject: str | None = None, db: Session = Depends(get_db)):
    """Persist a complete test flow (questions, answers, evaluation, report) to the database."""
    from app.agents.evaluator import evaluator
    from app.agents.detector import detector

    # Create/get student
    student = crud.create_student(db, payload.student_name or "Unknown", email=None)

    # Create test record
    test = crud.create_test(db, student.id, subject=subject, difficulty=None)

    # Store questions and answers
    for q, a in zip(payload.mcq_questions or [], payload.mcq_answers or []):
        if isinstance(q, dict):
            q = type('Q', (), q)()
        question = crud.create_question(db, test.id, qtype="mcq", prompt=q.question, options=q.options, answer=q.answer)
        crud.create_answer(db, question.id, student_answer=a or "", score=None)

    for prompt, ans in zip(payload.writing_prompts or [], payload.writing_answers or []):
        question = crud.create_question(db, test.id, qtype="writing", prompt=prompt, options=None, answer=None)
        crud.create_answer(db, question.id, student_answer=ans or "", score=None)

    # Evaluate and detect
    mcq_score = evaluator.grade_mcqs(payload.mcq_questions or [], payload.mcq_answers or [])
    writing_score_0_10 = evaluator.score_writings(payload.writing_prompts or [], payload.writing_answers or [])
    det = detector.analyze(payload.mcq_questions or [], payload.mcq_answers or [], payload.writing_prompts or [], payload.writing_answers or [])
    total_score = det.get("total_score", int(round((mcq_score + (writing_score_0_10 * 10)) / 2)))

    rpt = generate_teacher_report(
        payload.student_name or "",
        subject,
        mcq_score,
        writing_score_0_10,
        total_score,
        det.get("improvement_topics", []),
        det.get("improvement_topics", [])
    )

    # Save report
    report = crud.create_report(
        db,
        test.id,
        teacher_report=rpt["teacher_report"],
        student_summary=rpt["student_summary"],
        recommendations=rpt["recommendations"]
    )

    return {
        "test_id": test.id,
        "student_id": student.id,
        "report_id": report.id,
        "learner_type": det.get("learner_type"),
        "total_score": total_score,
        "message": "Test flow saved to database"
    }
