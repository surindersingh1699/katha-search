"""FastAPI application for Katha Search API."""

from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from src.database.pinecone_db import KathaVectorDB, SearchResult
from src.storage.r2_client import R2AudioStorage


# Global instances (initialized on startup)
vector_db: Optional[KathaVectorDB] = None
audio_storage: Optional[R2AudioStorage] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup."""
    global vector_db, audio_storage

    print("Initializing services...")

    try:
        vector_db = KathaVectorDB()
        print("✓ Pinecone connected")
    except Exception as e:
        print(f"⚠ Pinecone not available: {e}")

    try:
        audio_storage = R2AudioStorage()
        print("✓ R2 connected")
    except Exception as e:
        print(f"⚠ R2 not available: {e}")

    yield

    # Cleanup (if needed)
    print("Shutting down...")


app = FastAPI(
    title="Katha Search API",
    description="Search through Punjabi Katha audio by Gurbani reference or semantic content",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Response Models
class SearchResultResponse(BaseModel):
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


class SearchResponse(BaseModel):
    query: str
    total_results: int
    results: list[SearchResultResponse]


class StatsResponse(BaseModel):
    total_vectors: int
    namespaces: dict[str, int]


class HealthResponse(BaseModel):
    status: str
    services: dict[str, bool]


# Routes
@app.get("/", include_in_schema=False)
async def root():
    """Redirect to API docs."""
    return RedirectResponse(url="/docs")


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Check service health."""
    return HealthResponse(
        status="ok",
        services={
            "pinecone": vector_db is not None,
            "r2": audio_storage is not None
        }
    )


@app.get("/api/search/gurbani", response_model=SearchResponse, tags=["Search"])
async def search_by_gurbani(
    query: str = Query(..., description="Gurbani tuk or partial text to search"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results")
):
    """Search for katha by Gurbani reference.

    Returns chunks where the Gurbani matches the query.
    """
    if not vector_db:
        raise HTTPException(status_code=503, detail="Search service unavailable")

    results = vector_db.search_gurbani(query, limit)

    return SearchResponse(
        query=query,
        total_results=len(results),
        results=[_to_response(r) for r in results]
    )


@app.get("/api/search/katha", response_model=SearchResponse, tags=["Search"])
async def search_katha_content(
    query: str = Query(..., description="Search query (any language)"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results")
):
    """Semantic search through katha explanations.

    Finds katha sections that are semantically similar to the query.
    """
    if not vector_db:
        raise HTTPException(status_code=503, detail="Search service unavailable")

    results = vector_db.search_katha(query, limit)

    return SearchResponse(
        query=query,
        total_results=len(results),
        results=[_to_response(r) for r in results]
    )


@app.get("/api/search/combined", response_model=SearchResponse, tags=["Search"])
async def search_combined(
    query: str = Query(..., description="Search query"),
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results")
):
    """Search both Gurbani and Katha content.

    Combines results from both search modes, deduplicated and ranked.
    """
    if not vector_db:
        raise HTTPException(status_code=503, detail="Search service unavailable")

    results = vector_db.search_combined(query, limit)

    return SearchResponse(
        query=query,
        total_results=len(results),
        results=[_to_response(r) for r in results]
    )


@app.get("/api/audio/{chunk_id}", tags=["Audio"])
async def get_audio_url(
    chunk_id: str,
    expires_in: int = Query(3600, ge=60, le=86400, description="URL validity in seconds")
):
    """Get a signed URL for audio playback.

    The URL can be used directly in an audio player.
    """
    if not audio_storage:
        raise HTTPException(status_code=503, detail="Audio service unavailable")

    # In a real implementation, we'd look up the chunk's audio file
    # For now, return a placeholder response
    return {
        "chunk_id": chunk_id,
        "message": "Audio URL generation requires chunk metadata lookup",
        "expires_in": expires_in
    }


@app.get("/api/stats", response_model=StatsResponse, tags=["Admin"])
async def get_stats():
    """Get index statistics."""
    if not vector_db:
        raise HTTPException(status_code=503, detail="Search service unavailable")

    stats = vector_db.get_stats()

    return StatsResponse(
        total_vectors=stats["total_vectors"],
        namespaces=stats["namespaces"]
    )


def _to_response(result: SearchResult) -> SearchResultResponse:
    """Convert SearchResult to response model."""
    return SearchResultResponse(
        chunk_id=result.chunk_id,
        gurbani_tuk=result.gurbani_tuk,
        gurbani_gurmukhi=result.gurbani_gurmukhi,
        gurbani_source=result.gurbani_source,
        katha_preview=result.katha_preview,
        audio_file=result.audio_file,
        start_timestamp=result.start_timestamp,
        end_timestamp=result.end_timestamp,
        relevance_score=result.relevance_score,
        audio_url=result.audio_url
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
