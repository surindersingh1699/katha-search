"""Chunking pipeline for creating Gurbani + Katha segments."""

import hashlib
import json
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, asdict

from src.config import TRANSCRIPTS_DIR
from src.transcription.groq_whisper import Transcript, TranscriptSegment
from src.gurbani.detector import HybridGurbaniDetector, GurbaniMatch


@dataclass
class KathaChunk:
    """A chunk containing Gurbani and its explanation."""
    id: str
    gurbani_tuk: str
    gurbani_gurmukhi: str
    gurbani_source: str  # e.g., "SGGS:123"
    katha_text: str
    start_timestamp: float
    end_timestamp: float
    audio_file: str
    confidence: float

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "KathaChunk":
        return cls(**data)


@dataclass
class ChunkingResult:
    """Result of chunking a transcript."""
    audio_file: str
    total_chunks: int
    chunks: list[KathaChunk]
    processing_stats: dict

    def to_dict(self) -> dict:
        return {
            "audio_file": self.audio_file,
            "total_chunks": self.total_chunks,
            "chunks": [c.to_dict() for c in self.chunks],
            "processing_stats": self.processing_stats
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ChunkingResult":
        return cls(
            audio_file=data["audio_file"],
            total_chunks=data["total_chunks"],
            chunks=[KathaChunk.from_dict(c) for c in data["chunks"]],
            processing_stats=data["processing_stats"]
        )


class KathaChunker:
    """Create chunks from transcribed katha audio."""

    def __init__(self, detector: Optional[HybridGurbaniDetector] = None):
        self.detector = detector or HybridGurbaniDetector()
        self.output_dir = TRANSCRIPTS_DIR / "chunks"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _generate_chunk_id(self, audio_file: str, start_time: float) -> str:
        """Generate a unique ID for a chunk."""
        key = f"{audio_file}_{start_time}"
        return hashlib.md5(key.encode()).hexdigest()[:12]

    def _consolidate_repeated_gurbani(
        self,
        segments: list[tuple[TranscriptSegment, GurbaniMatch]]
    ) -> list[tuple[list[TranscriptSegment], GurbaniMatch]]:
        """Consolidate repeated pangatis into single entries.

        When the same Gurbani line is recited multiple times in a row,
        keep only the first and last occurrence timestamps.
        """
        if not segments:
            return []

        consolidated = []
        current_group = [segments[0][0]]
        current_match = segments[0][1]

        for i in range(1, len(segments)):
            segment, match = segments[i]

            # Check if same pangati as current
            if self.detector.is_same_pangati(
                current_match.text,
                match.text,
                threshold=0.85
            ):
                # Same pangati - add to current group
                current_group.append(segment)
            else:
                # Different pangati - save current group and start new
                consolidated.append((current_group, current_match))
                current_group = [segment]
                current_match = match

        # Don't forget the last group
        consolidated.append((current_group, current_match))

        return consolidated

    def chunk_transcript(self, transcript: Transcript) -> ChunkingResult:
        """Create chunks from a transcript.

        Algorithm:
        1. Scan through segments, detect Gurbani in each
        2. Group consecutive Gurbani detections (handle repeats)
        3. Create chunk: Gurbani + all following non-Gurbani segments
        4. Repeat until end of transcript

        Args:
            transcript: Transcribed audio with segments.

        Returns:
            ChunkingResult with all created chunks.
        """
        chunks = []
        gurbani_segments = []  # (segment, match) pairs
        katha_segments = []  # Non-Gurbani segments
        current_gurbani: Optional[GurbaniMatch] = None
        gurbani_start_time: Optional[float] = None

        stats = {
            "total_segments": len(transcript.segments),
            "gurbani_detected": 0,
            "katha_segments": 0,
            "repeated_pangatis_consolidated": 0
        }

        for segment in transcript.segments:
            # Try to detect Gurbani
            match = self.detector.detect(segment.text)

            if match:
                stats["gurbani_detected"] += 1

                # If we have accumulated katha, save the previous chunk
                if current_gurbani and katha_segments:
                    chunk = self._create_chunk(
                        gurbani_match=current_gurbani,
                        gurbani_start=gurbani_start_time,
                        gurbani_end=gurbani_segments[-1][0].end if gurbani_segments else gurbani_start_time,
                        katha_segments=katha_segments,
                        audio_file=transcript.audio_file
                    )
                    chunks.append(chunk)
                    katha_segments = []

                # Check if this is a repeat of current Gurbani
                if current_gurbani and self.detector.is_same_pangati(
                    current_gurbani.text, match.text
                ):
                    # Same pangati - just update the segment list
                    gurbani_segments.append((segment, match))
                    stats["repeated_pangatis_consolidated"] += 1
                else:
                    # New Gurbani line
                    if gurbani_segments:
                        # Consolidate previous Gurbani segments
                        pass

                    gurbani_segments = [(segment, match)]
                    current_gurbani = match
                    gurbani_start_time = segment.start

            else:
                # This is katha (explanation)
                stats["katha_segments"] += 1
                if current_gurbani:
                    katha_segments.append(segment)

        # Handle the last chunk
        if current_gurbani and (katha_segments or gurbani_segments):
            chunk = self._create_chunk(
                gurbani_match=current_gurbani,
                gurbani_start=gurbani_start_time,
                gurbani_end=gurbani_segments[-1][0].end if gurbani_segments else gurbani_start_time,
                katha_segments=katha_segments,
                audio_file=transcript.audio_file
            )
            chunks.append(chunk)

        result = ChunkingResult(
            audio_file=transcript.audio_file,
            total_chunks=len(chunks),
            chunks=chunks,
            processing_stats=stats
        )

        # Save to file
        self._save_result(result)

        return result

    def _create_chunk(
        self,
        gurbani_match: GurbaniMatch,
        gurbani_start: float,
        gurbani_end: float,
        katha_segments: list[TranscriptSegment],
        audio_file: str
    ) -> KathaChunk:
        """Create a KathaChunk from components."""
        # Combine katha text
        katha_text = " ".join(seg.text for seg in katha_segments)

        # Get end timestamp from last katha segment or gurbani end
        end_time = katha_segments[-1].end if katha_segments else gurbani_end

        return KathaChunk(
            id=self._generate_chunk_id(audio_file, gurbani_start),
            gurbani_tuk=gurbani_match.text,
            gurbani_gurmukhi=gurbani_match.gurmukhi,
            gurbani_source=gurbani_match.source,
            katha_text=katha_text,
            start_timestamp=gurbani_start,
            end_timestamp=end_time,
            audio_file=audio_file,
            confidence=gurbani_match.confidence
        )

    def _save_result(self, result: ChunkingResult):
        """Save chunking result to file."""
        audio_stem = Path(result.audio_file).stem
        output_path = self.output_dir / f"{audio_stem}_chunks.json"

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result.to_dict(), f, ensure_ascii=False, indent=2)

        print(f"Saved {result.total_chunks} chunks to: {output_path}")


def load_chunks(audio_filename: str) -> Optional[ChunkingResult]:
    """Load saved chunks for an audio file.

    Args:
        audio_filename: Name of the original audio file.

    Returns:
        ChunkingResult if found, None otherwise.
    """
    stem = Path(audio_filename).stem
    chunk_path = TRANSCRIPTS_DIR / "chunks" / f"{stem}_chunks.json"

    if chunk_path.exists():
        with open(chunk_path) as f:
            return ChunkingResult.from_dict(json.load(f))
    return None


if __name__ == "__main__":
    import sys
    from src.transcription.groq_whisper import load_transcript

    if len(sys.argv) < 2:
        print("Usage: python -m src.processing.chunker <audio_filename>")
        sys.exit(1)

    audio_file = sys.argv[1]
    transcript = load_transcript(audio_file)

    if not transcript:
        print(f"No transcript found for: {audio_file}")
        sys.exit(1)

    chunker = KathaChunker()
    result = chunker.chunk_transcript(transcript)

    print(f"\nChunking complete!")
    print(f"Total chunks: {result.total_chunks}")
    print(f"Stats: {result.processing_stats}")

    print("\nFirst 3 chunks:")
    for chunk in result.chunks[:3]:
        print(f"\n  ID: {chunk.id}")
        print(f"  Gurbani: {chunk.gurbani_tuk[:50]}...")
        print(f"  Source: {chunk.gurbani_source}")
        print(f"  Time: {chunk.start_timestamp:.1f}s - {chunk.end_timestamp:.1f}s")
        print(f"  Katha: {chunk.katha_text[:100]}...")
