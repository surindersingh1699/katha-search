# Step 7: FastAPI Backend

## Overview

REST API for searching katha and streaming audio.

## Endpoints

### Search Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/search/gurbani` | GET | Search by Gurbani tuk |
| `/api/search/katha` | GET | Semantic search in explanations |
| `/api/chunk/{id}` | GET | Get chunk details |
| `/api/audio/{id}` | GET | Redirect to audio URL |

### Request/Response Examples

#### Search by Gurbani

```bash
GET /api/search/gurbani?query=ਸਤਿ+ਨਾਮੁ&limit=10
```

```json
{
  "results": [
    {
      "chunk_id": "vol1_chunk_001",
      "gurbani_tuk": "ਸਤਿ ਨਾਮੁ ਕਰਤਾ ਪੁਰਖੁ",
      "gurbani_source": "SGGS:1",
      "katha_preview": "ਸਤਿ ਨਾਮੁ ਦਾ ਅਰਥ ਹੈ...",
      "audio_url": "https://r2.example.com/chunk_001.mp3",
      "start_timestamp": 45.2,
      "end_timestamp": 180.5,
      "relevance_score": 0.95
    }
  ]
}
```

#### Semantic Search

```bash
GET /api/search/katha?query=meaning+of+life&limit=5
```

## Implementation

### File: `src/api/main.py`

```python
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Katha Search API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/search/gurbani")
async def search_gurbani(
    query: str = Query(...),
    limit: int = Query(10, ge=1, le=50)
):
    ...

@app.get("/api/search/katha")
async def search_katha(
    query: str = Query(...),
    limit: int = Query(10, ge=1, le=50)
):
    ...
```

## Running the Server

```bash
# Development
uvicorn src.api.main:app --reload --port 8000

# Production
uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

## API Documentation

FastAPI auto-generates docs:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
