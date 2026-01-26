# Step 2: Audio Transcription

## Overview

Convert Punjabi audio to text with word-level timestamps using Groq's Whisper API.

## Why Groq Whisper?

| Provider | Cost/Hour | Speed | Punjabi Support |
|----------|-----------|-------|-----------------|
| **Groq Whisper v3 Turbo** | **$0.04** | 216x realtime | Yes |
| OpenAI Whisper API | $0.36 | Standard | Yes |
| ElevenLabs Scribe | $0.40 | Fast | Good |

Groq is **10x cheaper** than alternatives with excellent speed.

## Implementation

### File: `src/transcription/groq_whisper.py`

### Key Classes

```python
@dataclass
class TranscriptSegment:
    text: str
    start: float  # seconds
    end: float    # seconds

@dataclass
class Transcript:
    audio_file: str
    language: str
    duration: float
    segments: list[TranscriptSegment]
    full_text: str

class GroqTranscriber:
    def transcribe(audio_path: Path, language: str = "pa") -> Transcript
    def transcribe_batch(audio_paths: list[Path]) -> list[Transcript]
```

## Configuration

```env
# .env
GROQ_API_KEY=your_groq_api_key_here
```

## Usage

```python
from src.transcription.groq_whisper import GroqTranscriber

transcriber = GroqTranscriber()
transcript = transcriber.transcribe("data/audio/katha.mp3", language="pa")

print(f"Duration: {transcript.duration}s")
print(f"Segments: {len(transcript.segments)}")
```

## Output

- Transcripts saved to `data/transcripts/{filename}.json`
- Includes word-level timestamps for precise audio seeking

## Handling Poor Audio Quality

- Audio preprocessing with noise reduction (future enhancement)
- Confidence thresholds for low-quality segments
