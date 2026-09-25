# ==============================================================================
# OmniAgent Embedding Generation Service
# Supports Google Gemini gemini-embedding-001 with Deterministic Fallbacks
# ==============================================================================
import hashlib
import logging
import math
import httpx
from typing import List, Optional
from config import settings

logger = logging.getLogger("OmniAgent.Embeddings")

class EmbeddingService:
    """
    Produces normalized 768-dimensional vector embeddings for semantic search.
    Uses Gemini gemini-embedding-001 (outputDimensionality=768) when API key is present,
    with deterministic hashing-based vectorization fallback for offline testing.
    """
    VECTOR_DIM = 768

    @classmethod
    async def embed(cls, text: str) -> List[float]:
        text = text.strip()
        if not text:
            return [0.0] * cls.VECTOR_DIM

        # 1. Try Google Gemini Embeddings API (gemini-embedding-001)
        if settings.GEMINI_API_KEY:
            for model_name in ["models/gemini-embedding-001", "models/text-embedding-004"]:
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/{model_name}:embedContent?key={settings.GEMINI_API_KEY}"
                    payload = {
                        "model": model_name,
                        "content": {"parts": [{"text": text[:2048]}]},
                        "outputDimensionality": cls.VECTOR_DIM
                    }
                    async with httpx.AsyncClient(timeout=10.0) as client:
                        resp = await client.post(url, json=payload)
                        if resp.status_code == 200:
                            values = resp.json().get("embedding", {}).get("values", [])
                            if len(values) == cls.VECTOR_DIM:
                                return values
                except Exception as e:
                    logger.debug(f"Gemini embedding API call failed for {model_name}: {e}")

        # 2. Deterministic Hash-based Pseudo-Embedding Fallback
        return cls._deterministic_embedding(text)

    @classmethod
    def _deterministic_embedding(cls, text: str) -> List[float]:
        """
        Generates a consistent, normalized 768-dimensional unit vector
        using multi-seed cryptographic hashing of n-grams for offline semantic search.
        """
        vec = [0.0] * cls.VECTOR_DIM
        words = text.lower().split()
        if not words:
            return vec

        for word in words:
            for seed in range(4):
                h = int(hashlib.sha256(f"{seed}:{word}".encode("utf-8")).hexdigest(), 16)
                idx = h % cls.VECTOR_DIM
                val = ((h >> 16) % 1000) / 500.0 - 1.0
                vec[idx] += val

        # Normalize to unit length
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [round(x / norm, 6) for x in vec]
        return vec

    get_embedding = embed

embedding_service = EmbeddingService()
