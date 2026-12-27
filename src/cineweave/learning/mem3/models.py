"""Hai model có sẵn dùng trong memory: embedder và reranker. Chạy CPU.

- Embedder: intfloat/multilingual-e5-small (384 chiều, hiểu cả tiếng Việt lẫn tiếng Anh).
  e5 cần tiền tố: "query: " cho câu hỏi, "passage: " cho mục trong memory.
- Reranker: BAAI/bge-reranker-base (cross-encoder, đọc cặp câu hỏi + mục và cho điểm liên quan).

Vector của các mục được lưu đệm theo mã băm nội dung trong memory/index/emb_cache.npz.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np

EMBEDDER = "intfloat/multilingual-e5-small"
RERANKER = "BAAI/bge-reranker-base"

_emb = None
_rr = None


def embedder():
    global _emb
    if _emb is None:
        from sentence_transformers import SentenceTransformer
        _emb = SentenceTransformer(EMBEDDER, device="cpu")
    return _emb


def reranker():
    global _rr
    if _rr is None:
        from sentence_transformers import CrossEncoder
        _rr = CrossEncoder(RERANKER, device="cpu", max_length=384)
    return _rr


def _key(text: str) -> str:
    return hashlib.sha1((EMBEDDER + "\n" + text).encode()).hexdigest()


def embed_passages(texts: list[str], cache_path: Path | None = None) -> np.ndarray:
    """Vector đã chuẩn hoá của các mục. Mục nào đã có trong đệm thì không tính lại."""
    cache: dict[str, np.ndarray] = {}
    if cache_path and cache_path.exists():
        z = np.load(cache_path)
        cache = {k: z[k] for k in z.files}
    keys = [_key(t) for t in texts]
    todo = [i for i, k in enumerate(keys) if k not in cache]
    if todo:
        vecs = embedder().encode(["passage: " + texts[i] for i in todo], normalize_embeddings=True,
                                 batch_size=32, show_progress_bar=False)
        for i, v in zip(todo, vecs):
            cache[keys[i]] = v.astype(np.float32)
        if cache_path:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(cache_path, **cache)
    return np.stack([cache[k] for k in keys]) if keys else np.zeros((0, 384), np.float32)


def embed_query(q: str) -> np.ndarray:
    return embedder().encode(["query: " + q], normalize_embeddings=True)[0].astype(np.float32)


def rerank(query: str, texts: list[str]) -> np.ndarray:
    if not texts:
        return np.zeros(0, np.float32)
    return np.asarray(reranker().predict([(query, t) for t in texts], batch_size=16, show_progress_bar=False))
