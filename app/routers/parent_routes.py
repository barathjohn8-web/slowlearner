"""Parent routes for viewing child performance and receiving reports."""
from fastapi import APIRouter, HTTPException, Depends, Body
import re
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db import models

router = APIRouter()


def _extract_score(report_text: str) -> int | None:
    match = re.search(r"Total Score:\s*(\d+)%", report_text, flags=re.IGNORECASE)
    if not match:
        match = re.search(r"(\d+)%", report_text)
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None


def _extract_topic_list(report_text: str, label: str) -> list[str]:
    pattern = rf"{re.escape(label)}:\s*(.+)"
    match = re.search(pattern, report_text, flags=re.IGNORECASE)
    if not match:
        return []
    topics = [t.strip() for t in match.group(1).split(",")]
    return [t for t in topics if t]


@router.get("/parent/children")
def list_children(db: Session = Depends(get_db)):
    """List available students for parent selector."""
    students = db.query(models.Student).order_by(models.Student.created_at.desc()).all()
    return {
        "total": len(students),
        "children": [
            {"id": s.id, "name": s.name, "email": s.email, "created_at": s.created_at}
            for s in students
        ],
    }


@router.get("/parent/dashboard/{child_id}")
def parent_dashboard(child_id: int, db: Session = Depends(get_db)):
    """Get parent dashboard with child's performance summary."""
    student = db.query(models.Student).filter(models.Student.id == child_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    tests = (
        db.query(models.Test)
        .filter(models.Test.student_id == child_id)
        .order_by(models.Test.created_at.asc())
        .all()
    )
    
    reports = (
        db.query(models.Report)
        .join(models.Test)
        .filter(models.Test.student_id == child_id)
        .order_by(models.Report.created_at.asc())
        .all()
    )
    extracted_scores: list[int] = []
    learner_type = "No Classification"
    weak_areas: list[str] = []
    improvement_topics: list[str] = []
    recommendation_pool: list[str] = []

    for report in reports:
        text = report.teacher_report or ""
        score = _extract_score(text)
        if score is not None:
            extracted_scores.append(score)
        if "Slow Learner" in text:
            learner_type = "Slow Learner"
        elif "Strong Learner" in text and learner_type != "Slow Learner":
            learner_type = "Strong Learner"
        elif "Average Learner" in text and learner_type == "No Classification":
            learner_type = "Average Learner"
        weak_areas.extend(_extract_topic_list(text, "Weak Areas"))
        improvement_topics.extend(_extract_topic_list(text, "Improvement Topics"))
        recommendation_pool.extend([r for r in (report.recommendations or []) if r])

    average_score = (sum(extracted_scores) // len(extracted_scores)) if extracted_scores else None
    if len(extracted_scores) > 1:
        if extracted_scores[-1] > extracted_scores[0]:
            trend = "improving"
        elif extracted_scores[-1] < extracted_scores[0]:
            trend = "declining"
        else:
            trend = "stable"
    else:
        trend = "no_data"

    unique_improvement = list(dict.fromkeys(improvement_topics))[:6]
    unique_weak = list(dict.fromkeys(weak_areas))[:6]
    unique_recommendations = list(dict.fromkeys(recommendation_pool))[:5]

    dashboard = {
        "child_name": student.name,
        "child_id": student.id,
        "email": student.email,
        "latest_performance": {
            "total_tests": len(tests),
            "average_score": average_score,
            "trend": trend,
            "last_test_date": tests[-1].created_at if tests else None
        },
        "learner_type": learner_type,
        "learning_categories": {
            "strong_areas": [],
            "needs_improvement": unique_weak or unique_improvement,
        },
        "recommendations": unique_recommendations,
    }
    
    return dashboard


@router.get("/parent/child-reports/{child_id}")
def get_child_reports(child_id: int, limit: int = 10, db: Session = Depends(get_db)):
    """Get all test reports for a specific child."""
    student = db.query(models.Student).filter(models.Student.id == child_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    tests = db.query(models.Test).filter(models.Test.student_id == child_id).all()
    reports = []
    
    for test in tests[:limit]:
        test_report = db.query(models.Report).filter(models.Report.test_id == test.id).first()
        if test_report:
            reports.append({
                "test_id": test.id,
                "subject": test.subject,
                "difficulty": test.difficulty,
                "teacher_report": test_report.teacher_report,
                "student_summary": test_report.student_summary,
                "recommendations": test_report.recommendations,
                "created_at": test_report.created_at
            })
    
    return {
        "child_name": student.name,
        "total_reports": len(reports),
        "reports": reports
    }


@router.get("/parent/progress-analytics/{child_id}")
def get_progress_analytics(child_id: int, db: Session = Depends(get_db)):
    """Get analytics on child's learning progress over time (real data from tests)."""
    student = db.query(models.Student).filter(models.Student.id == child_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    tests = (
        db.query(models.Test)
        .filter(models.Test.student_id == child_id)
        .order_by(models.Test.created_at.asc())
        .all()
    )
    reports = (
        db.query(models.Report)
        .join(models.Test)
        .filter(models.Test.student_id == child_id)
        .order_by(models.Report.created_at.asc())
        .all()
    )
    
    # Calculate real analytics from test results
    subject_scores = {}
    overall_learner_type = "Average Learner"
    
    report_scores: list[int] = []
    recommendation_pool: list[str] = []

    for report in reports:
        report_text = report.teacher_report or ""
        # Extract learner classification from report
        if "Strong Learner" in report_text:
            overall_learner_type = "Strong Learner"
        elif "Slow Learner" in report_text:
            overall_learner_type = "Slow Learner"
        score = _extract_score(report_text)
        if score is not None:
            report_scores.append(score)
        recommendation_pool.extend([r for r in (report.recommendations or []) if r])
        
        # Parse subject from associated test
        test = next((t for t in tests if t.id == report.test_id), None)
        if test and test.subject:
            subject = test.subject
            if subject not in subject_scores:
                subject_scores[subject] = []
            # Extract score percentage
            subject_score = _extract_score(report_text)
            if subject_score is not None:
                subject_scores[subject].append(subject_score)
    
    # Calculate average score per subject
    subject_performance = {}
    for subject, scores in subject_scores.items():
        avg = sum(scores) // len(scores) if scores else 0
        trend = "improving" if (scores and scores[-1] > scores[0] + 5) else "stable" if not scores or abs(scores[-1] - scores[0]) <= 5 else "needs improvement"
        subject_performance[subject] = {"average": avg, "trend": trend}
    
    # Add some default subjects if none found
    if not subject_performance:
        subject_performance = {
            "General": {"average": 0, "trend": "no data"}
        }
    
    answer_rows = (
        db.query(models.Answer.score, models.Question.qtype)
        .join(models.Question, models.Answer.question_id == models.Question.id)
        .join(models.Test, models.Question.test_id == models.Test.id)
        .filter(models.Test.student_id == child_id)
        .all()
    )
    mcq_scores = [int(score) for score, qtype in answer_rows if qtype == "mcq" and score is not None]
    writing_scores = [int(score) for score, qtype in answer_rows if qtype == "writing" and score is not None]
    average_mcq_score = int(sum(mcq_scores) / len(mcq_scores)) if mcq_scores else 0
    average_writing_score = round(sum(writing_scores) / len(writing_scores), 2) if writing_scores else 0.0

    if len(report_scores) > 1:
        if report_scores[-1] > report_scores[0]:
            overall_trend = "improving"
        elif report_scores[-1] < report_scores[0]:
            overall_trend = "declining"
        else:
            overall_trend = "stable"
    else:
        overall_trend = "no_data"

    analytics = {
        "child_name": student.name,
        "progress_summary": {
            "tests_completed": len(tests),
            "average_mcq_score": average_mcq_score,
            "average_writing_score": average_writing_score,
            "overall_trend": overall_trend,
            "learner_classification": overall_learner_type,
        },
        "subject_performance": subject_performance,
        "next_steps": list(dict.fromkeys(recommendation_pool))[:5],
    }
    
    return analytics


@router.post("/parent/request-teacher-meeting/{child_id}")
def request_teacher_meeting(
    child_id: int,
    payload: dict | None = Body(default=None),
    db: Session = Depends(get_db),
):
    """Parent sends meeting request to teacher."""
    student = db.query(models.Student).filter(models.Student.id == child_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    message = payload.get("message") if isinstance(payload, dict) else None
    
    return {
        "status": "success",
        "message": "Meeting request submitted to teacher",
        "student_name": student.name,
        "parent_message": message or "No message provided"
    }


@router.get("/parent/notifications/{child_id}")
def get_notifications(child_id: int, limit: int = 20, db: Session = Depends(get_db)):
    """Get recent notifications/updates about child (from actual test history)."""
    student = db.query(models.Student).filter(models.Student.id == child_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Generate real notifications from test history
    tests = db.query(models.Test).filter(models.Test.student_id == child_id).order_by(models.Test.created_at.desc()).all()
    
    notifications = []
    for i, test in enumerate(tests[:limit], 1):
        # Get report for this test
        report = db.query(models.Report).filter(models.Report.test_id == test.id).first()
        
        # Test completion notification
        notifications.append({
            "id": i * 2 - 1,
            "type": "test_completed",
            "message": f"Your child completed a test in {test.subject or 'General'}",
            "timestamp": test.created_at.isoformat() if test.created_at else "Just now",
            "read": i > 3  # Mark older as read
        })
        
        # Report notification
        if report:
            notifications.append({
                "id": i * 2,
                "type": "report_generated",
                "message": f"Assessment report for {test.subject or 'test'} is ready",
                "timestamp": report.created_at.isoformat() if report.created_at else "Just now",
                "read": i > 3
            })
    
    return {
        "child_name": student.name,
        "total_notifications": len(notifications),
        "notifications": notifications[:limit]
    }


__all__ = ["router"]
