"""CRUD operations for persisting tests, answers, and reports to the database."""
from __future__ import annotations

from typing import List, Optional
from sqlalchemy.orm import Session
from app.db import models
from app.models.schemas import MCQItem, WritingItem


def create_student(db: Session, name: str, email: Optional[str] = None) -> models.Student:
    """Create or get a student by name."""
    student = db.query(models.Student).filter(models.Student.name == name).first()
    if student:
        return student
    student = models.Student(name=name, email=email)
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


def create_test(db: Session, student_id: int, subject: Optional[str] = None, difficulty: Optional[str] = None) -> models.Test:
    test = models.Test(student_id=student_id, subject=subject, difficulty=difficulty)
    db.add(test)
    db.commit()
    db.refresh(test)
    return test


def create_question(db: Session, test_id: int, qtype: str, prompt: str, options: Optional[List[str]] = None, answer: Optional[str] = None) -> models.Question:
    question = models.Question(test_id=test_id, qtype=qtype, prompt=prompt, options=options, correct_answer=answer)
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


def create_answer(db: Session, question_id: int, student_answer: str, score: Optional[int] = None) -> models.Answer:
    answer = models.Answer(question_id=question_id, student_answer=student_answer, score=score)
    db.add(answer)
    db.commit()
    db.refresh(answer)
    return answer


def create_report(db: Session, test_id: int, teacher_report: str, student_summary: str, recommendations: Optional[List[str]] = None) -> models.Report:
    report = models.Report(test_id=test_id, teacher_report=teacher_report, student_summary=student_summary, recommendations=recommendations)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def get_test_by_id(db: Session, test_id: int) -> Optional[models.Test]:
    return db.query(models.Test).filter(models.Test.id == test_id).first()


def get_report_by_test_id(db: Session, test_id: int) -> Optional[models.Report]:
    return db.query(models.Report).filter(models.Report.test_id == test_id).first()


def get_student_by_name(db: Session, name: str) -> Optional[models.Student]:
    return db.query(models.Student).filter(models.Student.name == name).first()


__all__ = [
    "create_student",
    "create_test",
    "create_question",
    "create_answer",
    "create_report",
    "get_test_by_id",
    "get_report_by_test_id",
    "get_student_by_name",
]
