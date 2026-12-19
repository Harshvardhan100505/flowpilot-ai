import os
from typing import Dict, List, Optional, Tuple

import numpy as np
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.entities import KnowledgeChunk, KnowledgeDocument

logger = get_logger("flowpilot.vector_store")

try:
    import faiss  # type: ignore

    HAS_FAISS = True
except ImportError:
    faiss = None
    HAS_FAISS = False


def get_vector_backend_name() -> str:
    return "faiss-IndexFlatIP" if HAS_FAISS else "numpy-cosine-fallback"


def _persist_faiss_index(owner_id: str, matrix: np.ndarray) -> None:
    if not HAS_FAISS or matrix.size == 0:
        return
    try:
        settings = get_settings()
        os.makedirs(settings.faiss_dir, exist_ok=True)
        index = faiss.IndexFlatIP(matrix.shape[1])
        index.add(matrix)
        path = os.path.join(settings.faiss_dir, f"{owner_id}.index")
        faiss.write_index(index, path)
    except Exception as exc:
        logger.warning("Failed to persist FAISS index to disk", extra={"extra_fields": {"error": str(exc)}})


def search_owner_knowledge(
    db: Session,
    owner_id: str,
    query_vector: List[float],
    query_model: str,
    top_k: int = 5,
) -> Tuple[List[Dict], str]:
    rows = (
        db.query(KnowledgeChunk, KnowledgeDocument.filename)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .filter(KnowledgeChunk.owner_id == owner_id)
        .all()
    )
    if not rows:
        return [], get_vector_backend_name()

    q_vec = np.asarray(query_vector, dtype=np.float32)
    q_norm = float(np.linalg.norm(q_vec))
    if q_norm > 0:
        q_vec /= q_norm
    q_dim = q_vec.shape[0]

    compatible_rows = []
    vectors = []
    for chunk, filename in rows:
        emb = chunk.embedding_json
        if not emb or len(emb) != q_dim:
            continue
        arr = np.asarray(emb, dtype=np.float32)
        norm = float(np.linalg.norm(arr))
        if norm > 0:
            arr /= norm
        compatible_rows.append((chunk, filename))
        vectors.append(arr)

    if not compatible_rows:
        return [], get_vector_backend_name()

    matrix = np.vstack(vectors).astype(np.float32)
    k = min(top_k, len(compatible_rows))

    if HAS_FAISS:
        index = faiss.IndexFlatIP(q_dim)
        index.add(matrix)
        _persist_faiss_index(owner_id, matrix)
        scores, indices = index.search(q_vec.reshape(1, -1), k)
        score_list = scores[0].tolist()
        idx_list = indices[0].tolist()
    else:
        sims = matrix @ q_vec
        idx_arr = np.argsort(-sims)[:k]
        idx_list = idx_arr.tolist()
        score_list = sims[idx_arr].tolist()

    results = []
    for idx, score in zip(idx_list, score_list):
        if idx < 0 or idx >= len(compatible_rows):
            continue
        chunk, filename = compatible_rows[idx]
        results.append(
            {
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "source_document": filename,
                "chunk_index": chunk.chunk_index,
                "content": chunk.content,
                "similarity_score": round(float(score), 4),
                "metadata": {
                    **(chunk.metadata_json or {}),
                    "embedding_model": query_model,
                },
            }
        )
    return results, get_vector_backend_name()


def rebuild_owner_faiss_index(db: Session, owner_id: str) -> None:
    if not HAS_FAISS:
        return
    chunks = (
        db.query(KnowledgeChunk)
        .filter(KnowledgeChunk.owner_id == owner_id)
        .all()
    )
    if not chunks:
        settings = get_settings()
        path = os.path.join(settings.faiss_dir, f"{owner_id}.index")
        if os.path.exists(path):
            os.remove(path)
        return
    # Use the dominant vector dimension
    dims: Dict[int, List[np.ndarray]] = {}
    for ch in chunks:
        if not ch.embedding_json:
            continue
        arr = np.asarray(ch.embedding_json, dtype=np.float32)
        dims.setdefault(arr.shape[0], []).append(arr)
    if not dims:
        return
    dominant_vecs = max(dims.values(), key=len)
    matrix = np.vstack(dominant_vecs).astype(np.float32)
    _persist_faiss_index(owner_id, matrix)
