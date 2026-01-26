# Step 4: Chunking Pipeline

## Overview

Create meaningful chunks where each chunk contains a Gurbani verse and its explanation.

## Katha Format

In traditional katha, the format is:
1. **Gurbani** is recited (often repeated for emphasis)
2. **Explanation** follows the Gurbani

## Chunking Strategy

```
Audio Timeline:
├── [Gurbani 1] ──▶ [Explanation 1] ──▶ [Gurbani 2] ──▶ [Explanation 2] ──▶ ...

Chunks Created:
├── Chunk 1: { gurbani: "...", katha: "...", start: 0, end: 120 }
├── Chunk 2: { gurbani: "...", katha: "...", start: 120, end: 250 }
└── ...
```

## Handling Repeated Pangatis

When the same Gurbani line is recited multiple times:

```
Before: [Gurbani A @ 10s] [Gurbani A @ 15s] [Gurbani A @ 20s] [Explanation @ 25s]

After:  [Chunk: Gurbani A, start: 10s, end: 25s, katha: "..."]
```

**Algorithm:**
1. Detect if current Gurbani matches previous
2. If same, extend the timestamp range
3. Use first occurrence's start, last occurrence's end

## Implementation

### File: `src/processing/chunker.py`

### Key Classes

```python
@dataclass
class KathaChunk:
    id: str
    gurbani_tuk: str
    gurbani_gurmukhi: str
    gurbani_source: str
    katha_text: str
    start_timestamp: float
    end_timestamp: float
    audio_file: str
    confidence: float

class KathaChunker:
    def chunk_transcript(transcript: Transcript) -> list[KathaChunk]
```

## Usage

```python
from src.processing.chunker import KathaChunker
from src.transcription.groq_whisper import load_transcript

transcript = load_transcript("katha.mp3")
chunker = KathaChunker()
chunks = chunker.chunk_transcript(transcript)

for chunk in chunks:
    print(f"Gurbani: {chunk.gurbani_tuk[:50]}...")
    print(f"Time: {chunk.start_timestamp}s - {chunk.end_timestamp}s")
```

## Output

Each chunk contains:
- `gurbani_tuk` - The verse text
- `gurbani_gurmukhi` - Original Gurmukhi
- `gurbani_source` - SGGS Ang number
- `katha_text` - Explanation text
- `start_timestamp` / `end_timestamp` - For audio playback
- `audio_file` - Source file reference
