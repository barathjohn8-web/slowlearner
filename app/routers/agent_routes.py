import os
from fastapi import APIRouter, Depends
from app.models import schemas
from sqlalchemy.orm import Session
from app.db.session import get_db
# Note: import question generator lazily inside the route to avoid heavy imports at module load
from app.models.schemas import LearnerDetectionResponse
from app.agents.report_generator import generate_teacher_report, whatsapp_draft
from app.integrations.whatsapp_sender import send_parent_notification, send_teacher_notification
from app.services import crud

router = APIRouter()

def _normalize_mcq_text(value: str) -> str:
    return " ".join((value or "").strip().split()).upper()


@router.post("/start-test", response_model=schemas.StartTestResponse)
def start_test(payload: schemas.TopicsInput, db: Session = Depends(get_db)):
    # Lazy import to avoid pulling in RAG/embeddings at module import time
    from app.agents.question_generator import generator as qgen

    # Register student as soon as test starts so dashboards can discover the name.
    student_name = (payload.student_name or "").strip() or "Unknown"
    crud.create_student(db, student_name, email=f"{student_name}@student.edu")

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
    # Compatibility endpoint; return a generated report shell without fake scores.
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
    """
    CRITICAL: Save complete test flow to database.
    This endpoint persists all test data: student, test, questions, answers, and report.
    Called after test completion to ensure data persistence.
    """
    from app.agents.evaluator import evaluator
    from app.agents.detector import detector

    try:
        # 1. Create or get student
        student = crud.create_student(db, payload.student_name or "Unknown", email=None)
        
        # 2. Create test record
        difficulty = getattr(payload, "difficulty_preference", None) or "basic"
        test = crud.create_test(db, student.id, subject=subject, difficulty=difficulty)
        
        # 3. Save MCQ questions and answers
        for q, a in zip(payload.mcq_questions or [], payload.mcq_answers or []):
            question = crud.create_question(
                db, 
                test.id, 
                qtype="mcq", 
                prompt=q.question if hasattr(q, 'question') else str(q),
                options=q.options if hasattr(q, 'options') else [],
                answer=q.answer if hasattr(q, 'answer') else None
            )
            # Save student's answer
            score = 100 if (
                a
                and hasattr(q, 'answer')
                and _normalize_mcq_text(a) == _normalize_mcq_text(q.answer or "")
            ) else 0
            crud.create_answer(db, question.id, a or "", score=score)
        
        # 4. Save writing questions and answers
        for prompt, answer in zip(payload.writing_prompts or [], payload.writing_answers or []):
            question = crud.create_question(
                db,
                test.id,
                qtype="writing",
                prompt=prompt,
                options=None,
                answer=None
            )
            # For writing, evaluate content
            word_count = len((answer or "").split())
            score = 10 if word_count > 50 else (word_count // 5) if word_count > 0 else 0
            score = min(10, score)
            crud.create_answer(db, question.id, answer or "", score=int(score))
        
        # 5. Evaluate answers and generate report
        mcq_score = evaluator.grade_mcqs(payload.mcq_questions or [], payload.mcq_answers or [])
        writing_score_0_10 = evaluator.score_writings(payload.writing_prompts or [], payload.writing_answers or [])
        
        # 6. Detect learner type
        det = detector.analyze(
            payload.mcq_questions or [], 
            payload.mcq_answers or [], 
            payload.writing_prompts or [], 
            payload.writing_answers or []
        )
        
        # 7. Generate report
        total_score = det.get("total_score", int(round((mcq_score + (writing_score_0_10 * 10)) / 2)))
        rpt = generate_teacher_report(
            payload.student_name or "",
            subject,
            mcq_score,
            writing_score_0_10,
            total_score,
            det.get("mcq_weak_topics", []) or [],
            det.get("improvement_topics", []) or [],
        )
        
        # 8. Save report to database
        report = crud.create_report(
            db,
            test.id,
            teacher_report=rpt["teacher_report"],
            student_summary=rpt["student_summary"],
            recommendations=rpt["recommendations"]
        )

        # 9. Notify parent + teacher when a slow learner is detected.
        notification_result = {"triggered": False, "teacher": None, "parent": None}
        if (det.get("learner_type") or "").lower() == "slow learner":
            assessment_data = {
                "student_name": payload.student_name or "",
                "total_score": total_score,
                "learner_type": det.get("learner_type", ""),
                "recommendations": rpt.get("recommendations", []),
            }
            parent_phone = os.getenv("PARENT_WHATSAPP_NUMBER", "")
            teacher_phone = os.getenv("TEACHER_WHATSAPP_NUMBER", "")
            notification_result["triggered"] = True
            notification_result["parent"] = send_parent_notification(parent_phone, assessment_data)
            notification_result["teacher"] = send_teacher_notification(teacher_phone, assessment_data)
        
        return {
            "status": "success",
            "message": "Test complete and saved to database",
            "test_id": test.id,
            "student_id": student.id,
            "report_id": report.id,
            "score": total_score,
            "mcq_score": mcq_score,
            "writing_score_0_10": writing_score_0_10,
            "learner_type": det.get("learner_type", ""),
            "confidence_level": det.get("confidence_level", ""),
            "weak_topics": det.get("improvement_topics", []),
            "teacher_report": rpt["teacher_report"],
            "notifications": notification_result,
        }
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {
            "status": "error",
            "message": f"Failed to save test: {str(e)}"
        }
