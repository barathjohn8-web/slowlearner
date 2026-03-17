"""Teacher routes for viewing reports and identifying slow learners."""
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional
import re
import csv
import io
from datetime import datetime, UTC
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db import models

router = APIRouter()


class StudentImportCsvRequest(BaseModel):
    csv_text: str


class InterventionCreateRequest(BaseModel):
    student_id: int
    action: str
    owner: Optional[str] = None
    due_date: Optional[str] = None  # ISO datetime string
    notes: Optional[str] = None
    status: Optional[str] = "planned"


class InterventionUpdateRequest(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    due_date: Optional[str] = None  # ISO datetime string
    owner: Optional[str] = None


def _extract_total_score(report_text: str) -> int | None:
    match = re.search(r"Total Score:\s*(\d+)%", report_text or "", flags=re.IGNORECASE)
    if not match:
        match = re.search(r"(\d+)%", report_text or "")
    return int(match.group(1)) if match else None


def _risk_level_from_report(report_text: str) -> str:
    score = _extract_total_score(report_text)
    if score is not None:
        if score > 75:
            return "low"
        if score >= 50:
            return "medium"
        return "high"

    text = (report_text or "").lower()
    if "slow learner" in text:
        return "high"
    if "average learner" in text:
        return "medium"
    if "strong learner" in text:
        return "low"
    return "medium"


def _parse_iso_datetime(value: Optional[str]) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return None


def _intervention_metrics(db: Session) -> dict:
    now = datetime.now(UTC).replace(tzinfo=None)
    interventions = db.query(models.Intervention).all()
    open_status = {"planned", "in_progress"}
    open_count = sum(1 for i in interventions if (i.status or "").lower() in open_status)
    overdue_count = sum(
        1
        for i in interventions
        if (i.status or "").lower() in open_status and i.due_date is not None and i.due_date < now
    )

    done_interventions = [i for i in interventions if (i.status or "").lower() == "done"]
    recovered = 0
    for inv in done_interventions:
        rows = (
            db.query(models.Test, models.Report)
            .join(models.Report, models.Report.test_id == models.Test.id)
            .filter(models.Test.student_id == inv.student_id)
            .order_by(models.Test.created_at.asc())
            .all()
        )
        before_scores: list[int] = []
        after_scores: list[int] = []
        for test, report in rows:
            score = _extract_total_score(report.teacher_report or "")
            if score is None:
                continue
            if test.created_at and test.created_at <= inv.created_at:
                before_scores.append(score)
            elif test.created_at and test.created_at > inv.created_at:
                after_scores.append(score)
        if before_scores and after_scores and (after_scores[-1] - before_scores[-1] >= 8):
            recovered += 1

    return {
        "open_interventions": open_count,
        "overdue_interventions": overdue_count,
        "recovered_after_intervention": recovered,
    }


@router.post("/teacher/add-topic")
def add_topic(
    teacher_name: str,
    topic_name: str,
    subject: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Deprecated endpoint retained for compatibility."""
    raise HTTPException(
        status_code=501,
        detail="Topic management is disabled until persistent storage is implemented.",
    )


@router.get("/teacher/dashboard")
def teacher_dashboard(teacher_name: str, db: Session = Depends(get_db)):
    """Get teacher dashboard with quick stats."""
    # Real database queries
    students = db.query(models.Student).all()
    tests = db.query(models.Test).all()
    reports = db.query(models.Report).all()
    
    # Calculate actual statistics
    total_students = len(students)
    total_tests = len(tests)
    
    # Calculate average score from reports
    avg_score = 0
    if reports:
        # Prefer "Total Score: N%" and fallback to first percentage token.
        extracted_scores: list[int] = []
        for report in reports:
            report_text = report.teacher_report or ""
            match = re.search(r"Total Score:\s*(\d+)%", report_text, flags=re.IGNORECASE)
            if not match:
                match = re.search(r"(\d+)%", report_text)
            if match:
                extracted_scores.append(int(match.group(1)))
        avg_score = (sum(extracted_scores) // len(extracted_scores)) if extracted_scores else 0
    
    # Count slow learners (score < 50% based on inference)
    slow_learners = 0
    for report in reports:
        if "Slow Learner" in report.teacher_report:
            slow_learners += 1
    
    intervention_stats = _intervention_metrics(db)

    return {
        "teacher": teacher_name,
        "students_taught": total_students,
        "total_tests_conducted": total_tests,
        "slow_learners_identified": slow_learners,
        "average_class_score": avg_score,
        "this_week_tests": total_tests,  # all tests in current data
        "open_interventions": intervention_stats["open_interventions"],
        "overdue_interventions": intervention_stats["overdue_interventions"],
        "recovered_after_intervention": intervention_stats["recovered_after_intervention"],
    }


@router.get("/teacher/students")
def get_all_students(db: Session = Depends(get_db)):
    """Get list of all students (for teacher view)."""
    students = db.query(models.Student).all()
    return {
        "total": len(students),
        "students": [
            {
                "id": s.id,
                "name": s.name,
                "email": s.email,
                "created_at": s.created_at
            }
            for s in students
        ]
    }


@router.post("/teacher/students/import-csv")
def import_students_csv(payload: StudentImportCsvRequest, db: Session = Depends(get_db)):
    """Bulk import students from CSV text with columns: name,email."""
    csv_text = (payload.csv_text or "").strip()
    if not csv_text:
        raise HTTPException(status_code=400, detail="CSV content is empty")

    reader = csv.reader(io.StringIO(csv_text))
    rows = list(reader)
    if not rows:
        raise HTTPException(status_code=400, detail="CSV has no rows")

    header = [str(h or "").strip().lower() for h in rows[0]]
    if not any(header):
        raise HTTPException(status_code=400, detail="CSV header is missing")

    # Flexible column detection; fallback to first/second column.
    name_idx = next((i for i, h in enumerate(header) if h in {"name", "student", "student_name", "full_name"}), 0)
    email_idx = next((i for i, h in enumerate(header) if h in {"email", "mail", "student_email"}), None)
    if email_idx is None and len(header) > 1:
        email_idx = 1

    created = 0
    duplicates = 0
    invalid = 0
    errors: list[str] = []

    try:
        for line_no, row in enumerate(rows[1:], start=2):
            if not row or not any(str(c).strip() for c in row):
                continue

            name = (row[name_idx].strip() if name_idx < len(row) else "")
            email = (row[email_idx].strip() if email_idx is not None and email_idx < len(row) else "")
            email = email or None

            if not name:
                invalid += 1
                errors.append(f"Line {line_no}: missing student name")
                continue

            existing = None
            if email:
                existing = (
                    db.query(models.Student)
                    .filter(func.lower(models.Student.email) == email.lower())
                    .first()
                )
            if not existing:
                existing = (
                    db.query(models.Student)
                    .filter(func.lower(models.Student.name) == name.lower())
                    .first()
                )

            if existing:
                duplicates += 1
                continue

            db.add(models.Student(name=name, email=email))
            created += 1

        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Failed to import CSV data")

    return {
        "status": "success",
        "created": created,
        "duplicates": duplicates,
        "invalid_rows": invalid,
        "total_rows": max(0, len(rows) - 1),
        "errors": errors[:10],
    }


@router.get("/teacher/interventions")
def list_interventions(
    student_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List interventions for tracking support actions."""
    q = db.query(models.Intervention, models.Student).join(models.Student, models.Student.id == models.Intervention.student_id)
    if student_id is not None:
        q = q.filter(models.Intervention.student_id == student_id)
    if status:
        q = q.filter(func.lower(models.Intervention.status) == status.lower())
    rows = q.order_by(models.Intervention.created_at.desc()).all()

    items = []
    for inv, student in rows:
        items.append(
            {
                "id": inv.id,
                "student_id": inv.student_id,
                "student_name": student.name,
                "action": inv.action,
                "owner": inv.owner,
                "due_date": inv.due_date.isoformat() if inv.due_date else None,
                "status": inv.status,
                "notes": inv.notes,
                "created_at": inv.created_at.isoformat() if inv.created_at else None,
                "updated_at": inv.updated_at.isoformat() if inv.updated_at else None,
            }
        )

    return {"total": len(items), "interventions": items}


@router.post("/teacher/interventions")
def create_intervention(payload: InterventionCreateRequest, db: Session = Depends(get_db)):
    """Create an intervention plan for a student."""
    student = db.query(models.Student).filter(models.Student.id == payload.student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    action = (payload.action or "").strip()
    if not action:
        raise HTTPException(status_code=400, detail="Action is required")

    due_dt = _parse_iso_datetime(payload.due_date)
    if payload.due_date and due_dt is None:
        raise HTTPException(status_code=400, detail="Invalid due_date format (expected ISO datetime)")

    status = (payload.status or "planned").lower()
    if status not in {"planned", "in_progress", "done"}:
        raise HTTPException(status_code=400, detail="Invalid status")

    item = models.Intervention(
        student_id=payload.student_id,
        action=action,
        owner=(payload.owner or "").strip() or None,
        due_date=due_dt,
        status=status,
        notes=(payload.notes or "").strip() or None,
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    return {
        "status": "success",
        "intervention_id": item.id,
        "student_id": item.student_id,
    }


@router.patch("/teacher/interventions/{intervention_id}")
def update_intervention(intervention_id: int, payload: InterventionUpdateRequest, db: Session = Depends(get_db)):
    """Update intervention status/details."""
    item = db.query(models.Intervention).filter(models.Intervention.id == intervention_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Intervention not found")

    if payload.status is not None:
        new_status = payload.status.lower()
        if new_status not in {"planned", "in_progress", "done"}:
            raise HTTPException(status_code=400, detail="Invalid status")
        item.status = new_status

    if payload.notes is not None:
        item.notes = (payload.notes or "").strip() or None

    if payload.owner is not None:
        item.owner = (payload.owner or "").strip() or None

    if payload.due_date is not None:
        due_dt = _parse_iso_datetime(payload.due_date)
        if payload.due_date and due_dt is None:
            raise HTTPException(status_code=400, detail="Invalid due_date format (expected ISO datetime)")
        item.due_date = due_dt

    item.updated_at = datetime.now(UTC).replace(tzinfo=None)
    db.commit()

    return {"status": "success", "intervention_id": item.id}


@router.get("/teacher/reports")
def get_all_reports(db: Session = Depends(get_db)):
    """Get all test reports for teacher review."""
    reports = db.query(models.Report).all()
    return {
        "total": len(reports),
        "reports": [
            {
                "id": r.id,
                "test_id": r.test_id,
                "teacher_report": r.teacher_report,
                "student_summary": r.student_summary,
                "recommendations": r.recommendations,
                "created_at": r.created_at
            }
            for r in reports
        ]
    }


@router.get("/teacher/slow-learners")
def get_slow_learners(db: Session = Depends(get_db)):
    """Get students needing support (medium/high risk), one entry per student."""
    learner_rows = (
        db.query(models.Test, models.Student, models.Report)
        .join(models.Student, models.Test.student_id == models.Student.id)
        .join(models.Report, models.Report.test_id == models.Test.id)
        .order_by(models.Report.created_at.desc())
        .all()
    )

    # Keep one row per student and preserve highest risk (high > medium > low).
    risk_rank = {"high": 3, "medium": 2, "low": 1}
    by_student: dict[int, dict] = {}

    for test, student, report in learner_rows:
        report_text = report.teacher_report or ""
        risk_level = _risk_level_from_report(report_text)
        if risk_level == "low":
            continue

        total_score = _extract_total_score(report_text)
        candidate = {
            "student_id": student.id,
            "student_name": student.name,
            "email": student.email,
            "risk_level": risk_level,
            "test_id": test.id,
            "total_score": total_score,
        }

        existing = by_student.get(student.id)
        if not existing or risk_rank[risk_level] > risk_rank[existing["risk_level"]]:
            by_student[student.id] = candidate

    slow_learners = list(by_student.values())
    slow_learners.sort(key=lambda x: (risk_rank.get(x["risk_level"], 0), x["student_name"]), reverse=True)

    return {
        "total_slow_learners": len(slow_learners),
        "learners": slow_learners[:20]  # Top 20
    }


@router.get("/teacher/student-performance/{student_id}")
def get_student_performance(student_id: int, db: Session = Depends(get_db)):
    """Get detailed performance metrics for a specific student."""
    student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    tests = db.query(models.Test).filter(models.Test.student_id == student_id).all()
    
    performance_data = {
        "student_id": student.id,
        "student_name": student.name,
        "email": student.email,
        "total_tests": len(tests),
        "tests": [
            {
                "test_id": t.id,
                "subject": t.subject,
                "difficulty": t.difficulty,
                "created_at": t.created_at,
                "question_count": len(t.questions)
            }
            for t in tests
        ]
    }
    
    return performance_data


@router.get("/teacher/analytics/student-progress")
def get_student_progress_analytics(student_id: int, limit: int = 12, db: Session = Depends(get_db)):
    """Get score trend over time for a student based on report total scores."""
    student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    capped_limit = max(3, min(limit, 50))
    rows = (
        db.query(models.Test, models.Report)
        .join(models.Report, models.Report.test_id == models.Test.id)
        .filter(models.Test.student_id == student_id)
        .order_by(models.Test.created_at.asc())
        .all()
    )

    points: list[dict] = []
    for test, report in rows:
        score = _extract_total_score(report.teacher_report or "")
        if score is None:
            continue
        points.append(
            {
                "test_id": test.id,
                "date": test.created_at.isoformat() if test.created_at else None,
                "score": score,
            }
        )

    if len(points) > capped_limit:
        points = points[-capped_limit:]

    trend = "insufficient_data"
    delta = 0
    if len(points) >= 2:
        delta = points[-1]["score"] - points[0]["score"]
        if delta >= 8:
            trend = "improving"
        elif delta <= -8:
            trend = "declining"
        else:
            trend = "stable"

    avg_score = int(sum(p["score"] for p in points) / len(points)) if points else None

    return {
        "student_id": student.id,
        "student_name": student.name,
        "total_points": len(points),
        "average_score": avg_score,
        "delta": delta,
        "trend": trend,
        "points": points,
    }


@router.get("/teacher/analytics/class-overview")
def get_class_overview_analytics(last_weeks: int = 8, db: Session = Depends(get_db)):
    """Get class-level analytics: risk distribution and weekly average score trend."""
    window_weeks = max(4, min(last_weeks, 26))
    rows = (
        db.query(models.Test, models.Report)
        .join(models.Report, models.Report.test_id == models.Test.id)
        .order_by(models.Test.created_at.asc())
        .all()
    )

    risk_distribution = {"low": 0, "medium": 0, "high": 0}
    weekly_buckets: dict[str, list[int]] = {}

    for test, report in rows:
        report_text = report.teacher_report or ""
        score = _extract_total_score(report_text)
        risk = _risk_level_from_report(report_text)
        if risk in risk_distribution:
            risk_distribution[risk] += 1

        if score is None or not test.created_at:
            continue
        iso = test.created_at.isocalendar()
        week_key = f"{iso.year}-W{iso.week:02d}"
        weekly_buckets.setdefault(week_key, []).append(score)

    week_keys = sorted(weekly_buckets.keys())
    if len(week_keys) > window_weeks:
        week_keys = week_keys[-window_weeks:]

    weekly_average = [
        {
            "week": wk,
            "avg_score": int(sum(weekly_buckets[wk]) / len(weekly_buckets[wk])),
            "tests_count": len(weekly_buckets[wk]),
        }
        for wk in week_keys
    ]

    all_scores = [score for scores in weekly_buckets.values() for score in scores]
    overall_avg = int(sum(all_scores) / len(all_scores)) if all_scores else None

    return {
        "total_reports": len(rows),
        "overall_average_score": overall_avg,
        "risk_distribution": risk_distribution,
        "weekly_average": weekly_average,
    }


@router.post("/teacher/send-notification/{student_id}")
def send_notification(student_id: int, message: str, db: Session = Depends(get_db)):
    """Send notification to student (via WhatsApp or email)."""
    student = db.query(models.Student).filter(models.Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    
    # Scaffold: log the notification
    return {
        "status": "success",
        "message": "Notification queued for sending",
        "student": student.name,
        "student_email": student.email
    }


__all__ = ["router"]
