"""Groq client adapter with real LLM integration support."""
from __future__ import annotations

from typing import Optional
import hashlib
import math
from app.config import settings


class GroqClient:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GROQ_API_KEY
        self.client = None

        # Try to import and initialize Groq client if API key is available.
        if self.api_key:
            try:
                from groq import Groq
                self.client = Groq(api_key=self.api_key)
            except ImportError as exc:
                raise RuntimeError("Groq package is not installed but GROQ_API_KEY is configured.") from exc

    def generate(self, prompt: str, model: str | None = None) -> str:
        """Generate text using Groq API."""
        if not self.api_key or not self.client:
            raise RuntimeError("GROQ_API_KEY is not configured. Set it to enable LLM generation.")

        chosen_model = model or settings.GROQ_MODEL
        try:
            message = self.client.chat.completions.create(
                messages=[
                    {"role": "user", "content": prompt}
                ],
                model=chosen_model,
                max_tokens=1024,
                temperature=0.7,
            )
            return message.choices[0].message.content
        except Exception as exc:
            raise RuntimeError(f"Groq API call failed: {exc}") from exc

    def embed_text(self, text: str, dim: int = 128) -> list[float]:
        """Return a deterministic pseudo-embedding for `text` as a list of floats.

        Uses a sha256 digest to create a repeatable vector and normalizes it.
        This avoids requiring NumPy for basic local development.
        
        In production, this could be replaced with real embedding models.
        """
        h = hashlib.sha256(text.encode("utf-8")).digest()
        # expand bytes into floats
        vals = [float(b) for b in h]
        if len(vals) < dim:
            reps = int(math.ceil(dim / len(vals)))
            vals = (vals * reps)[:dim]
        else:
            vals = vals[:dim]
        # normalize
        norm = math.sqrt(sum(x * x for x in vals))
        if norm == 0:
            return vals
        return [x / norm for x in vals]


__all__ = ["GroqClient"]

