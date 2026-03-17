"""Evaluation agent: MCQ auto-grader and writing-answer scorer (scaffold).

Scoring rules (scaffold):
- MCQ: exact-match comparison to `MCQItem.answer` (case-insensitive). Returns 0-100 percent.
- Writing: heuristic length + keyword presence scoring, returns 0-10 scale per answer; final writing_score is average of items.
"""
from __future__ import annotations

from typing import List, Any
import re
from app.integrations.groq_client import GroqClient


class Evaluator:
    def __init__(self):
        self.llm = GroqClient()

    def _normalize_mcq_text(self, value: str) -> str:
        return " ".join((value or "").strip().split()).upper()

    def grade_mcqs(self, questions: List[Any], answers: List[str]) -> int:
        if not questions:
            return 0
        total = len(questions)
        correct = 0
        for q, a in zip(questions, answers or []):
            if not a:
                continue
            if q.answer and self._normalize_mcq_text(a) == self._normalize_mcq_text(q.answer):
                correct += 1
        return int(round((correct / total) * 100))

    def score_writings(self, prompts: List[str], answers: List[str]) -> int:
        if not answers:
            return 0
        scores = []
        for prompt, ans in zip(prompts, answers):
            score = self._score_writing_with_llm(prompt, ans)
            if score is None:
                score = self._score_writing_heuristic(prompt, ans)
            scores.append(score)
        avg = sum(scores) / len(scores)
        return int(round(avg))

    def _score_writing_heuristic(self, prompt: str, ans: str) -> int:
        words = len(ans.split())
        base = min(8, words // 20)
        tokens = [t.lower().strip('.,') for t in prompt.split() if len(t) > 3]
        bonus = 0
        for tok in tokens[:5]:
            if tok in ans.lower():
                bonus = 1
                break
        return min(10, base + bonus)

    def _score_writing_with_llm(self, prompt: str, ans: str) -> int | None:
        if not ans.strip():
            return 0
        grading_prompt = (
            "You are grading a student's short answer.\n"
            f"Question: {prompt}\n"
            f"Student answer: {ans}\n\n"
            "Give only one integer score from 0 to 10 (no explanation). "
            "Use relevance, correctness, clarity, and completeness."
        )
        try:
            raw = self.llm.generate(grading_prompt)
        except Exception:
            return None

        match = re.search(r"\b([0-9]|10)\b", raw or "")
        if not match:
            return None
        val = int(match.group(1))
        return max(0, min(10, val))


evaluator = Evaluator()

__all__ = ["evaluator", "Evaluator"]
