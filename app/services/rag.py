"""RAG utilities: simple document store, chunking, indexing and retrieval."""
from __future__ import annotations

from typing import List, Tuple, Dict
import math
from app.services.embeddings import EmbeddingsProvider, normalize_vector
from app.integrations.vector_store import VectorStore


class SimpleDocStore:
    """In-memory document store for dev: holds docs and metadata."""
    def __init__(self):
        self.docs: List[Dict] = []

    def add_doc(self, doc_id: int, text: str, metadata: dict | None = None):
        self.docs.append({"id": doc_id, "text": text, "meta": metadata or {}})

    def get_texts(self) -> List[str]:
        return [d["text"] for d in self.docs]


def chunk_text(text: str, max_tokens: int = 200) -> List[str]:
    # very simple whitespace-based chunking for scaffold purposes
    words = text.split()
    if len(words) <= max_tokens:
        return [text]
    chunks = []
    for i in range(0, len(words), max_tokens):
        chunks.append(" ".join(words[i : i + max_tokens]))
    return chunks


class RAGEngine:
    def __init__(self, dim: int = 128, index_path: str | None = None):
        self.emb = EmbeddingsProvider(dim=dim)
        self.store = VectorStore(dim=dim, index_path=index_path)
        self.doc_store = SimpleDocStore()
        self._next_id = 0

    def ingest_documents(self, texts: List[str]):
        """Chunk and index texts into FAISS. Assigns integer ids."""
        vectors = []
        ids = []
        for t in texts:
            chks = chunk_text(t, max_tokens=200)
            for c in chks:
                vec = self.emb.embed_texts([c])[0]
                vec = normalize_vector(vec)
                vectors.append(vec)
                ids.append(self._next_id)
                self.doc_store.add_doc(self._next_id, c)
                self._next_id += 1
        if vectors:
            # vectors is a list of list floats
            self.store.add(vectors, ids)
            self.store.save()

    def retrieve(self, query: str, k: int = 5) -> List[Tuple[int, float, str]]:
        """Return top-k (doc_id, distance, text) for a query."""
        qv = self.emb.embed_texts([query])[0]
        qv = normalize_vector(qv)
        D, ids = self.store.search(qv, k=k)
        results = []
        for dist, did in zip(D, ids):
            if did == -1:
                continue
            # find text in doc_store
            text = next((d["text"] for d in self.doc_store.docs if d["id"] == did), "")
            results.append((did, float(dist), text))
        return results


__all__ = ["RAGEngine", "chunk_text"]
