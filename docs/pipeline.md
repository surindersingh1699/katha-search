# Data Pipeline Documentation

## Overview

The Katha-Search data pipeline transforms raw audio content into searchable, indexed data. The pipeline consists of five sequential stages: acquisition, transcription, detection, processing, and indexing.

## Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           DATA PIPELINE FLOW                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────┐    ┌─────────────┐    ┌──────────┐    ┌──────────┐    ┌─────┐ │
│  │  STAGE  │    │   STAGE 2   │    │  STAGE 3 │    │  STAGE 4 │    │STAGE│ │
│  │    1    │───▶│             │───▶│          │───▶│          │───▶│  5  │ │
│  │Acquisition   │ Transcription    │ Detection │    │Processing│    │Index│ │
│  └─────────┘    └─────────────┘    └──────────┘    └──────────┘    └─────┘ │
│       │               │                  │               │             │    │
│       ▼               ▼                  ▼               ▼             ▼    │
│   AudioFile      Transcript        GurbaniMatch      Chunks        Vectors │
│   metadata         JSON              enrichment      for embed     in DB   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Stage 1: Audio Acquisition

### Purpose
Download and catalog Katha audio files from online sources.

### Source
- **Primary Source:** gurmatveechar.com
- **Content Type:** MP3 audio files
- **Content Categories:** Puratan Katha, Gurbani explanations by various speakers

### Process Flow

```python
# 1. Initialize downloader
downloader = GurmatVeecharDownloader()

# 2. List available volumes
volumes = downloader.list_volumes(katha_path)

# 3. List files in a volume
files = downloader.list_files(volume_path)

# 4. Download files
audio_files = downloader.download_volume(volume_path, volume_name, limit=100)
```

### Data Model: AudioFile

```python
@dataclass
class AudioFile:
    filename: str            # Downloaded filename
    url: str                 # Source URL
    local_path: str          # Local file path
    size_bytes: int          # File size
    download_date: str       # ISO timestamp
    volume: str              # Volume name/series
    title: str               # Content title
    ang: Optional[str]       # Gurbani Ang (page) number
```

### Output
- MP3 files stored in `data/audio/`
- Metadata persisted in `data/audio/metadata.json`

### Error Handling
- Skip already downloaded files (unless `force=True`)
- Log download failures
- Continue batch on individual file failures

---

## Stage 2: Audio Transcription

### Purpose
Convert audio speech to text with time-aligned segments.

### Technology
- **Service:** Groq API
- **Model:** whisper-large-v3-turbo
- **Languages:** Punjabi (pa), Hindi (hi), English (en)

### Process Flow

```python
# 1. Initialize transcriber
transcriber = GroqTranscriber()

# 2. Transcribe single file
transcript = transcriber.transcribe(
    audio_path="data/audio/file.mp3",
    language="pa",  # Punjabi
    save=True
)

# 3. Or batch transcribe
transcripts = transcriber.transcribe_batch(audio_paths, language="pa")
```

### Data Model: Transcript

```python
@dataclass
class TranscriptSegment:
    text: str               # Transcribed text
    start: float            # Start time in seconds
    end: float              # End time in seconds

@dataclass
class Transcript:
    audio_file: str         # Path to source audio
    language: str           # Language code
    duration: float         # Total duration in seconds
    segments: list          # List of TranscriptSegment
    full_text: str          # Complete transcribed text
```

### Output
- JSON files stored in `data/transcripts/`
- File naming: `{audio_filename}.json`

### Caching
- Existing transcripts are loaded from disk
- Re-transcription only when forced

---

## Stage 3: Gurbani Detection

### Purpose
Identify and annotate Gurbani references within transcribed text.

### Detection Strategies

#### Layer 1: API Matching (GurbaniNow)
- **Method:** REST API calls to GurbaniNow
- **Search Types:**
  - First-letter search (e.g., "SSMH" → "Satgur Sacha Mera Har")
  - Full-line search
- **Confidence:** 0.95 (exact match), 0.8 (first-letter match)

#### Layer 2: Pattern Detection
- **Method:** Regex pattern matching
- **Patterns Detected:**
  - Gurmukhi script (Unicode U+0A00-U+0A7F)
  - Verse markers (॥)
  - Key terms: Waheguru, Sat Naam, Nanak, Rahao, etc.
- **Confidence:** Weighted by pattern count

#### Layer 3: Fuzzy Matching
- **Method:** RapidFuzz token_sort_ratio
- **Corpus:** Pre-loaded Gurbani text corpus
- **Threshold:** 0.7 minimum similarity
- **Confidence:** Based on match ratio

### Scoring Formula

```
final_score = (api_score * 0.5) + (pattern_score * 0.3) + (fuzzy_score * 0.2)
```

### Process Flow

```python
# 1. Initialize detector
detector = HybridGurbaniDetector()

# 2. Detect Gurbani in text
match = detector.detect(text_segment)

# 3. Match result
if match:
    print(f"Found: {match.gurmukhi}")
    print(f"Source: {match.source}")  # e.g., "SGGS:123"
    print(f"Confidence: {match.confidence}")
```

### Data Model: GurbaniMatch

```python
@dataclass
class GurbaniMatch:
    text: str                 # Original matched text
    gurmukhi: str             # Gurmukhi script
    transliteration: str      # Romanized version
    source: str               # Reference (e.g., "SGGS:123")
    confidence: float         # 0.0 to 1.0
    match_type: str           # "api", "fuzzy", or "pattern"
```

### Output
- Enriched transcript segments with Gurbani references
- Confidence scores for filtering

---

## Stage 4: Text Processing

### Purpose
Prepare text for vector embedding by chunking and normalization.

### Chunking Strategy

```
┌─────────────────────────────────────────────────────────────────┐
│                    TRANSCRIPT                                    │
├─────────────────────────────────────────────────────────────────┤
│  Segment 1 (0:00-0:30)  │  Segment 2 (0:30-1:00)  │  ...       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      CHUNKS                                      │
├─────────────────────────────────────────────────────────────────┤
│  Chunk 1       │  Chunk 2       │  Chunk 3       │  ...        │
│  (with overlap)│  (with overlap)│  (with overlap)│              │
└─────────────────────────────────────────────────────────────────┘
```

### Chunking Parameters
- **Chunk Size:** ~512 tokens (optimized for embedding model)
- **Overlap:** 50 tokens (preserves context across boundaries)
- **Boundaries:** Respect sentence boundaries when possible

### Normalization
- Unicode normalization (NFC)
- Whitespace standardization
- Gurmukhi-specific preprocessing

### Output
- Processed chunks with metadata
- Preserved timestamp references

---

## Stage 5: Vector Indexing

### Purpose
Generate embeddings and store in vector database for semantic search.

### Technology
- **Embedding Model:** paraphrase-multilingual-mpnet-base-v2
- **Vector Dimension:** 768
- **Database:** Pinecone

### Process Flow

```python
# 1. Generate embeddings
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('paraphrase-multilingual-mpnet-base-v2')
embeddings = model.encode(chunks)

# 2. Upsert to Pinecone
index.upsert(vectors=[
    {
        "id": chunk_id,
        "values": embedding,
        "metadata": {
            "audio_file": "file.mp3",
            "timestamp_start": 30.5,
            "timestamp_end": 60.0,
            "gurbani_ref": "SGGS:123",
            "text": chunk_text
        }
    }
])
```

### Metadata Schema

| Field | Type | Description |
|-------|------|-------------|
| audio_file | string | Source audio filename |
| timestamp_start | float | Chunk start time (seconds) |
| timestamp_end | float | Chunk end time (seconds) |
| volume | string | Katha series/volume name |
| speaker | string | Speaker name |
| gurbani_ref | string | Gurbani reference (if detected) |
| gurbani_confidence | float | Detection confidence |
| text | string | Chunk text content |
| language | string | Detected language code |

### Output
- Vectors stored in Pinecone index
- Queryable via semantic similarity

---

## Complete Pipeline Example

```python
from src.scraper.downloader import GurmatVeecharDownloader
from src.transcription.groq_whisper import GroqTranscriber
from src.gurbani.detector import HybridGurbaniDetector

# Stage 1: Download
downloader = GurmatVeecharDownloader()
audio_files = downloader.download_volume(
    volume_path="/Katha/01_Puratan_Katha/...",
    volume_name="SGGS_Larivaar_Katha",
    limit=10
)

# Stage 2: Transcribe
transcriber = GroqTranscriber()
for audio in audio_files:
    transcript = transcriber.transcribe(audio.local_path, language="pa")

    # Stage 3: Detect Gurbani
    detector = HybridGurbaniDetector()
    for segment in transcript.segments:
        match = detector.detect(segment.text)
        if match:
            segment.gurbani_match = match

    # Stage 4: Process (chunking)
    # chunks = process_transcript(transcript)

    # Stage 5: Index
    # index_chunks(chunks)
```

---

## Pipeline Configuration

### Environment Variables

```bash
# Transcription
GROQ_API_KEY=your_groq_api_key

# Vector Database
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=katha-search

# Storage
DATA_DIR=./data
AUDIO_DIR=./data/audio
TRANSCRIPTS_DIR=./data/transcripts

# Detection Thresholds
GURBANI_CONFIDENCE_THRESHOLD=0.7
```

### Performance Considerations

| Stage | Bottleneck | Optimization |
|-------|------------|--------------|
| Acquisition | Network I/O | Parallel downloads, resume support |
| Transcription | API rate limits | Batch processing, caching |
| Detection | API calls | Local pattern matching first |
| Processing | Memory | Streaming chunk generation |
| Indexing | Batch size | Bulk upserts to Pinecone |

---

## Error Recovery

### Checkpoint Strategy
Each stage saves intermediate results:
- **Stage 1:** `metadata.json` tracks downloaded files
- **Stage 2:** Individual transcript JSON files
- **Stage 3-5:** Process from last successful stage

### Retry Logic
- Exponential backoff for API failures
- Dead letter queue for persistent failures
- Manual review flag for low-confidence detections
