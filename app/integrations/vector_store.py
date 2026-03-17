"""Vector store wrapper with a pure-Python fallback to avoid heavy binary deps."""
from __future__ import annotations

from typing import List, Optional, Tuple
import math

# Try to import optional high-performance libraries
_HAS_NUMPY = False
_HAS_FAISS = False
try:
    import numpy as _np  # type: ignore
    _HAS_NUMPY = True
except Exception:
    _np = None  # type: ignore

try:
    if _HAS_NUMPY:
        import faiss as _faiss  # type: ignore
        _HAS_FAISS = True
    else:
        _faiss = None
except Exception:
    _faiss = None  # type: ignore


class InMemoryStore:
    def __init__(self, dim: int = 128):
        self.dim = dim
        self.vectors: List[List[float]] = []
        self.ids: List[int] = []

    def add(self, vectors: List[List[float]], ids: List[int]):
        if not vectors:
            return
        for v, i in zip(vectors, ids):
            if len(v) != self.dim:
                raise ValueError("vector dimension mismatch")
            self.vectors.append(v)
            self.ids.append(i)

    def _cosine_sim(self, a: List[float], b: List[float]) -> float:
        # both assumed normalized
        return sum(x * y for x, y in zip(a, b))

    def search(self, query_vector: List[float], k: int = 5) -> Tuple[List[float], List[int]]:
        if not self.vectors:
            return [], []
        sims = [self._cosine_sim(query_vector, v) for v in self.vectors]
        # get top k by similarity
        indexed = list(enumerate(sims))
        indexed.sort(key=lambda x: x[1], reverse=True)
        top = indexed[:k]
        distances = [1.0 - s for _, s in top]
        ids = [self.ids[i] for i, _ in top]
        return distances, ids

    def save(self):
        # no-op for in-memory store
        pass

    def reset(self):
        self.vectors = []
        self.ids = []


if _HAS_FAISS and _HAS_NUMPY:
    class FaissStore:
        def __init__(self, dim: int = 128, index_path: Optional[str] = None):
            self.dim = dim
            self.index_path = index_path or "faiss.index"
            self.index = _faiss.IndexFlatL2(dim)
            self.id_map: List[int] = []
            try:
                if index_path:
                    self.index = _faiss.read_index(self.index_path)
            except Exception:
                self.index = _faiss.IndexFlatL2(dim)

        def add(self, vectors: List[List[float]], ids: List[int]):
            arr = _np.vstack(vectors).astype(_np.float32)
            self.index.add(arr)
            self.id_map.extend(ids)

        def search(self, query_vector: List[float], k: int = 5) -> Tuple[List[float], List[int]]:
            if self.index.ntotal == 0:
                return [], []
            q = _np.array(query_vector, dtype=_np.float32).reshape(1, -1)
            D, I = self.index.search(q, k)
            ids = [self.id_map[i] if i < len(self.id_map) else -1 for i in I[0].tolist()]
            return D[0].tolist(), ids

        def save(self):
            _faiss.write_index(self.index, self.index_path)

        def reset(self):
            self.index = _faiss.IndexFlatL2(self.dim)
            self.id_map = []


class VectorStore:
    """Wrapper that uses Faiss when available, otherwise an in-memory fallback."""
    def __init__(self, dim: int = 128, index_path: Optional[str] = None):
        self.dim = dim
        if _HAS_FAISS and _HAS_NUMPY:
            self._store = FaissStore(dim=dim, index_path=index_path)
        else:
            self._store = InMemoryStore(dim=dim)

    def add(self, vectors: List[List[float]], ids: List[int]):
        self._store.add(vectors, ids)

    def search(self, query_vector: List[float], k: int = 5) -> Tuple[List[float], List[int]]:
        return self._store.search(query_vector, k=k)

    def save(self):
        self._store.save()

    def reset(self):
        self._store.reset()


__all__ = ["VectorStore"]
