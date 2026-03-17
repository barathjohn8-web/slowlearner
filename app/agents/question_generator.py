"""Question generator agent using RAG + LLM prompts (scaffold)."""
from __future__ import annotations

from typing import List, Any
import json
import re
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from app.integrations.groq_client import GroqClient
from app.services.rag import RAGEngine
from app.models import schemas


class QuestionGenerator:
    def __init__(self):
        self.rag = RAGEngine()
        self.llm = GroqClient()

    def seed_knowledge(self, docs: List[str]):
        # Keep each assessment request isolated so topics from prior runs do not leak.
        self.rag.store.reset()
        self.rag.doc_store.docs = []
        self.rag._next_id = 0
        self.rag.ingest_documents(docs)

    def _fallback_test(self, topics: List[str]) -> schemas.StartTestResponse:
        mcq_items = []
        writing_items = []

        topic_definitions = {
            "variables": {
                "question": "What is a variable in programming?",
                "options": [
                    "A container that holds a value or data",
                    "A type of loop statement",
                    "A function definition",
                    "A comment in code",
                ],
                "answer": "A container that holds a value or data",
            },
            "loops": {
                "question": "What is the purpose of a loop?",
                "options": [
                    "To repeat a block of code multiple times",
                    "To store data in memory",
                    "To declare variables",
                    "To import libraries",
                ],
                "answer": "To repeat a block of code multiple times",
            },
            "arrays": {
                "question": "What is an array?",
                "options": [
                    "A collection of elements stored in contiguous memory",
                    "A function that sorts data",
                    "A keyword in Python",
                    "A type of comment",
                ],
                "answer": "A collection of elements stored in contiguous memory",
            },
            "constants": {
                "question": "What is a constant?",
                "options": [
                    "A fixed value that cannot be changed after assignment",
                    "A variable that changes frequently",
                    "A type of loop",
                    "A way to import modules",
                ],
                "answer": "A fixed value that cannot be changed after assignment",
            },
            "functions": {
                "question": "What is a function?",
                "options": [
                    "A reusable block of code that performs a specific task",
                    "A type of variable",
                    "A way to import libraries",
                    "A comment marker",
                ],
                "answer": "A reusable block of code that performs a specific task",
            },
            "conditions": {
                "question": "What are conditional statements used for?",
                "options": [
                    "To execute code based on whether a condition is true or false",
                    "To create loops",
                    "To declare variables",
                    "To import modules",
                ],
                "answer": "To execute code based on whether a condition is true or false",
            },
        }

        for t in topics:
            if t.lower() in topic_definitions:
                d = topic_definitions[t.lower()]
                mcq_items.append(
                    schemas.MCQItem(question=d["question"], options=d["options"], answer=d["answer"])
                )
            else:
                mcq_items.append(
                    schemas.MCQItem(
                        question=f"Which statement best describes {t}?",
                        options=[
                            "A fundamental concept in programming",
                            "Only used in advanced courses",
                            "A deprecated feature",
                            "Not relevant in modern development",
                        ],
                        answer="A fundamental concept in programming",
                    )
                )

        mcq_items = self._ensure_ten_mcq(topics, mcq_items)

        prompt = f"Write a detailed explanation covering: {', '.join(topics)}. Include examples where applicable."
        writing_items.append(schemas.WritingItem(prompt=prompt, max_words=250))
        return schemas.StartTestResponse(mcq=mcq_items, writing_test=writing_items)

    def _ensure_ten_mcq(self, topics: List[str], current_items: List[schemas.MCQItem]) -> List[schemas.MCQItem]:
        items = list(current_items)
        seen_questions = {q.question.strip().lower() for q in items if q.question}
        normalized_topics = [t.strip() for t in topics if t and t.strip()]
        if not normalized_topics:
            normalized_topics = ["programming basics"]

        template_builders = [
            lambda topic: schemas.MCQItem(
                question=f"What best describes {topic}?",
                options=[
                    f"{topic} is a core programming concept",
                    f"{topic} is only used for hardware repair",
                    f"{topic} means deleting code files",
                    f"{topic} is not used in software development",
                ],
                answer=f"{topic} is a core programming concept",
            ),
            lambda topic: schemas.MCQItem(
                question=f"Which statement about {topic} is most accurate?",
                options=[
                    f"{topic} helps solve coding problems in a structured way",
                    f"{topic} is only relevant outside computer science",
                    f"{topic} cannot be learned or practiced",
                    f"{topic} is the same as random guessing",
                ],
                answer=f"{topic} helps solve coding problems in a structured way",
            ),
            lambda topic: schemas.MCQItem(
                question=f"Why is understanding {topic} important for beginners?",
                options=[
                    f"It builds strong fundamentals in programming through {topic}",
                    "It removes the need to practice coding",
                    "It guarantees code works without testing",
                    "It is unrelated to writing programs",
                ],
                answer=f"It builds strong fundamentals in programming through {topic}",
            ),
            lambda topic: schemas.MCQItem(
                question=f"When applying {topic}, what is a good approach?",
                options=[
                    "Use clear logic, small steps, and test the result",
                    "Skip testing and assume the first answer is correct",
                    "Avoid reading requirements before coding",
                    "Use unrelated concepts instead of the topic",
                ],
                answer="Use clear logic, small steps, and test the result",
            ),
            lambda topic: schemas.MCQItem(
                question=f"Which outcome is most likely when {topic} is applied correctly?",
                options=[
                    "Code becomes easier to understand and maintain",
                    "Programs always run without any bugs automatically",
                    "Testing is no longer necessary",
                    "All coding standards can be ignored",
                ],
                answer="Code becomes easier to understand and maintain",
            ),
            lambda topic: schemas.MCQItem(
                question=f"What is a common beginner mistake with {topic}?",
                options=[
                    "Using it without understanding the logic behind it",
                    "Documenting code clearly",
                    "Testing with small examples",
                    "Breaking complex tasks into steps",
                ],
                answer="Using it without understanding the logic behind it",
            ),
            lambda topic: schemas.MCQItem(
                question=f"How can a student improve at {topic}?",
                options=[
                    "Practice regularly with small coding exercises",
                    "Avoid all feedback from tests",
                    "Memorize answers without understanding",
                    "Skip problem-solving practice",
                ],
                answer="Practice regularly with small coding exercises",
            ),
            lambda topic: schemas.MCQItem(
                question=f"Which learning strategy best supports mastering {topic}?",
                options=[
                    "Study concepts, then apply them in practical tasks",
                    "Only read theory and never write code",
                    "Copy code without checking results",
                    "Ignore errors while learning",
                ],
                answer="Study concepts, then apply them in practical tasks",
            ),
            lambda topic: schemas.MCQItem(
                question=f"What is the benefit of reviewing mistakes in {topic} practice?",
                options=[
                    "It helps identify weak points and improve accuracy",
                    "It guarantees perfect scores without effort",
                    "It removes the need for future practice",
                    "It is not useful for learning",
                ],
                answer="It helps identify weak points and improve accuracy",
            ),
            lambda topic: schemas.MCQItem(
                question=f"In real projects, why does {topic} matter?",
                options=[
                    "It supports writing reliable and structured solutions",
                    "It is unrelated to software quality",
                    "It replaces all teamwork and planning",
                    "It is only needed for exams",
                ],
                answer="It supports writing reliable and structured solutions",
            ),
            lambda topic: schemas.MCQItem(
                question=f"What should you check first when solving a {topic} question?",
                options=[
                    "The problem requirement and expected output",
                    "Random syntax from unrelated chapters",
                    "Only the final answer from someone else",
                    "Nothing; start coding immediately without planning",
                ],
                answer="The problem requirement and expected output",
            ),
        ]

        for idx in range(200):
            if len(items) >= 10:
                break
            topic = normalized_topics[idx % len(normalized_topics)]
            builder = template_builders[idx % len(template_builders)]
            q = builder(topic)
            key = q.question.strip().lower()
            if key in seen_questions:
                continue
            items.append(q)
            seen_questions.add(key)

        if len(items) > 10:
            items = items[:10]

        return items

    def _extract_json(self, raw: str) -> dict[str, Any] | None:
        cleaned = raw.strip()
        try:
            obj = json.loads(cleaned)
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass

        match = re.search(r"\{[\s\S]*\}", cleaned)
        if not match:
            return None
        try:
            obj = json.loads(match.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            return None
        return None

    def _normalize_llm_result(self, parsed: dict[str, Any]) -> schemas.StartTestResponse | None:
        mcq_raw = parsed.get("mcq", [])
        writing_raw = parsed.get("writing_test", [])
        if not isinstance(mcq_raw, list) or not isinstance(writing_raw, list):
            return None

        mcq_items: list[schemas.MCQItem] = []
        for item in mcq_raw:
            if not isinstance(item, dict):
                continue
            q = str(item.get("question", "")).strip()
            opts = item.get("options", [])
            ans = str(item.get("answer", "")).strip()
            if not q or not isinstance(opts, list) or len(opts) < 4:
                continue
            options = [str(o).strip() for o in opts[:4]]
            if ans and ans not in options:
                options[0] = ans
            mcq_items.append(schemas.MCQItem(question=q, options=options, answer=ans or options[0]))

        writing_items: list[schemas.WritingItem] = []
        for item in writing_raw:
            if not isinstance(item, dict):
                continue
            p = str(item.get("prompt", "")).strip()
            max_words = item.get("max_words", 250)
            if not p:
                continue
            try:
                max_words_i = int(max_words)
            except Exception:
                max_words_i = 250
            max_words_i = min(400, max(80, max_words_i))
            writing_items.append(schemas.WritingItem(prompt=p, max_words=max_words_i))

        if not mcq_items:
            return None
        if not writing_items:
            writing_items = [
                schemas.WritingItem(
                    prompt="Explain the topics in your own words with a practical example.",
                    max_words=250,
                )
            ]
        return schemas.StartTestResponse(mcq=mcq_items, writing_test=writing_items)

    def generate_for_topics(self, topics: List[str], student_name: str = "", difficulty: str = "basic") -> schemas.StartTestResponse:
        topics = [t.strip() for t in topics if t and t.strip()]
        if not topics:
            return self._fallback_test(["programming basics"])

        context_lines: list[str] = []
        for t in topics[:5]:
            for _, _, text in self.rag.retrieve(t, k=2):
                if text:
                    context_lines.append(text[:300])
        context = "\n".join(context_lines[:6])

        llm_prompt = (
            "You are an educational assessment generator.\n"
            f"Student name: {student_name or 'Student'}\n"
            f"Difficulty: {difficulty or 'basic'}\n"
            f"Topics: {', '.join(topics)}\n"
            f"Reference context (if useful):\n{context}\n\n"
            "Return ONLY valid JSON with this schema:\n"
            "{\n"
            '  "mcq": [{"question": "...", "options": ["A","B","C","D"], "answer": "one option text"}],\n'
            '  "writing_test": [{"prompt": "...", "max_words": 250}]\n'
            "}\n"
            "Rules: generate exactly 10 MCQs based only on the given topics, each with exactly 4 options, "
            "clear beginner-friendly wording, and one writing prompt covering all topics. "
            "Do not include unrelated or generic off-topic questions."
        )

        try:
            # Bound LLM latency so /start-test does not hang indefinitely.
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(self.llm.generate, llm_prompt)
                raw = future.result(timeout=8)
            parsed = self._extract_json(raw)
            if parsed:
                normalized = self._normalize_llm_result(parsed)
                if normalized:
                    normalized.mcq = self._ensure_ten_mcq(topics, normalized.mcq)
                    return normalized
        except FuturesTimeoutError:
            pass
        except Exception:
            pass

        return self._fallback_test(topics)


generator = QuestionGenerator()

__all__ = ["generator", "QuestionGenerator"]
