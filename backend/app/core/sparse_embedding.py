"""
Sparse Embedding for Hybrid Search (BM25-style)
Uses fastembed for lightweight sparse vector generation
"""

from fastembed import SparseTextEmbedding
from qdrant_client.http import models
import logging

logger = logging.getLogger(__name__)

# Sparse model for BM25-style keyword matching
SPARSE_MODEL = "Qdrant/bm25"

try:
    sparse_model = SparseTextEmbedding(model_name=SPARSE_MODEL)
    logger.info(f"Sparse embedding model loaded: {SPARSE_MODEL}")
except Exception as e:
    logger.warning(
        f"Failed to load sparse model: {e}. Hybrid search will use dense-only."
    )
    sparse_model = None


def get_sparse_embedding(text: str) -> models.SparseVector:
    """
    Generate sparse BM25-style embedding for text.
    Returns Qdrant SparseVector format.
    """
    if sparse_model is None or not text or not text.strip():
        return None

    try:
        # fastembed returns generator, get first result
        embeddings = list(sparse_model.embed([text]))
        if embeddings:
            sparse = embeddings[0]
            return models.SparseVector(
                indices=sparse.indices.tolist(), values=sparse.values.tolist()
            )
    except Exception as e:
        logger.error(f"Sparse embedding failed: {e}")

    return None


def get_sparse_embedding_batch(texts: list[str]) -> list[models.SparseVector]:
    """
    Batch sparse embedding for efficiency.
    """
    if sparse_model is None or not texts:
        return [None] * len(texts)

    try:
        embeddings = list(sparse_model.embed(texts))
        return [
            models.SparseVector(indices=e.indices.tolist(), values=e.values.tolist())
            for e in embeddings
        ]
    except Exception as e:
        logger.error(f"Batch sparse embedding failed: {e}")
        return [None] * len(texts)
