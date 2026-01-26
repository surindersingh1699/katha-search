# Step 5: Vector Database (Pinecone)

## Overview

Store and search chunks using vector embeddings in Pinecone.

## Why Pinecone?

| Feature | Pinecone | ChromaDB |
|---------|----------|----------|
| Hosting | Managed cloud | Self-hosted |
| Free Tier | 100K vectors | Unlimited (local) |
| Scaling | Automatic | Manual |
| Maintenance | Zero | Required |

For production deployment, Pinecone's managed service is easier.

## Embedding Model

**Model**: `paraphrase-multilingual-mpnet-base-v2`
- Dimensions: 768
- Languages: 50+ including Punjabi (via Hindi/Urdu similarity)
- Runs locally (free)

## Pinecone Setup

### Index Configuration

```python
index_name = "katha-search"
dimension = 768
metric = "cosine"
```

### Namespaces

- `gurbani` - For searching by Gurbani reference
- `katha` - For semantic search through explanations

## Implementation

### File: `src/database/pinecone_db.py`

### Key Classes

```python
class KathaVectorDB:
    def __init__(api_key: str, index_name: str)
    def upsert_chunk(chunk: KathaChunk, namespace: str)
    def search_gurbani(query: str, limit: int) -> list[SearchResult]
    def search_katha(query: str, limit: int) -> list[SearchResult]
```

## Configuration

```env
# .env
PINECONE_API_KEY=your_pinecone_api_key_here
PINECONE_INDEX_NAME=katha-search
```

## Usage

```python
from src.database.pinecone_db import KathaVectorDB

db = KathaVectorDB()

# Index a chunk
db.upsert_chunk(chunk, namespace="gurbani")

# Search
results = db.search_gurbani("ਸਤਿ ਨਾਮੁ", limit=5)
```

## Metadata Stored

Each vector includes metadata for retrieval:
- `gurbani_tuk` - Verse text
- `gurbani_source` - SGGS reference
- `audio_file` - Source audio filename
- `start_time` / `end_time` - Timestamps
- `audio_url` - R2 URL for playback
