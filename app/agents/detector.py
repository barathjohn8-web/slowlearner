"""Slow Learner Detection Agent.

Analyzes evaluation data and classifies learner type, confidence, and risk.
"""
from __future__ import annotations

from typing import List, Any
from app.agents.evaluator import evaluator


class Detector:
    def analyze(self, mcq_questions: List[Any], mcq_answers: List[str], writing_prompts: List[str], writing_answers: List[str]):
        mcq_score = evaluator.grade_mcqs(mcq_questions or [], mcq_answers or [])
        writing_score_0_10 = evaluator.score_writings(writing_prompts or [], writing_answers or [])
        writing_score = writing_score_0_10 * 10
        total_score = int((mcq_score + writing_score) / 2)

        # Determine learner type
        if total_score > 75:
            learner_type = "Strong Learner"
            risk_level = "low"
        elif 50 <= total_score <= 75:
            learner_type = "Average Learner"
            risk_level = "medium"
        else:
            learner_type = "Slow Learner"
            risk_level = "high"

        # Confidence level heuristic
        non_empty_mcq = sum(1 for a in (mcq_answers or []) if a and a.strip())
        non_empty_writing = sum(1 for a in (writing_answers or []) if a and a.strip())
        total_questions = max(1, len(mcq_questions or []) + len(writing_prompts or []))
        answered = non_empty_mcq + non_empty_writing
        answered_ratio = answered / total_questions
        if answered_ratio > 0.9 and total_score > 65:
            confidence = "high"
        elif answered_ratio > 0.6:
            confidence = "medium"
        else:
            confidence = "low"

        # Improvement topics: detect topics from MCQ questions where student erred
        weak_topics = []
        for q, a in zip(mcq_questions or [], mcq_answers or []):
            if not a or not q.answer or a.strip().upper() != q.answer.strip().upper():
                # try to heuristically extract topic from question text (scaffold)
                text = q.question
                # if question contains 'of <topic>' or 'about <topic>' pick that word(s)
                if "of " in text:
                    part = text.split("of ", 1)[1]
                    weak_topics.append(part.split('?')[0].strip())
                elif "about " in text:
                    part = text.split("about ", 1)[1]
                    weak_topics.append(part.split('?')[0].strip())
                else:
                    # fallback: use whole question short form
                    weak_topics.append(text if len(text) < 40 else text[:40])

        # Deduplicate and keep up to 5 topics
        improvement_topics = []
        for t in weak_topics:
            if t and t not in improvement_topics:
                improvement_topics.append(t)
            if len(improvement_topics) >= 5:
                break

        return {
            "learner_type": learner_type,
            "confidence_level": confidence,
            "risk_level": risk_level,
            "mcq_weak_topics": weak_topics,
            "improvement_topics": improvement_topics,
            "mcq_score": mcq_score,
            "writing_score_0_10": writing_score_0_10,
            "total_score": total_score,
        }


detector = Detector()

__all__ = ["detector", "Detector"]
