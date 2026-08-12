# C:\Users\sajja\vscode\health\backend\app\rag\retriever.py
from qdrant_client import QdrantClient
from qdrant_client.models import Prefetch, FusionQuery, Fusion, SparseVector, Filter, FieldCondition, MatchValue
from app.rag.embedding import get_dense_embedding, get_sparse_embedding
from app.config.settings import (
    COLLECTION_NAME,
    QDRANT_URL,
    QDRANT_API_KEY,
    TOP_K,
    SCORE_THRESHOLD,
)
from app.rag.log import logger


class DocumentRetriever:
    """A class to handle hybrid (dense and sparse) retrieval from Qdrant using RRF
    and filter results by a relevance threshold and session ID.
    """

    def __init__(
        self,
        url: str = QDRANT_URL,
        api_key: str = QDRANT_API_KEY,
        collection_name: str = COLLECTION_NAME,
        default_top_k: int = TOP_K,
        default_threshold: float = SCORE_THRESHOLD,
    ):
        self.client = QdrantClient(url=url, api_key=api_key)
        self.collection_name = collection_name
        self.default_top_k = default_top_k
        self.default_threshold = default_threshold
        
        # Automatically ensure session_id payload index exists on startup
        try:
            collections = self.client.get_collections()
            existing = [c.name for c in collections.collections]
            if self.collection_name in existing:
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name="session_id",
                    field_schema="keyword"
                )
        except Exception:
            pass

    def retrieve_context(self, question: str, session_id: str = None, top_k: int = None, threshold: float = None) -> list:
        """Retrieves relevant document chunks from Qdrant using Hybrid Search (RRF)
        filtered by session_id to isolate uploads to their respective chats.
        """
        # Defensive Check: Verify if collection exists before searching
        try:
            collections = self.client.get_collections()
            existing = [c.name for c in collections.collections]
            if self.collection_name not in existing:
                logger.warning(f"Qdrant Collection '{self.collection_name}' does not exist yet. Returning empty context.")
                return []
        except Exception as e:
            logger.error(f"Failed to verify collections: {e}")
            return []

        k = top_k or self.default_top_k
        score_threshold = threshold if threshold is not None else self.default_threshold
        
        logger.info(f"User Query: {question} | Session: {session_id} | RRF Threshold: {score_threshold}")
        dense_embedding = get_dense_embedding(question)
        sparse_emb = get_sparse_embedding(question)

        # Build Qdrant filter to isolate documents by session_id
        session_filter = None
        if session_id:
            session_filter = Filter(
                should=[
                    FieldCondition(key="session_id", match=MatchValue(value=session_id)),
                    FieldCondition(key="session_id", match=MatchValue(value="global"))
                ]
            )

        logger.info("Searching Qdrant using Hybrid Search (RRF)...")
        try:
            search_result = self.client.query_points(
                collection_name=self.collection_name,
                prefetch=[
                    # Sub-query 1: Dense Semantic Search
                    Prefetch(
                        query=dense_embedding,
                        using="dense",
                        limit=k,
                        filter=session_filter # Apply session filter to dense search
                    ),
                    # Sub-query 2: Sparse Keyword Search
                    Prefetch(
                        query=SparseVector(
                            indices=sparse_emb["indices"],
                            values=sparse_emb["values"]
                        ),
                        using="sparse",
                        limit=k,
                        filter=session_filter # Apply session filter to sparse search
                    )
                ],
                # Combine rankings using RRF
                query=FusionQuery(fusion=Fusion.RRF),
                query_filter=session_filter,  # Corrected to query_filter
                limit=k
            )
            results = search_result.points
            logger.info(f"Retrieved {len(results)} hybrid search results from Qdrant.")
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []

        retrieved_docs = []
        filtered_count = 0

        for result in results:
            score = getattr(result, "score", 0.0)

            # Filter out low relevance scores
            if score < score_threshold:
                filtered_count += 1
                continue

            if result.payload:
                payload_metadata = result.payload.get("metadata", {})
                if not isinstance(payload_metadata, dict):
                    payload_metadata = {}

                page = result.payload.get("page") or payload_metadata.get("page") or "Unknown"
                source = result.payload.get("source") or payload_metadata.get("source") or "Unknown"

                retrieved_docs.append({
                    "text": result.payload.get("text", ""),
                    "page": page,
                    "source": source,
                    "score": round(score, 4)
                })

        logger.info(
            f"Results Summary: {len(retrieved_docs)} kept | {filtered_count} filtered out (score < {score_threshold})"
        )
        return retrieved_docs


# ==========================================================
# Compatibility Layer (Adapter) for Module-Level Imports
# ==========================================================
_retriever = DocumentRetriever()
client = _retriever.client
retrieve_context = _retriever.retrieve_context