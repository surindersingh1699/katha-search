# Step 3: Gurbani Detection

## Overview

Detect Gurbani verses within transcribed text using a hybrid approach that balances accuracy and cost.

## The Challenge

- Transcription may have errors
- Need to distinguish Gurbani from explanation (katha)
- Must handle both Gurmukhi script and transliteration
- Balance API calls with local processing

## Hybrid Detection Approach

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Layer 1: API   │────▶│  Layer 2: Fuzzy │────▶│  Layer 3:       │
│  (GurbaniNow)   │     │  (RapidFuzz)    │     │  Pattern Match  │
└─────────────────┘     └─────────────────┘     └─────────────────┘
   Confidence: 0.95       Confidence: 0.7-0.9     Confidence: 0.5-0.7
```

### Layer 1: GurbaniNow API
- Exact matching against Guru Granth Sahib database
- First-letter search for partial matches
- Highest confidence (0.95)

### Layer 2: Fuzzy Matching
- Uses RapidFuzz for similarity scoring
- Handles transcription errors
- Medium confidence (0.7-0.9)

### Layer 3: Pattern Recognition
- Detects Gurbani markers: ॥॥, ਵਾਹਿਗੁਰੂ, ਨਾਨਕ, etc.
- Checks Gurmukhi script ratio
- Lower confidence (0.5-0.7)

## Implementation

### File: `src/gurbani/detector.py`

### Key Classes

```python
@dataclass
class GurbaniMatch:
    text: str           # Matched text
    gurmukhi: str       # Gurmukhi script
    transliteration: str
    source: str         # e.g., "SGGS:123"
    confidence: float   # 0.0 to 1.0
    match_type: str     # "api", "fuzzy", "pattern"

class HybridGurbaniDetector:
    def detect(text: str) -> Optional[GurbaniMatch]
    def is_same_pangati(text1: str, text2: str) -> bool
```

## Usage

```python
from src.gurbani.detector import HybridGurbaniDetector

detector = HybridGurbaniDetector()
result = detector.detect("ਸਤਿ ਨਾਮੁ ਕਰਤਾ ਪੁਰਖੁ")

if result:
    print(f"Gurbani detected: {result.confidence:.2f}")
    print(f"Source: {result.source}")
```

## Confidence Threshold

Default threshold: `0.7` (configurable in `src/config.py`)

- Above 0.7 → Marked as Gurbani
- Below 0.7 → Treated as explanation (katha)
