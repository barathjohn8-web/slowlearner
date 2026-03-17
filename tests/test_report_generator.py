from app.agents.report_generator import generate_teacher_report, whatsapp_draft
from app.agents.evaluator import evaluator
from app.agents.detector import detector


def test_generate_teacher_report_basic():
    rpt = generate_teacher_report("John", "Math", 60, 6, 60, ["Loops"], ["Loops"])
    assert "Student: John" in rpt["teacher_report"]
    assert "MCQ Score" in rpt["teacher_report"]
    assert isinstance(rpt["recommendations"], list)


def test_whatsapp_draft_lines():
    draft = whatsapp_draft("John", 45, "Slow Learner", ["Loops"], None)
    lines = draft.splitlines()
    assert len(lines) >= 7
    assert "Student: John" in draft


def test_e2e_report_flow_without_server():
    # Simulate evaluation -> detection -> report generation without starting FastAPI
    mcq_qs = [{"question": "What is loops?", "options": ["A","B","C","D"], "answer": "A"}]
    mcq_answers = ["B"]
    writing_prompts = ["Explain loops"]
    writing_answers = ["Loops repeat statements."]

    mcq_score = evaluator.grade_mcqs([type('Q', (), q)() for q in mcq_qs], mcq_answers)
    writing_score_0_10 = evaluator.score_writings(writing_prompts, writing_answers)
    det = detector.analyze([type('Q', (), q)() for q in mcq_qs], mcq_answers, writing_prompts, writing_answers)
    rpt = generate_teacher_report("Jane", "Science", mcq_score, writing_score_0_10, det.get("total_score", 0), det.get("improvement_topics", []), det.get("improvement_topics", []))
    assert "Student: Jane" in rpt["teacher_report"]
    assert isinstance(rpt["recommendations"], list)
