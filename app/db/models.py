from datetime import datetime, UTC
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.dialects.sqlite import JSON

Base = declarative_base()
def utcnow_naive() -> datetime:
    """UTC timestamp stored as naive datetime for current schema compatibility."""
    return datetime.now(UTC).replace(tzinfo=None)


class Student(Base):
    __tablename__ = "students"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utcnow_naive)
    tests = relationship("Test", back_populates="student")
    interventions = relationship("Intervention", back_populates="student", cascade="all, delete-orphan")


class Test(Base):
    __tablename__ = "tests"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    subject = Column(String(255), nullable=True)
    difficulty = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=utcnow_naive)
    student = relationship("Student", back_populates="tests")
    questions = relationship("Question", back_populates="test", cascade="all, delete-orphan")
    report = relationship("Report", back_populates="test", uselist=False)


class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True, index=True)
    test_id = Column(Integer, ForeignKey("tests.id"), nullable=False)
    qtype = Column(String(50), nullable=False)  # 'mcq' or 'writing'
    prompt = Column(Text, nullable=False)
    options = Column(JSON, nullable=True)
    correct_answer = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utcnow_naive)
    test = relationship("Test", back_populates="questions")
    answers = relationship("Answer", back_populates="question", cascade="all, delete-orphan")


class Answer(Base):
    __tablename__ = "answers"
    id = Column(Integer, primary_key=True, index=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    student_answer = Column(Text, nullable=True)
    score = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=utcnow_naive)
    question = relationship("Question", back_populates="answers")


class Report(Base):
    __tablename__ = "reports"
    id = Column(Integer, primary_key=True, index=True)
    test_id = Column(Integer, ForeignKey("tests.id"), nullable=False)
    teacher_report = Column(Text, nullable=True)
    student_summary = Column(Text, nullable=True)
    recommendations = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=utcnow_naive)
    test = relationship("Test", back_populates="report")


class Intervention(Base):
    __tablename__ = "interventions"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True)
    action = Column(Text, nullable=False)
    owner = Column(String(255), nullable=True)
    due_date = Column(DateTime, nullable=True)
    status = Column(String(32), nullable=False, default="planned")  # planned | in_progress | done
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow_naive)
    updated_at = Column(DateTime, default=utcnow_naive, onupdate=utcnow_naive)
    student = relationship("Student", back_populates="interventions")

