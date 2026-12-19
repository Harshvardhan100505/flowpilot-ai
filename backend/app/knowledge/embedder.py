import hashlib
import math
import re
from typing import List, Optional, Tuple

import httpx
import numpy as np

from app.core.config import get_settings
from app.core.exceptions import ServiceUnavailableError
from app.core.logging import get_logger

logger = get_logger("flowpilot.embedder")

LOCAL_EMBEDDING_DIM = 384
TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9]{2,}")


def _local_hash_embedding(text: str, dim: int = LOCAL_EMBEDDING_DIM) -> List[float]:
    """Deterministic L2-normalized local hashing vectorizer for offline/dev semantic search."""
    vec = np.zeros(dim, dtype=np.float32)
    tokens = TOKEN_PATTERN.findall(text.lower())
    if not tokens:
        return vec.tolist()

    # Unigrams + bigrams for better phrase matching
    features = list(tokens)
    features.extend(f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1))

    counts = {}
    for feat in features:
        counts[feat] = counts.get(feat, 0) + 1

    for feat, count in counts.items():
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        weight = 1.0 + math.log(count)
        vec[idx] += sign * weight

    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec /= norm
    return vec.tolist()


async def generate_embeddings(
    texts: List[str],
    api_key_override: Optional[str] = None,
) -> Tuple[List[List[float]], str]:
    settings = get_settings()
    if not texts:
        return [], "none"

    api_key = (api_key_override or settings.OPENAI_API_KEY or "").strip()
    if api_key:
        url = f"{settings.OPENAI_BASE_URL.rstrip('/')}/embeddings"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {"model": settings.OPENAI_EMBEDDING_MODEL, "input": texts}
        try:
            async with httpx.AsyncClient(timeout=settings.OPENAI_TIMEOUT_SECONDS) as client:
                resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code >= 400:
                raise ServiceUnavailableError(
                    f"OpenAI embeddings API failed with status {resp.status_code}.",
                )
            data = resp.json()
            ordered = sorted(data.get("data", []), key=lambda item: item["index"])
            vectors = []
            for item in ordered:
                arr = np.asarray(item["embedding"], dtype=np.float32)
                norm = float(np.linalg.norm(arr))
                if norm > 0:
                    arr /= norm
                vectors.append(arr.tolist())
            return vectors, settings.OPENAI_EMBEDDING_MODEL
        except ServiceUnavailableError:
            raise
        except Exception as exc:
            logger.warning(
                "OpenAI embedding request failed",
                extra={"extra_fields": {"error": str(exc)}},
            )
            if not settings.ALLOW_LOCAL_EMBEDDING_FALLBACK:
                raise ServiceUnavailableError(f"Embedding provider unavailable: {exc}") from exc

    if not settings.ALLOW_LOCAL_EMBEDDING_FALLBACK:
        raise ServiceUnavailableError(
            "OPENAI_API_KEY is not configured and local embedding fallback is disabled."
        )

    vectors = [_local_hash_embedding(text) for text in texts]
    return vectors, "local-hash-tfidf-v1"


def generate_embeddings_sync(texts: List[str], api_key_override: Optional[str] = None) -> Tuple[List[List[float]], str]:
    settings = get_settings()
    if not texts:
        return [], "none"

    api_key = (api_key_override or settings.OPENAI_API_KEY or "").strip()
    if api_key:
        url = f"{settings.OPENAI_BASE_URL.rstrip('/')}/embeddings"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {"model": settings.OPENAI_EMBEDDING_MODEL, "input": texts}
        try:
            with httpx.Client(timeout=settings.OPENAI_TIMEOUT_SECONDS) as client:
                resp = client.post(url, headers=headers, json=payload)
            if resp.status_code < 400:
                data = resp.json()
                ordered = sorted(data.get("data", []), key=lambda item: item["index"])
                vectors = []
                for item in ordered:
                    arr = np.asarray(item["embedding"], dtype=np.float32)
                    norm = float(np.linalg.norm(arr))
                    if norm > 0:
                        arr /= norm
                    vectors.append(arr.tolist())
                return vectors, settings.OPENAI_EMBEDDING_MODEL
        except Exception as exc:
            logger.warning("Sync OpenAI embedding request failed", extra={"extra_fields": {"error": str(exc)}})
            if not settings.ALLOW_LOCAL_EMBEDDING_FALLBACK:
                raise ServiceUnavailableError(f"Embedding provider unavailable: {exc}") from exc

    if not settings.ALLOW_LOCAL_EMBEDDING_FALLBACK:
        raise ServiceUnavailableError(
            "OPENAI_API_KEY is not configured and local embedding fallback is disabled."
        )

    return [_local_hash_embedding(text) for text in texts], "local-hash-tfidf-v1"
