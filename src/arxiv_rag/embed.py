"""Local sentence embeddings (no API key needed)."""
from functools import lru_cache

import numpy as np

from . import config


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.EMBEDDING_MODEL)


def embed_passages(texts: list[str]) -> np.ndarray:
    """L2-normalized, so cosine distance in pgvector equals 1 - dot product."""
    return _model().encode(texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False)
