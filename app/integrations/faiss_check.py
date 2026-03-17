"""Utility to check availability of NumPy/FAISS and run a small self-test."""
from __future__ import annotations

from app.config import settings


def run_check():
    try:
        import numpy as np  # type: ignore
    except Exception:
        print("NumPy not available. Install numpy to enable FAISS mode.")
        return 1

    try:
        import faiss  # type: ignore
    except Exception:
        print("faiss not available. Install faiss-cpu to enable FAISS mode.")
        return 2

    print("NumPy and FAISS detected. Running simple index test...")
    dim = 16
    xb = np.random.random((10, dim)).astype('float32')
    index = faiss.IndexFlatL2(dim)
    index.add(xb)
    xq = xb[0:1]
    D, I = index.search(xq, 3)
    print("Search distances:", D)
    print("Search ids:", I)
    print("FAISS test successful")
    return 0


if __name__ == '__main__':
    rc = run_check()
    raise SystemExit(rc)
