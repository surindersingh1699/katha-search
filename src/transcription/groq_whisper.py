"""Transcription using Groq's Whisper Large v3 Turbo API."""

import json
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, asdict

from groq import Groq

from src.config import GROQ_API_KEY, TRANSCRIPTS_DIR


@dataclass
class TranscriptSegment:
    """A segment of transcribed text with timestamps."""
    text: str
    start: float  # seconds
    end: float  # seconds


@dataclass
class Transcript:
    """Full transcript with metadata."""
    audio_file: str
    language: str
    duration: float
    segments: list[TranscriptSegment]
    full_text: str

    def to_dict(self) -> dict:
        return {
            "audio_file": self.audio_file,
            "language": self.language,
            "duration": self.duration,
            "full_text": self.full_text,
            "segments": [asdict(s) for s in self.segments]
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Transcript":
        return cls(
            audio_file=data["audio_file"],
            language=data["language"],
            duration=data["duration"],
            full_text=data["full_text"],
            segments=[TranscriptSegment(**s) for s in data["segments"]]
        )


class GroqTranscriber:
    """Transcribe audio using Groq's Whisper API."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or GROQ_API_KEY
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not set. Please set it in .env file.")
        self.client = Groq(api_key=self.api_key)
        self.output_dir = TRANSCRIPTS_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def transcribe(
        self,
        audio_path: str | Path,
        language: str = "pa",  # Punjabi
        save: bool = True
    ) -> Transcript:
        """Transcribe an audio file.

        Args:
            audio_path: Path to the audio file (MP3, WAV, etc.)
            language: Language code (pa=Punjabi, hi=Hindi, en=English)
            save: Whether to save transcript to file.

        Returns:
            Transcript object with segments and timestamps.
        """
        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        # Check if transcript already exists
        transcript_path = self.output_dir / f"{audio_path.stem}.json"
        if transcript_path.exists():
            print(f"Loading existing transcript: {transcript_path}")
            with open(transcript_path) as f:
                return Transcript.from_dict(json.load(f))

        print(f"Transcribing: {audio_path.name}")

        # Open and send to Groq API
        with open(audio_path, "rb") as audio_file:
            response = self.client.audio.transcriptions.create(
                model="whisper-large-v3-turbo",
                file=audio_file,
                language=language,
                response_format="verbose_json",
                timestamp_granularities=["segment"]
            )

        # Parse response into segments
        segments = []
        if hasattr(response, "segments") and response.segments:
            for seg in response.segments:
                segments.append(TranscriptSegment(
                    text=seg.get("text", "").strip(),
                    start=seg.get("start", 0.0),
                    end=seg.get("end", 0.0)
                ))

        # Calculate duration from last segment or response
        duration = segments[-1].end if segments else 0.0
        if hasattr(response, "duration"):
            duration = response.duration

        transcript = Transcript(
            audio_file=str(audio_path),
            language=language,
            duration=duration,
            segments=segments,
            full_text=response.text if hasattr(response, "text") else ""
        )

        # Save to file
        if save:
            with open(transcript_path, "w", encoding="utf-8") as f:
                json.dump(transcript.to_dict(), f, ensure_ascii=False, indent=2)
            print(f"Saved transcript: {transcript_path}")

        return transcript

    def transcribe_batch(
        self,
        audio_paths: list[str | Path],
        language: str = "pa"
    ) -> list[Transcript]:
        """Transcribe multiple audio files.

        Args:
            audio_paths: List of paths to audio files.
            language: Language code for all files.

        Returns:
            List of Transcript objects.
        """
        transcripts = []
        for path in audio_paths:
            try:
                transcript = self.transcribe(path, language)
                transcripts.append(transcript)
            except Exception as e:
                print(f"Error transcribing {path}: {e}")
        return transcripts


def load_transcript(audio_filename: str) -> Optional[Transcript]:
    """Load a saved transcript by audio filename.

    Args:
        audio_filename: Name of the original audio file (with or without extension).

    Returns:
        Transcript if found, None otherwise.
    """
    stem = Path(audio_filename).stem
    transcript_path = TRANSCRIPTS_DIR / f"{stem}.json"

    if transcript_path.exists():
        with open(transcript_path) as f:
            return Transcript.from_dict(json.load(f))
    return None


if __name__ == "__main__":
    # Test transcription
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m src.transcription.groq_whisper <audio_file>")
        sys.exit(1)

    audio_path = sys.argv[1]
    transcriber = GroqTranscriber()
    transcript = transcriber.transcribe(audio_path)

    print(f"\nTranscript for: {transcript.audio_file}")
    print(f"Language: {transcript.language}")
    print(f"Duration: {transcript.duration:.1f}s")
    print(f"Segments: {len(transcript.segments)}")
    print("\nFirst 3 segments:")
    for seg in transcript.segments[:3]:
        print(f"  [{seg.start:.1f}s - {seg.end:.1f}s] {seg.text[:100]}...")
