"""Pinecone vector database for semantic search."""

from typing import Optional
from dataclasses import dataclass

from pinecone import Pinecone, ServerlessSpec
from sentence_transformers import SentenceTransformer

from src.config import (
    PINECONE_API_KEY,
    PINECONE_INDEX_NAME,
    EMBEDDING_DIMENSION
)
from src.processing.chunker import KathaChunk


@dataclass
class SearchResult:
    """Result from a vector search."""
    chunk_id: str
    gurbani_tuk: str
    gurbani_gurmukhi: str
    gurbani_source: str
    katha_preview: str
    audio_file: str
    start_timestamp: float
    end_timestamp: float
    relevance_score: float
    audio_url: Optional[str] = None


class KathaVectorDB:
    """Vector database for Katha search using Pinecone."""

    GURBANI_NAMESPACE = "gurbani"
    KATHA_NAMESPACE = "katha"

    def __init__(
        self,
        api_key: Optional[str] = None,
        index_name: Optional[str] = None
    ):
        self.api_key = api_key or PINECONE_API_KEY
        self.index_name = index_name or PINECONE_INDEX_NAME

        if not self.api_key:
            raise ValueError("PINECONE_API_KEY not set. Please set it in .env file.")

        # Initialize Pinecone
        self.pc = Pinecone(api_key=self.api_key)

        # Initialize embedding model
        self.embedding_model = SentenceTransformer(
            "paraphrase-multilingual-mpnet-base-v2"
        )

        # Get or create index
        self._init_index()

    def _init_index(self):
        """Initialize or connect to Pinecone index."""
        existing_indexes = [idx.name for idx in self.pc.list_indexes()]

        if self.index_name not in existing_indexes:
            print(f"Creating Pinecone index: {self.index_name}")
            self.pc.create_index(
                name=self.index_name,
                dimension=EMBEDDING_DIMENSION,
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region="us-east-1"
                )
            )

        self.index = self.pc.Index(self.index_name)
        print(f"Connected to Pinecone index: {self.index_name}")

    def _get_embedding(self, text: str) -> list[float]:
        """Generate embedding for text."""
        return self.embedding_model.encode(text).tolist()

    def upsert_chunk(self, chunk: KathaChunk, audio_url: Optional[str] = None):
        """Index a katha chunk in both namespaces.

        Args:
            chunk: The KathaChunk to index.
            audio_url: Optional URL to the audio file in R2.
        """
        # Prepare metadata (same for both namespaces)
        metadata = {
            "gurbani_tuk": chunk.gurbani_tuk[:500],  # Pinecone metadata limit
            "gurbani_gurmukhi": chunk.gurbani_gurmukhi[:500],
            "gurbani_source": chunk.gurbani_source,
            "katha_preview": chunk.katha_text[:500],
            "audio_file": chunk.audio_file,
            "start_timestamp": chunk.start_timestamp,
            "end_timestamp": chunk.end_timestamp,
            "confidence": chunk.confidence,
            "audio_url": audio_url or ""
        }

        # Index Gurbani (for searching by verse)
        gurbani_embedding = self._get_embedding(chunk.gurbani_tuk)
        self.index.upsert(
            vectors=[{
                "id": f"gurbani_{chunk.id}",
                "values": gurbani_embedding,
                "metadata": metadata
            }],
            namespace=self.GURBANI_NAMESPACE
        )

        # Index Katha (for semantic search)
        if chunk.katha_text.strip():
            katha_embedding = self._get_embedding(chunk.katha_text)
            self.index.upsert(
                vectors=[{
                    "id": f"katha_{chunk.id}",
                    "values": katha_embedding,
                    "metadata": metadata
                }],
                namespace=self.KATHA_NAMESPACE
            )

    def upsert_chunks(
        self,
        chunks: list[KathaChunk],
        audio_urls: Optional[dict[str, str]] = None
    ):
        """Index multiple chunks.

        Args:
            chunks: List of KathaChunk objects.
            audio_urls: Optional dict mapping audio_file to URL.
        """
        audio_urls = audio_urls or {}

        for chunk in chunks:
            url = audio_urls.get(chunk.audio_file)
            self.upsert_chunk(chunk, audio_url=url)

        print(f"Indexed {len(chunks)} chunks")

    def search_gurbani(
        self,
        query: str,
        limit: int = 10
    ) -> list[SearchResult]:
        """Search for katha by Gurbani reference.

        Args:
            query: Gurbani tuk or partial text.
            limit: Maximum number of results.

        Returns:
            List of SearchResult objects.
        """
        query_embedding = self._get_embedding(query)

        results = self.index.query(
            vector=query_embedding,
            top_k=limit,
            include_metadata=True,
            namespace=self.GURBANI_NAMESPACE
        )

        return self._parse_results(results)

    def search_katha(
        self,
        query: str,
        limit: int = 10
    ) -> list[SearchResult]:
        """Semantic search through katha explanations.

        Args:
            query: Search query (can be in any language).
            limit: Maximum number of results.

        Returns:
            List of SearchResult objects.
        """
        query_embedding = self._get_embedding(query)

        results = self.index.query(
            vector=query_embedding,
            top_k=limit,
            include_metadata=True,
            namespace=self.KATHA_NAMESPACE
        )

        return self._parse_results(results)

    def search_combined(
        self,
        query: str,
        limit: int = 10
    ) -> list[SearchResult]:
        """Search both Gurbani and Katha namespaces.

        Args:
            query: Search query.
            limit: Maximum results per namespace.

        Returns:
            Combined and deduplicated results, sorted by relevance.
        """
        gurbani_results = self.search_gurbani(query, limit)
        katha_results = self.search_katha(query, limit)

        # Combine and deduplicate by chunk_id
        seen_ids = set()
        combined = []

        for result in sorted(
            gurbani_results + katha_results,
            key=lambda x: x.relevance_score,
            reverse=True
        ):
            if result.chunk_id not in seen_ids:
                seen_ids.add(result.chunk_id)
                combined.append(result)

        return combined[:limit]

    def _parse_results(self, pinecone_results) -> list[SearchResult]:
        """Parse Pinecone results into SearchResult objects."""
        results = []

        for match in pinecone_results.matches:
            metadata = match.metadata or {}

            # Extract chunk_id from vector id (remove namespace prefix)
            chunk_id = match.id.split("_", 1)[1] if "_" in match.id else match.id

            results.append(SearchResult(
                chunk_id=chunk_id,
                gurbani_tuk=metadata.get("gurbani_tuk", ""),
                gurbani_gurmukhi=metadata.get("gurbani_gurmukhi", ""),
                gurbani_source=metadata.get("gurbani_source", ""),
                katha_preview=metadata.get("katha_preview", ""),
                audio_file=metadata.get("audio_file", ""),
                start_timestamp=metadata.get("start_timestamp", 0.0),
                end_timestamp=metadata.get("end_timestamp", 0.0),
                relevance_score=match.score,
                audio_url=metadata.get("audio_url")
            ))

        return results

    def delete_chunk(self, chunk_id: str):
        """Delete a chunk from both namespaces."""
        self.index.delete(
            ids=[f"gurbani_{chunk_id}"],
            namespace=self.GURBANI_NAMESPACE
        )
        self.index.delete(
            ids=[f"katha_{chunk_id}"],
            namespace=self.KATHA_NAMESPACE
        )

    def get_stats(self) -> dict:
        """Get index statistics."""
        stats = self.index.describe_index_stats()
        return {
            "total_vectors": stats.total_vector_count,
            "namespaces": {
                ns: data.vector_count
                for ns, data in stats.namespaces.items()
            }
        }


if __name__ == "__main__":
    # Test the database
    db = KathaVectorDB()

    print("\nIndex Stats:")
    print(db.get_stats())

    # Test search (if data exists)
    print("\nTesting search...")
    results = db.search_gurbani("ਸਤਿ ਨਾਮੁ", limit=3)

    if results:
        print(f"Found {len(results)} results:")
        for r in results:
            print(f"  - {r.gurbani_tuk[:50]}... (score: {r.relevance_score:.3f})")
    else:
        print("No results found (index may be empty)")
