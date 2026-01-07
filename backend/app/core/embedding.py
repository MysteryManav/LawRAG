"""
Legal-Domain Embedding Model
Uses nlpaueb/legal-bert-base-uncased for legal text embeddings (768-dim)
"""

from sentence_transformers import SentenceTransformer
import logging

logger = logging.getLogger(__name__)

# Legal-BERT: Trained on legal corpora (EU legislation, US court cases, contracts)
# 768-dimensional embeddings optimized for legal text similarity
MODEL_NAME = "nlpaueb/legal-bert-base-uncased"
EMBEDDING_DIM = 768

# Load model globally (downloads ~400MB on first run)
logger.info(f"Loading embedding model: {MODEL_NAME}")
model = SentenceTransformer(MODEL_NAME)
logger.info(f"Embedding model loaded. Dimension: {EMBEDDING_DIM}")


def get_embedding(text: str) -> list[float]:
    """
    Generate embedding for text using Legal-BERT.
    Returns 768-dimensional vector.
    """
    if not text or not text.strip():
        return [0.0] * EMBEDDING_DIM

    # Truncate very long texts (model max is 512 tokens)
    # SentenceTransformer handles this internally but we log it
    if len(text) > 10000:
        logger.warning(f"Text truncated from {len(text)} chars for embedding")

    return model.encode(text, show_progress_bar=False).tolist()


def get_embedding_batch(texts: list[str]) -> list[list[float]]:
    """
    Batch embedding for efficiency.
    """
    if not texts:
        return []

    return model.encode(texts, show_progress_bar=False).tolist()
