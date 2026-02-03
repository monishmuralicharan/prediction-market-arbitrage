"""
Similarity calculation for market matching
"""
import re
from typing import List, Set, Dict, Tuple
from datetime import datetime
from difflib import SequenceMatcher


class SimilarityCalculator:
    """Calculate similarity between market descriptions"""

    def __init__(self):
        """Initialize similarity calculator"""
        # Common words to ignore
        self.stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'will', 'be', 'is', 'are', 'was', 'were',
            'market', 'prediction', 'question'
        }

    def normalize_text(self, text: str) -> str:
        """
        Normalize text for comparison

        Args:
            text: Input text

        Returns:
            Normalized text
        """
        # Convert to lowercase
        text = text.lower()

        # Remove special characters but keep spaces and alphanumeric
        text = re.sub(r'[^\w\s]', ' ', text)

        # Remove extra whitespace
        text = ' '.join(text.split())

        return text

    def extract_numbers(self, text: str) -> Set[float]:
        """
        Extract all numbers from text

        Args:
            text: Input text

        Returns:
            Set of numbers found
        """
        numbers = set()

        # Match numbers with optional commas and decimals
        # Examples: 1,000  50,000  0.5  1.25
        pattern = r'\b\d+(?:,\d{3})*(?:\.\d+)?\b'

        for match in re.finditer(pattern, text):
            num_str = match.group().replace(',', '')
            try:
                numbers.add(float(num_str))
            except ValueError:
                continue

        return numbers

    def extract_dates(self, text: str) -> List[str]:
        """
        Extract date-like strings from text

        Args:
            text: Input text

        Returns:
            List of potential date strings
        """
        dates = []

        # Common date patterns
        patterns = [
            r'\b\d{4}-\d{2}-\d{2}\b',  # 2024-12-31
            r'\b\d{1,2}/\d{1,2}/\d{4}\b',  # 12/31/2024
            r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4}\b',  # December 31, 2024
            r'\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{4}\b',  # 31 December 2024
        ]

        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            dates.extend([m.group() for m in matches])

        return dates

    def extract_entities(self, text: str) -> Dict[str, any]:
        """
        Extract key entities from text

        Args:
            text: Input text

        Returns:
            Dictionary with extracted entities
        """
        return {
            'numbers': self.extract_numbers(text),
            'dates': self.extract_dates(text),
            'text': self.normalize_text(text)
        }

    def jaccard_similarity(self, set1: Set, set2: Set) -> float:
        """
        Calculate Jaccard similarity between two sets

        Args:
            set1: First set
            set2: Second set

        Returns:
            Similarity score (0-1)
        """
        if not set1 and not set2:
            return 1.0

        if not set1 or not set2:
            return 0.0

        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))

        return intersection / union if union > 0 else 0.0

    def text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate text similarity using sequence matching

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity score (0-1)
        """
        # Normalize both texts
        t1 = self.normalize_text(text1)
        t2 = self.normalize_text(text2)

        # Split into words and remove stop words
        words1 = set(t1.split()) - self.stop_words
        words2 = set(t2.split()) - self.stop_words

        # Jaccard similarity of word sets
        word_similarity = self.jaccard_similarity(words1, words2)

        # Sequence similarity of full strings
        sequence_similarity = SequenceMatcher(None, t1, t2).ratio()

        # Weighted average
        return 0.6 * word_similarity + 0.4 * sequence_similarity

    def number_similarity(self, numbers1: Set[float], numbers2: Set[float]) -> float:
        """
        Calculate similarity of number sets

        Args:
            numbers1: First set of numbers
            numbers2: Second set of numbers

        Returns:
            Similarity score (0-1)
        """
        if not numbers1 and not numbers2:
            return 1.0  # Both empty is a match

        if not numbers1 or not numbers2:
            return 0.0  # One empty, one not

        # Exact match
        if numbers1 == numbers2:
            return 1.0

        # Check if any numbers match
        matching = numbers1.intersection(numbers2)
        if matching:
            # Partial match based on overlap
            return len(matching) / max(len(numbers1), len(numbers2))

        return 0.0

    def date_similarity(self, dates1: List[str], dates2: List[str]) -> float:
        """
        Calculate similarity of date lists

        Args:
            dates1: First list of dates
            dates2: Second list of dates

        Returns:
            Similarity score (0-1)
        """
        if not dates1 and not dates2:
            return 1.0  # Both empty

        if not dates1 or not dates2:
            return 0.5  # One has dates, one doesn't - partial penalty

        # Normalize dates for comparison
        d1_set = set(d.lower() for d in dates1)
        d2_set = set(d.lower() for d in dates2)

        # Check for exact matches
        return self.jaccard_similarity(d1_set, d2_set)

    def calculate_similarity(self, market1_text: str, market2_text: str) -> Dict[str, float]:
        """
        Calculate comprehensive similarity between two market descriptions

        Args:
            market1_text: First market description
            market2_text: Second market description

        Returns:
            Dictionary with similarity scores and overall score
        """
        # Extract entities
        entities1 = self.extract_entities(market1_text)
        entities2 = self.extract_entities(market2_text)

        # Calculate component similarities
        text_sim = self.text_similarity(market1_text, market2_text)
        number_sim = self.number_similarity(entities1['numbers'], entities2['numbers'])
        date_sim = self.date_similarity(entities1['dates'], entities2['dates'])

        # Weighted overall score
        # Text is most important, then numbers (for thresholds), then dates
        weights = {
            'text': 0.5,
            'numbers': 0.3,
            'dates': 0.2
        }

        overall = (
            weights['text'] * text_sim +
            weights['numbers'] * number_sim +
            weights['dates'] * date_sim
        )

        return {
            'overall': overall,
            'text': text_sim,
            'numbers': number_sim,
            'dates': date_sim,
            'entities1': entities1,
            'entities2': entities2
        }

    def is_similar(self, market1_text: str, market2_text: str, threshold: float = 0.7) -> bool:
        """
        Check if two markets are similar enough to be considered a match

        Args:
            market1_text: First market description
            market2_text: Second market description
            threshold: Minimum similarity score (0-1)

        Returns:
            True if markets are similar
        """
        result = self.calculate_similarity(market1_text, market2_text)
        return result['overall'] >= threshold


if __name__ == '__main__':
    # Test the similarity calculator
    calc = SimilarityCalculator()

    # Test cases
    test_cases = [
        (
            "Will Bitcoin be above $50,000 on December 31, 2024?",
            "BTC to close above 50k on December 31st 2024",
            "Should match (same event)"
        ),
        (
            "Will the S&P 500 close above 5,000 on Jan 1, 2025?",
            "Will the S&P 500 close above 5,000 on January 1, 2025?",
            "Should match (exact same)"
        ),
        (
            "Will it rain in NYC tomorrow?",
            "Will Bitcoin hit $100k?",
            "Should NOT match (different events)"
        ),
    ]

    print("Testing Similarity Calculator")
    print("=" * 60)

    for text1, text2, expected in test_cases:
        result = calc.calculate_similarity(text1, text2)
        print(f"\n{expected}")
        print(f"Text 1: {text1}")
        print(f"Text 2: {text2}")
        print(f"Overall: {result['overall']:.2%}")
        print(f"  Text:    {result['text']:.2%}")
        print(f"  Numbers: {result['numbers']:.2%}")
        print(f"  Dates:   {result['dates']:.2%}")
