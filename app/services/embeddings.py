"""Embeddings provider abstraction and simple dev implementation."""
from __future__ import annotations

from typing import List
from app.integrations.groq_client import GroqClient


class EmbeddingsProvider:
    def __init__(self, dim: int = 128):
        self.dim = dim
        self.client = GroqClient()

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of texts and return a list-of-list float vectors."""
        vectors = [self.client.embed_text(t, dim=self.dim) for t in texts]
        return vectors


def normalize_vector(vec: List[float]) -> List[float]:
    import math

    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0:
        return vec
    return [x / norm for x in vec]


__all__ = ["EmbeddingsProvider", "normalize_vector"]
