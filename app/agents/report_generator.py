"""Report generator and WhatsApp formatter.

Generates professional teacher reports and concise WhatsApp-friendly messages.
"""
from __future__ import annotations

from typing import List
from textwrap import shorten


def generate_teacher_report(student_name: str, subject: str | None, mcq_score: int, writing_score_0_10: int, total_score: int, weak_topics: List[str], improvement_topics: List[str]) -> dict:
    status = "Strong Learner" if total_score > 75 else ("Average Learner" if total_score >= 50 else "Slow Learner")
    report_lines = []
    report_lines.append(f"Student: {student_name}")
    if subject:
        report_lines.append(f"Subject: {subject}")
    report_lines.append(f"MCQ Score: {mcq_score}%")
    report_lines.append(f"Writing Score: {writing_score_0_10}/10")
    report_lines.append(f"Total Score: {total_score}%")
    report_lines.append(f"Status: {status}")
    if weak_topics:
        report_lines.append("Weak Areas: " + ", ".join(weak_topics[:6]))
    if improvement_topics:
        report_lines.append("Improvement Topics: " + ", ".join(improvement_topics[:6]))

    # Professional body
    body = (
        "\n".join(report_lines)
        + "\n\nLearning Behavior:\n"
        + "The student demonstrates their current understanding through objective and written assessments. "
        + "Recommendations focus on targeted practice, scaffolded exercises, and timely feedback."
    )

    # Recommendations
    recommendations = []
    if status == "Slow Learner":
        recommendations.append("Short, focused revision sessions targeting weak topics (15-20 mins daily)")
        recommendations.append("Use worked examples and step-by-step exercises")
        recommendations.append("Pair the student with a peer tutor or small-group intervention")
    elif status == "Average Learner":
        recommendations.append("Introduce analytical practice questions twice weekly")
        recommendations.append("Use formative quizzes to build confidence")
    else:
        recommendations.append("Provide extension tasks and problem-solving challenges")

    # Add topic-specific suggestions
    for t in improvement_topics[:3]:
        recommendations.append(f"Focus practice on: {shorten(t, width=60)}")

    return {
        "teacher_report": body,
        "student_summary": f"{student_name} scored {total_score}%. {status}.",
        "recommendations": recommendations,
    }


def whatsapp_draft(student_name: str, total_score: int, status: str, weak_topics: List[str], top_recommendation: str | None = None) -> str:
    """Return a concise 8-10 line WhatsApp-friendly message."""
    lines = []
    lines.append(f"Student: {student_name}")
    lines.append(f"Score: {total_score}%")
    lines.append(f"Status: {status}")
    if weak_topics:
        lines.append("Weak Topics: " + ", ".join(weak_topics[:4]))
    if top_recommendation:
        lines.append("Recommendation: " + top_recommendation)
    lines.append("Action: Schedule 15-20 min revision sessions")
    lines.append("Contact: Reply to discuss intervention plan")

    # Ensure 8-10 lines; pad if necessary
    while len(lines) < 8:
        lines.append("")

    # Trim to 10 lines max
    return "\n".join(lines[:10])


__all__ = ["generate_teacher_report", "whatsapp_draft"]

