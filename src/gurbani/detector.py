"""Hybrid Gurbani detection using API matching, fuzzy matching, and pattern recognition."""

import re
from typing import Optional
from dataclasses import dataclass

import requests
from rapidfuzz import fuzz, process

from src.config import GURBANINOW_API_BASE, GURBANI_CONFIDENCE_THRESHOLD


@dataclass
class GurbaniMatch:
    """Result of Gurbani detection."""
    text: str  # Matched text
    gurmukhi: str  # Gurmukhi script
    transliteration: str  # Romanized version
    source: str  # e.g., "SGGS:123" (Ang number)
    confidence: float  # 0.0 to 1.0
    match_type: str  # "api", "fuzzy", or "pattern"


class GurbaniNowClient:
    """Client for GurbaniNow API."""

    def __init__(self):
        self.base_url = GURBANINOW_API_BASE
        self.session = requests.Session()

    def search_first_letters(self, query: str, limit: int = 5) -> list[dict]:
        """Search by first letters of each word.

        This is useful for finding Gurbani when you have the first letters
        of each word in a line.
        """
        try:
            url = f"{self.base_url}/search/{query}"
            params = {
                "source": "G",  # Guru Granth Sahib
                "searchtype": 0,  # First letter start
                "results": limit
            }
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            return data.get("verses", [])
        except Exception as e:
            print(f"GurbaniNow API error: {e}")
            return []

    def search_full_line(self, query: str, limit: int = 5) -> list[dict]:
        """Search by full line text (Gurmukhi or transliteration)."""
        try:
            url = f"{self.base_url}/search/{query}"
            params = {
                "source": "G",
                "searchtype": 1,  # Full word
                "results": limit
            }
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            return data.get("verses", [])
        except Exception as e:
            print(f"GurbaniNow API error: {e}")
            return []


class PatternDetector:
    """Detect Gurbani using linguistic patterns."""

    # Common Gurbani markers and patterns
    GURBANI_MARKERS = [
        r"॥\s*\d+\s*॥",  # Verse numbers like ॥१॥
        r"ਵਾਹਿਗੁਰੂ",  # Waheguru
        r"ਸਤਿ\s*ਨਾਮੁ",  # Sat Naam
        r"ਸ੍ਰੀ\s*ਗੁਰੂ",  # Sri Guru
        r"ਨਾਨਕ",  # Nanak
        r"ਰਹਾਉ",  # Rahao (pause)
        r"ਮਹਲਾ\s*\d",  # Mahala (author attribution)
    ]

    # Transliteration patterns
    TRANSLITERATION_MARKERS = [
        r"\bwaheguru\b",
        r"\bsatnam\b",
        r"\bnanak\b",
        r"\brahao\b",
        r"\bik\s*onkar\b",
        r"\bgur\s*prasad\b",
    ]

    def __init__(self):
        self.gurmukhi_patterns = [re.compile(p, re.IGNORECASE) for p in self.GURBANI_MARKERS]
        self.translit_patterns = [re.compile(p, re.IGNORECASE) for p in self.TRANSLITERATION_MARKERS]

    def detect(self, text: str) -> float:
        """Return confidence score based on pattern matching.

        Args:
            text: Text to analyze.

        Returns:
            Confidence score between 0.0 and 1.0.
        """
        score = 0.0

        # Check Gurmukhi patterns
        for pattern in self.gurmukhi_patterns:
            if pattern.search(text):
                score += 0.3

        # Check transliteration patterns
        for pattern in self.translit_patterns:
            if pattern.search(text):
                score += 0.2

        # Check for Gurmukhi script presence (Unicode range)
        gurmukhi_chars = len(re.findall(r'[\u0A00-\u0A7F]', text))
        total_chars = len(text.strip())
        if total_chars > 0:
            gurmukhi_ratio = gurmukhi_chars / total_chars
            if gurmukhi_ratio > 0.5:
                score += 0.2

        return min(score, 1.0)


class FuzzyMatcher:
    """Fuzzy matching against a Gurbani corpus."""

    def __init__(self, corpus: Optional[list[str]] = None):
        """Initialize with optional corpus.

        If no corpus provided, will use API-based matching only.
        """
        self.corpus = corpus or []

    def load_corpus(self, filepath: str):
        """Load Gurbani corpus from file (one line per entry)."""
        with open(filepath, encoding="utf-8") as f:
            self.corpus = [line.strip() for line in f if line.strip()]

    def find_match(self, text: str, threshold: float = 0.7) -> Optional[tuple[str, float]]:
        """Find best matching line from corpus.

        Args:
            text: Text to match.
            threshold: Minimum similarity score (0-1).

        Returns:
            Tuple of (matched_text, score) or None if no match.
        """
        if not self.corpus:
            return None

        result = process.extractOne(
            text,
            self.corpus,
            scorer=fuzz.token_sort_ratio
        )

        if result and result[1] >= threshold * 100:
            return result[0], result[1] / 100

        return None


class HybridGurbaniDetector:
    """Hybrid Gurbani detection combining multiple approaches."""

    def __init__(self):
        self.api_client = GurbaniNowClient()
        self.pattern_detector = PatternDetector()
        self.fuzzy_matcher = FuzzyMatcher()

    def detect(self, text: str) -> Optional[GurbaniMatch]:
        """Detect if text contains Gurbani.

        Uses a multi-layer approach:
        1. GurbaniNow API for exact/first-letter matching
        2. Pattern detection for common markers
        3. Fuzzy matching against corpus (if loaded)

        Args:
            text: Text to analyze.

        Returns:
            GurbaniMatch if detected with sufficient confidence, None otherwise.
        """
        # Clean text
        text = text.strip()
        if not text:
            return None

        # Layer 1: API exact match
        api_result = self._try_api_match(text)
        if api_result and api_result.confidence >= 0.9:
            return api_result

        # Layer 2: Pattern detection
        pattern_score = self.pattern_detector.detect(text)

        # Layer 3: Fuzzy matching (if corpus loaded)
        fuzzy_result = self.fuzzy_matcher.find_match(text)
        fuzzy_score = fuzzy_result[1] if fuzzy_result else 0.0

        # Aggregate scores
        # Weights: API (if found) 0.5, Pattern 0.3, Fuzzy 0.2
        if api_result:
            final_score = api_result.confidence * 0.5 + pattern_score * 0.3 + fuzzy_score * 0.2
            if final_score >= GURBANI_CONFIDENCE_THRESHOLD:
                api_result.confidence = final_score
                return api_result
        else:
            # No API match, use pattern + fuzzy
            final_score = pattern_score * 0.6 + fuzzy_score * 0.4
            if final_score >= GURBANI_CONFIDENCE_THRESHOLD:
                return GurbaniMatch(
                    text=text,
                    gurmukhi="",
                    transliteration=text,
                    source="",
                    confidence=final_score,
                    match_type="pattern"
                )

        return None

    def _try_api_match(self, text: str) -> Optional[GurbaniMatch]:
        """Try to find a match using GurbaniNow API."""
        # Try full line search first
        results = self.api_client.search_full_line(text[:100], limit=1)

        if results:
            verse = results[0]
            return GurbaniMatch(
                text=text,
                gurmukhi=verse.get("verse", {}).get("gurmukhi", ""),
                transliteration=verse.get("verse", {}).get("transliteration", ""),
                source=f"SGGS:{verse.get('pageNo', '')}",
                confidence=0.95,
                match_type="api"
            )

        # Try first letters if full line didn't match
        # Extract first letter of each word
        words = text.split()
        if len(words) >= 3:
            first_letters = "".join(w[0] for w in words[:5] if w)
            results = self.api_client.search_first_letters(first_letters, limit=1)

            if results:
                verse = results[0]
                return GurbaniMatch(
                    text=text,
                    gurmukhi=verse.get("verse", {}).get("gurmukhi", ""),
                    transliteration=verse.get("verse", {}).get("transliteration", ""),
                    source=f"SGGS:{verse.get('pageNo', '')}",
                    confidence=0.8,
                    match_type="api"
                )

        return None

    def is_same_pangati(self, text1: str, text2: str, threshold: float = 0.85) -> bool:
        """Check if two texts are the same Gurbani line (pangati).

        Used for detecting repeated recitations.

        Args:
            text1: First text.
            text2: Second text.
            threshold: Similarity threshold.

        Returns:
            True if texts are likely the same pangati.
        """
        if not text1 or not text2:
            return False

        similarity = fuzz.token_sort_ratio(text1, text2) / 100
        return similarity >= threshold


if __name__ == "__main__":
    # Test detection
    detector = HybridGurbaniDetector()

    test_texts = [
        "ਸਤਿ ਨਾਮੁ ਕਰਤਾ ਪੁਰਖੁ",
        "waheguru ji ka khalsa waheguru ji ki fateh",
        "This is just normal English text",
        "ਜਪੁ ਜੀ ਸਾਹਿਬ",
        "ik onkar satnam karta purakh",
    ]

    for text in test_texts:
        result = detector.detect(text)
        if result:
            print(f"✓ GURBANI: '{text[:50]}...'")
            print(f"  Confidence: {result.confidence:.2f}, Type: {result.match_type}")
            print(f"  Source: {result.source}")
        else:
            print(f"✗ NOT GURBANI: '{text[:50]}...'")
        print()
