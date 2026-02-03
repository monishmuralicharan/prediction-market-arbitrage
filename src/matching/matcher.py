"""
Market matching engine to correlate markets across platforms
"""
import json
import os
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta

from src.models.market import KalshiMarket, PolymarketMarket
from .similarity import SimilarityCalculator


@dataclass
class MarketMatch:
    """Represents a matched pair of markets"""
    kalshi_market: KalshiMarket
    poly_market: PolymarketMarket
    similarity_score: float
    confidence: str  # 'high', 'medium', 'low'
    match_type: str  # 'manual', 'auto', 'verified'
    notes: str = ""

    def __repr__(self):
        return f"MarketMatch(score={self.similarity_score:.2%}, confidence={self.confidence})"


class MarketMatcher:
    """Match equivalent markets across Kalshi and Polymarket"""

    def __init__(self, use_manual_mappings: bool = False):
        """
        Initialize market matcher

        Args:
            use_manual_mappings: Whether to use manual mappings (default: False for fully automated)
        """
        self.similarity_calc = SimilarityCalculator()
        self.use_manual_mappings = use_manual_mappings

        if use_manual_mappings:
            self.manual_mappings_file = 'data/manual_mappings.json'
            self.manual_mappings = self._load_manual_mappings()
        else:
            self.manual_mappings = {}

        # More aggressive thresholds for dynamic matching
        self.high_confidence_threshold = 0.75  # Lowered from 0.85
        self.medium_confidence_threshold = 0.60  # Lowered from 0.70
        self.minimum_threshold = 0.45  # Lowered from 0.60

        print(f"Market matcher initialized (dynamic mode)")
        print(f"  Manual mappings: {'enabled' if use_manual_mappings else 'disabled (fully automated)'}")
        print(f"  Thresholds: high={self.high_confidence_threshold:.0%}, "
              f"medium={self.medium_confidence_threshold:.0%}, "
              f"min={self.minimum_threshold:.0%}")

    def _load_manual_mappings(self) -> Dict[str, str]:
        """Load manual market mappings from file"""
        if os.path.exists(self.manual_mappings_file):
            try:
                with open(self.manual_mappings_file, 'r') as f:
                    data = json.load(f)
                    return data.get('mappings', {})
            except Exception as e:
                print(f"Warning: Could not load manual mappings: {e}")
                return {}
        else:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.manual_mappings_file) if os.path.dirname(self.manual_mappings_file) else 'data', exist_ok=True)
            return {}

    def _save_manual_mappings(self):
        """Save manual mappings to file"""
        try:
            os.makedirs(os.path.dirname(self.manual_mappings_file) if os.path.dirname(self.manual_mappings_file) else 'data', exist_ok=True)
            with open(self.manual_mappings_file, 'w') as f:
                json.dump({
                    'mappings': self.manual_mappings,
                    'last_updated': datetime.now().isoformat()
                }, f, indent=2)
        except Exception as e:
            print(f"Warning: Could not save manual mappings: {e}")

    def add_manual_mapping(self, kalshi_ticker: str, poly_condition_id: str, notes: str = ""):
        """
        Add a manual market mapping

        Args:
            kalshi_ticker: Kalshi market ticker
            poly_condition_id: Polymarket condition ID
            notes: Optional notes about the mapping
        """
        self.manual_mappings[kalshi_ticker] = {
            'poly_id': poly_condition_id,
            'notes': notes,
            'added_at': datetime.now().isoformat()
        }
        self._save_manual_mappings()
        print(f"✓ Added manual mapping: {kalshi_ticker} -> {poly_condition_id}")

    def check_manual_mapping(self, kalshi_ticker: str) -> Optional[str]:
        """Check if there's a manual mapping for a Kalshi ticker"""
        mapping = self.manual_mappings.get(kalshi_ticker)
        if mapping:
            return mapping.get('poly_id')
        return None

    def dates_compatible(self, date1: datetime, date2: datetime, tolerance_hours: int = 24) -> bool:
        """
        Check if two dates are close enough to be the same market

        Args:
            date1: First date
            date2: Second date
            tolerance_hours: Maximum difference in hours

        Returns:
            True if dates are compatible
        """
        if not date1 or not date2:
            return True  # If either is missing, don't filter on date

        delta = abs((date1 - date2).total_seconds() / 3600)
        return delta <= tolerance_hours

    def find_match(self, kalshi_market: KalshiMarket,
                   poly_markets: List[PolymarketMarket],
                   min_score: float = None) -> Optional[MarketMatch]:
        """
        Find the best matching Polymarket market for a Kalshi market (fully dynamic)

        Args:
            kalshi_market: Kalshi market to match
            poly_markets: List of candidate Polymarket markets
            min_score: Minimum similarity score (defaults to minimum_threshold)

        Returns:
            MarketMatch object or None
        """
        if min_score is None:
            min_score = self.minimum_threshold

        # Find best automatic match
        best_match = None
        best_score = min_score

        for poly_market in poly_markets:
            # Only match binary markets
            if not poly_market.is_binary:
                continue

            # Calculate similarity
            similarity = self.similarity_calc.calculate_similarity(
                kalshi_market.title,
                poly_market.question
            )

            score = similarity['overall']

            # Boost score if dates are compatible (but don't filter out if incompatible)
            if self.dates_compatible(kalshi_market.close_time, poly_market.end_date, tolerance_hours=72):
                score = score * 1.1  # 10% boost for date compatibility
                date_note = "dates compatible"
            else:
                date_note = "dates differ"

            if score > best_score:
                best_score = min(score, 1.0)  # Cap at 1.0
                confidence = self._get_confidence_level(best_score)

                best_match = MarketMatch(
                    kalshi_market=kalshi_market,
                    poly_market=poly_market,
                    similarity_score=best_score,
                    confidence=confidence,
                    match_type='auto',
                    notes=f"Text: {similarity['text']:.2%}, Nums: {similarity['numbers']:.2%}, {date_note}"
                )

        return best_match

    def find_all_matches(self, kalshi_markets: List[KalshiMarket],
                        poly_markets: List[PolymarketMarket],
                        min_confidence: str = 'medium') -> List[MarketMatch]:
        """
        Find all matching market pairs

        Args:
            kalshi_markets: List of Kalshi markets
            poly_markets: List of Polymarket markets
            min_confidence: Minimum confidence level ('high', 'medium', 'low')

        Returns:
            List of MarketMatch objects
        """
        # Set minimum score based on confidence
        min_score_map = {
            'high': self.high_confidence_threshold,
            'medium': self.medium_confidence_threshold,
            'low': self.minimum_threshold
        }
        min_score = min_score_map.get(min_confidence, self.medium_confidence_threshold)

        matches = []
        matched_poly_ids = set()  # Track which Polymarket markets have been matched

        print(f"\nSearching for market matches...")
        print(f"  Kalshi markets: {len(kalshi_markets)}")
        print(f"  Polymarket markets: {len(poly_markets)}")
        print(f"  Min confidence: {min_confidence} (score >= {min_score:.0%})")

        for i, kalshi_market in enumerate(kalshi_markets):
            if (i + 1) % 10 == 0:
                print(f"  Processed {i + 1}/{len(kalshi_markets)} Kalshi markets...")

            # Find match
            match = self.find_match(kalshi_market, poly_markets, min_score)

            if match:
                # Avoid duplicate matches (one Polymarket market matching multiple Kalshi markets)
                if match.poly_market.condition_id not in matched_poly_ids:
                    matches.append(match)
                    matched_poly_ids.add(match.poly_market.condition_id)

        print(f"\n✓ Found {len(matches)} market matches")
        return matches

    def _get_confidence_level(self, score: float) -> str:
        """Get confidence level based on similarity score"""
        if score >= self.high_confidence_threshold:
            return 'high'
        elif score >= self.medium_confidence_threshold:
            return 'medium'
        else:
            return 'low'

    def display_matches(self, matches: List[MarketMatch], limit: int = 10):
        """
        Display market matches in a readable format

        Args:
            matches: List of market matches
            limit: Maximum number to display
        """
        if not matches:
            print("\nNo matches found")
            return

        print(f"\n{'='*80}")
        print(f"MARKET MATCHES (showing {min(limit, len(matches))} of {len(matches)})")
        print(f"{'='*80}")

        # Sort by confidence and score
        sorted_matches = sorted(matches, key=lambda m: (-ord(m.confidence[0]), -m.similarity_score))

        for i, match in enumerate(sorted_matches[:limit], 1):
            print(f"\n{i}. [{match.confidence.upper()}] Score: {match.similarity_score:.1%} ({match.match_type})")
            print(f"   Kalshi:     {match.kalshi_market.ticker}")
            print(f"               {match.kalshi_market.title}")
            print(f"               YES: ${match.kalshi_market.best_yes_price:.3f} | NO: ${match.kalshi_market.best_no_price:.3f}")
            print(f"   Polymarket: {match.poly_market.condition_id[:16]}...")
            print(f"               {match.poly_market.question}")
            print(f"               YES: ${match.poly_market.yes_price:.3f} | NO: ${match.poly_market.no_price:.3f}")
            if match.notes:
                print(f"   Notes: {match.notes}")


if __name__ == '__main__':
    # Test the matcher
    from src.api.kalshi_client import KalshiClient
    from src.api.polymarket_client import PolymarketClient

    print("Testing Market Matcher")
    print("=" * 80)

    # Get markets from both platforms
    kalshi_client = KalshiClient()
    poly_client = PolymarketClient()

    print("\nFetching markets...")
    kalshi_markets = kalshi_client.get_markets(limit=50)
    poly_markets = poly_client.get_markets(limit=50)

    # Create matcher
    matcher = MarketMatcher()

    # Find matches
    matches = matcher.find_all_matches(kalshi_markets, poly_markets, min_confidence='low')

    # Display results
    matcher.display_matches(matches, limit=5)
