"""
Vector Database Client with Hybrid Search Support
Uses Qdrant with both dense (Legal-BERT) and sparse (BM25) vectors
"""

from qdrant_client import QdrantClient
from qdrant_client.http import models
from app.core.config import settings
from app.core.embedding import EMBEDDING_DIM
import uuid
import logging

logger = logging.getLogger(__name__)


class VectorDBClient:
    def __init__(self):
        try:
            self.client = QdrantClient(path=settings.QDRANT_PATH)
            logger.info(f"Qdrant Client initialized at {settings.QDRANT_PATH}")
        except Exception as e:
            logger.error(f"Failed to init Qdrant: {e}")
            raise e

        self.collection_name = "lawrag_documents_v2"  # New collection for 768-dim
        self._ensure_collection()

    def _ensure_collection(self):
        """Create collection with hybrid vector support if not exists."""
        try:
            self.client.get_collection(self.collection_name)
            logger.info(f"Collection {self.collection_name} exists")
        except Exception:
            logger.info(f"Creating hybrid collection {self.collection_name}")
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config={
                    "dense": models.VectorParams(
                        size=EMBEDDING_DIM,  # 768 for legal-bert
                        distance=models.Distance.COSINE,
                    ),
                },
                sparse_vectors_config={
                    "sparse": models.SparseVectorParams(
                        modifier=models.Modifier.IDF  # BM25-style IDF weighting
                    )
                },
            )
            logger.info(
                f"Created collection with dense ({EMBEDDING_DIM}-dim) + sparse vectors"
            )

    def upsert_vectors(
        self,
        doc_id: int,
        chunks: list[str],
        dense_embeddings: list[list[float]],
        sparse_embeddings: list[models.SparseVector] = None,
    ):
        """
        Upsert document chunks with dense and optionally sparse embeddings.
        """
        points = []
        for i, (chunk, dense_vec) in enumerate(zip(chunks, dense_embeddings)):
            point_id = str(uuid.uuid4())

            vectors = {"dense": dense_vec}

            # Add sparse vector if provided
            if sparse_embeddings and i < len(sparse_embeddings):
                vectors["sparse"] = sparse_embeddings[i]

            points.append(
                models.PointStruct(
                    id=point_id,
                    vector=vectors,
                    payload={"doc_id": doc_id, "chunk_index": i, "text": chunk},
                )
            )

        self.client.upsert(collection_name=self.collection_name, points=points)
        logger.info(f"Upserted {len(points)} chunks for doc {doc_id}")

    def hybrid_search(
        self,
        dense_vector: list[float],
        sparse_vector: models.SparseVector = None,
        limit: int = 10,
        score_threshold: float = 0.3,
        doc_filter: models.Filter = None,
    ):
        """
        Perform hybrid search combining dense and sparse vectors.
        Uses Reciprocal Rank Fusion (RRF) for combining results.
        """
        # Dense-only search if no sparse vector
        if sparse_vector is None:
            return self.client.query_points(
                collection_name=self.collection_name,
                query=dense_vector,
                using="dense",
                limit=limit,
                score_threshold=score_threshold,
                query_filter=doc_filter,
                with_payload=True,
            )

        # Hybrid search with prefetch
        return self.client.query_points(
            collection_name=self.collection_name,
            prefetch=[
                models.Prefetch(
                    query=dense_vector,
                    using="dense",
                    limit=limit * 2,
                ),
                models.Prefetch(
                    query=sparse_vector,
                    using="sparse",
                    limit=limit * 2,
                ),
            ],
            query=models.FusionQuery(
                fusion=models.Fusion.RRF
            ),  # Reciprocal Rank Fusion
            limit=limit,
            query_filter=doc_filter,
            with_payload=True,
        )

    def delete_by_doc_id(self, doc_id: int):
        """Delete all chunks for a document."""
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="doc_id", match=models.MatchValue(value=doc_id)
                        )
                    ]
                )
            ),
        )
        logger.info(f"Deleted vectors for doc {doc_id}")


vector_db = VectorDBClient()
