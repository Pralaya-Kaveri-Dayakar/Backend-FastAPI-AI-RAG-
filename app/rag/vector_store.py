# backend/app/rag/vector_store.py
import uuid
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    SparseVectorParams,
    SparseVector
)

from app.config.settings import (
    QDRANT_URL,
    QDRANT_API_KEY,
    COLLECTION_NAME
)

from .embedding import get_dense_embedding, get_sparse_embedding
from .text_splitter import split_documents
from .log import logger


class VectorStoreManager:
    """A class to manage Qdrant collections, index tracking, and vector uploads for hybrid search."""

    def __init__(
        self,
        url: str = QDRANT_URL,
        api_key: str = QDRANT_API_KEY,
        collection_name: str = COLLECTION_NAME,
        timeout: int = 300,
    ):
        self.collection_name = collection_name
        self.client = QdrantClient(url=url, api_key=api_key, timeout=timeout)

    def create_collection(self):
        """Creates the Qdrant collection configured for both dense and sparse vectors."""
        collections = self.client.get_collections()
        existing = [c.name for c in collections.collections]

        if self.collection_name in existing:
            logger.info(f"{self.collection_name} already exists")
            try:
                self.client.create_payload_index(
                    collection_name=self.collection_name,
                    field_name="session_id",
                    field_schema="keyword"
                )
            except Exception as e:
                logger.info(f"Payload index already exists: {e}")
            return

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config={
                "dense": VectorParams(
                    size=384,
                    distance=Distance.COSINE
                )
            },
            sparse_vectors_config={
                "sparse": SparseVectorParams()
            }
        )
        logger.info(f"{self.collection_name} created for Hybrid Search")

        try:
            self.client.create_payload_index(
                collection_name=self.collection_name,
                field_name="session_id",
                field_schema="keyword"
            )
        except Exception as e:
            logger.error(f"Failed to create session_id index: {e}")

    def get_indexed_session_hashes(self) -> set:
        """Fetches unique combinations of session_id:file_hash already indexed in Qdrant."""
        try:
            collections = self.client.get_collections()
            existing = [c.name for c in collections.collections]
            if self.collection_name not in existing:
                return set()

            session_hashes = set()
            offset = None
            while True:
                response, offset = self.client.scroll(
                    collection_name=self.collection_name,
                    limit=100,
                    with_payload=True,
                    with_vectors=False,
                    offset=offset
                )
                for point in response:
                    if point.payload and "file_hash" in point.payload:
                        s_id = point.payload.get("session_id", "global")
                        f_hash = point.payload["file_hash"]
                        session_hashes.add(f"{s_id}:{f_hash}")
                if offset is None:
                    break
            return session_hashes
        except Exception as e:
            logger.error(f"Error fetching indexed hashes: {e}")
            return set()

    def store_vectors(self):
        """Indexes split document chunks and uploads hybrid representations to Qdrant."""
        self.create_collection()

        skip_session_hashes = self.get_indexed_session_hashes()
        if skip_session_hashes:
            logger.info(f"Already indexed session combos count: {len(skip_session_hashes)}")

        # Pass session aware hashes
        chunks = split_documents(skip_session_hashes=skip_session_hashes)

        if not chunks:
            logger.warning("No chunks found")
            return

        logger.info("Generating Embeddings")
        points = []

        for chunk in chunks:
            try:
                dense_embedding = get_dense_embedding(chunk["text"])
                sparse_emb = get_sparse_embedding(chunk["text"])

                points.append(
                    PointStruct(
                        id=str(uuid.uuid4()),
                        vector={
                            "dense": dense_embedding,
                            "sparse": SparseVector(
                                indices=sparse_emb["indices"],
                                values=sparse_emb["values"]
                            )
                        },
                        payload={
                            "text": chunk["text"],
                            "source": chunk["source"],
                            "page": chunk.get("page", "Unknown"),
                            "file_hash": chunk.get("file_hash"),
                            "session_id": chunk.get("session_id", "global")
                        }
                    )
                )

            except Exception as e:
                logger.error(f"Embedding Error: {e}")

        logger.info(f"Generated {len(points)} vectors")

        if not points:
            logger.warning("No vectors generated")
            return

        batch_size = 10
        logger.info("Uploading vectors to Qdrant")

        for i in range(0, len(points), batch_size):
            batch = points[i:i + batch_size]
            try:
                self.client.upsert(
                    collection_name=self.collection_name,
                    points=batch,
                    wait=True
                )
                logger.info(f"Uploaded Batch {i // batch_size + 1}")
            except Exception as e:
                logger.error(f"Batch Upload Error: {e}")

        logger.info("Vector Storage Completed")


# ==========================================================
# Compatibility Layer (Adapter) for Module-Level Imports
# ==========================================================
_manager = VectorStoreManager()
client = _manager.client
create_collection = _manager.create_collection
get_indexed_session_hashes = _manager.get_indexed_session_hashes
store_vectors = _manager.store_vectors