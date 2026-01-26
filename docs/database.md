# Database Documentation

## Overview

Katha-Search uses Pinecone as its vector database for storing and querying semantic embeddings. This enables similarity-based search across transcribed Katha content.

## Database Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         VECTOR DATABASE ARCHITECTURE                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                          PINECONE INDEX                              │   │
│  │                        (katha-search)                                │   │
│  ├─────────────────────────────────────────────────────────────────────┤   │
│  │                                                                       │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │   │
│  │  │   Vector    │  │   Vector    │  │   Vector    │  │   Vector    │ │   │
│  │  │     1       │  │     2       │  │     3       │  │    ...      │ │   │
│  │  │  (768 dim)  │  │  (768 dim)  │  │  (768 dim)  │  │  (768 dim)  │ │   │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘ │   │
│  │         │                │                │                │        │   │
│  │         ▼                ▼                ▼                ▼        │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │   │
│  │  │  Metadata   │  │  Metadata   │  │  Metadata   │  │  Metadata   │ │   │
│  │  │  - audio    │  │  - audio    │  │  - audio    │  │  - audio    │ │   │
│  │  │  - time     │  │  - time     │  │  - time     │  │  - time     │ │   │
│  │  │  - gurbani  │  │  - gurbani  │  │  - gurbani  │  │  - gurbani  │ │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │   │
│  │                                                                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Pinecone Configuration

### Environment Variables

```bash
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=katha-search
```

### Index Configuration

| Parameter | Value | Description |
|-----------|-------|-------------|
| Dimension | 768 | Vector size (paraphrase-multilingual-mpnet-base-v2) |
| Metric | cosine | Similarity metric |
| Pods | 1 | Number of pods (scale as needed) |
| Pod Type | p1.x1 | Pod specification |

### Index Creation

```python
from pinecone import Pinecone, ServerlessSpec

pc = Pinecone(api_key=PINECONE_API_KEY)

# Create index (one-time setup)
pc.create_index(
    name="katha-search",
    dimension=768,
    metric="cosine",
    spec=ServerlessSpec(
        cloud="aws",
        region="us-east-1"
    )
)
```

---

## Vector Schema

### Vector Structure

Each vector in the database represents a chunk of transcribed audio content.

```python
{
    "id": "audio_filename_chunk_001",
    "values": [0.123, -0.456, ...],  # 768-dimensional embedding
    "metadata": {
        # Source Information
        "audio_file": "Ang_001_to_010.mp3",
        "volume": "SGGS_Larivaar_Katha",
        "speaker": "Sant Gurbachan Singh",

        # Temporal Information
        "timestamp_start": 30.5,
        "timestamp_end": 60.0,
        "duration": 29.5,

        # Content
        "text": "Chunk text content...",
        "language": "pa",

        # Gurbani Detection
        "has_gurbani": true,
        "gurbani_ref": "SGGS:1",
        "gurbani_gurmukhi": "ੴ ਸਤਿ ਨਾਮੁ...",
        "gurbani_confidence": 0.95,

        # Indexing Metadata
        "chunk_index": 1,
        "total_chunks": 45,
        "indexed_at": "2024-01-15T10:30:00Z"
    }
}
```

### Metadata Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| audio_file | string | Yes | Source audio filename |
| volume | string | Yes | Katha series name |
| speaker | string | No | Speaker/narrator name |
| timestamp_start | float | Yes | Start time in seconds |
| timestamp_end | float | Yes | End time in seconds |
| duration | float | Yes | Chunk duration |
| text | string | Yes | Chunk text content |
| language | string | Yes | Language code (pa/hi/en) |
| has_gurbani | boolean | Yes | Contains Gurbani reference |
| gurbani_ref | string | No | Gurbani source (e.g., SGGS:123) |
| gurbani_gurmukhi | string | No | Gurmukhi text |
| gurbani_confidence | float | No | Detection confidence |
| chunk_index | integer | Yes | Position in audio |
| total_chunks | integer | Yes | Total chunks in audio |
| indexed_at | string | Yes | ISO timestamp |

---

## Embedding Model

### Model Selection

**Model:** `paraphrase-multilingual-mpnet-base-v2`

**Rationale:**
- Multilingual support (100+ languages including Punjabi)
- Strong semantic understanding
- 768-dimensional output (good quality/performance balance)
- Optimized for paraphrase and similarity tasks

### Embedding Generation

```python
from sentence_transformers import SentenceTransformer

# Initialize model
model = SentenceTransformer('paraphrase-multilingual-mpnet-base-v2')

# Generate embeddings
texts = ["ਵਾਹਿਗੁਰੂ ਜੀ ਕਾ ਖਾਲਸਾ", "Waheguru Ji Ka Khalsa"]
embeddings = model.encode(texts)

print(embeddings.shape)  # (2, 768)
```

### Batch Processing

```python
# Process in batches for efficiency
batch_size = 32
all_embeddings = []

for i in range(0, len(chunks), batch_size):
    batch = chunks[i:i + batch_size]
    batch_embeddings = model.encode(batch)
    all_embeddings.extend(batch_embeddings)
```

---

## Database Operations

### Initialize Client

```python
from pinecone import Pinecone
from src.config import PINECONE_API_KEY, PINECONE_INDEX_NAME

pc = Pinecone(api_key=PINECONE_API_KEY)
index = pc.Index(PINECONE_INDEX_NAME)
```

### Upsert Vectors

```python
def upsert_chunks(chunks, embeddings, audio_metadata):
    """Upsert chunk vectors to Pinecone."""
    vectors = []

    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        vector = {
            "id": f"{audio_metadata['filename']}_chunk_{i:04d}",
            "values": embedding.tolist(),
            "metadata": {
                "audio_file": audio_metadata['filename'],
                "volume": audio_metadata['volume'],
                "timestamp_start": chunk['start'],
                "timestamp_end": chunk['end'],
                "text": chunk['text'],
                "language": audio_metadata['language'],
                "has_gurbani": chunk.get('has_gurbani', False),
                "gurbani_ref": chunk.get('gurbani_ref'),
                "chunk_index": i,
                "total_chunks": len(chunks),
                "indexed_at": datetime.utcnow().isoformat()
            }
        }
        vectors.append(vector)

    # Batch upsert (max 100 vectors per request)
    for i in range(0, len(vectors), 100):
        batch = vectors[i:i + 100]
        index.upsert(vectors=batch)
```

### Query Vectors

```python
def semantic_search(query_text, top_k=10, filters=None):
    """Search for similar content."""
    # Generate query embedding
    query_embedding = model.encode(query_text).tolist()

    # Query Pinecone
    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
        filter=filters
    )

    return results['matches']
```

### Filter Queries

```python
# Search only in specific volume
results = semantic_search(
    query_text="Mool Mantar explanation",
    filters={"volume": {"$eq": "SGGS_Larivaar_Katha"}}
)

# Search only chunks with Gurbani
results = semantic_search(
    query_text="Japji Sahib",
    filters={"has_gurbani": {"$eq": True}}
)

# Search by Ang number
results = semantic_search(
    query_text="First Pauri",
    filters={
        "gurbani_ref": {"$regex": "SGGS:1$"}
    }
)
```

### Delete Vectors

```python
# Delete by ID
index.delete(ids=["audio_file_chunk_001", "audio_file_chunk_002"])

# Delete by filter (e.g., all vectors from a volume)
index.delete(filter={"volume": {"$eq": "Old_Volume_Name"}})
```

### Get Index Stats

```python
stats = index.describe_index_stats()
print(f"Total vectors: {stats['total_vector_count']}")
print(f"Dimension: {stats['dimension']}")
```

---

## Query Patterns

### 1. Semantic Content Search

Find content similar to a natural language query.

```python
# User wants to find katha about "death and afterlife"
results = semantic_search("What happens after death according to Gurbani")
```

### 2. Gurbani Reference Search

Find explanations of specific Gurbani lines.

```python
# Search for explanations of a specific shabad
results = semantic_search(
    "ਸੋ ਦਰੁ ਤੇਰਾ ਕੇਹਾ ਸੋ ਘਰੁ ਕੇਹਾ",
    filters={"has_gurbani": {"$eq": True}}
)
```

### 3. Volume-Specific Search

Search within a particular katha series.

```python
results = semantic_search(
    "humility and seva",
    filters={"volume": {"$eq": "SGGS_Larivaar_Katha"}}
)
```

### 4. Time-Based Retrieval

Get content from specific time ranges (for audio playback).

```python
# Get all chunks for an audio file
results = index.query(
    vector=[0] * 768,  # Dummy vector
    top_k=1000,
    filter={"audio_file": {"$eq": "Ang_001.mp3"}},
    include_metadata=True
)

# Sort by timestamp
sorted_chunks = sorted(
    results['matches'],
    key=lambda x: x['metadata']['timestamp_start']
)
```

---

## Performance Optimization

### Indexing Best Practices

1. **Batch Upserts** - Always upsert in batches of 100
2. **Parallel Processing** - Use multiple threads for embedding generation
3. **Incremental Updates** - Only index new/modified content

### Query Optimization

1. **Use Filters** - Narrow search space with metadata filters
2. **Limit Top-K** - Only retrieve needed results
3. **Cache Embeddings** - Cache query embeddings for repeated searches

### Cost Optimization

```python
# Estimate storage requirements
vectors_per_audio = 50  # Average chunks per audio
audio_files = 1000
total_vectors = vectors_per_audio * audio_files  # 50,000 vectors

# Pinecone serverless pricing based on:
# - Storage: ~$0.33/million vectors/month
# - Read units: $8/million queries
# - Write units: $2/million upserts
```

---

## Data Integrity

### Deduplication

```python
def generate_vector_id(audio_file, chunk_index, chunk_hash):
    """Generate deterministic vector ID."""
    return f"{audio_file}_{chunk_index}_{chunk_hash[:8]}"
```

### Versioning

```python
# Include version in metadata for schema migrations
metadata = {
    "schema_version": "1.0",
    # ... other fields
}
```

### Validation

```python
def validate_vector(vector):
    """Validate vector before upsert."""
    required_fields = ['audio_file', 'timestamp_start', 'text']

    for field in required_fields:
        if field not in vector['metadata']:
            raise ValueError(f"Missing required field: {field}")

    if len(vector['values']) != 768:
        raise ValueError(f"Invalid dimension: {len(vector['values'])}")
```

---

## Backup and Recovery

### Export Index Data

```python
def export_index(output_file):
    """Export all vectors for backup."""
    all_vectors = []

    # Fetch all vectors in batches
    # Note: Pinecone doesn't support full export natively
    # This requires iterating through known IDs

    with open(output_file, 'w') as f:
        json.dump(all_vectors, f)
```

### Rebuild Index

```python
def rebuild_index():
    """Rebuild index from transcripts."""
    # 1. Delete existing index
    pc.delete_index(PINECONE_INDEX_NAME)

    # 2. Create new index
    pc.create_index(...)

    # 3. Re-process all transcripts
    for transcript in load_all_transcripts():
        chunks = process_transcript(transcript)
        embeddings = model.encode([c['text'] for c in chunks])
        upsert_chunks(chunks, embeddings, transcript.metadata)
```

---

## Monitoring

### Index Health

```python
def check_index_health():
    """Monitor index status."""
    stats = index.describe_index_stats()

    return {
        "total_vectors": stats['total_vector_count'],
        "namespaces": stats.get('namespaces', {}),
        "dimension": stats['dimension'],
        "index_fullness": stats.get('index_fullness', 0)
    }
```

### Query Latency

```python
import time

def timed_search(query_text, **kwargs):
    """Search with timing."""
    start = time.time()
    results = semantic_search(query_text, **kwargs)
    latency = time.time() - start

    return {
        "results": results,
        "latency_ms": latency * 1000
    }
```
