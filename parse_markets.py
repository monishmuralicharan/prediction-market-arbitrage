#!/usr/bin/env python3
"""
Real-time market matcher with CLOB pricing
Finds matching markets between Kalshi and Polymarket
"""
import json
import re
import time
from datetime import datetime
from typing import Dict, List, Optional

from src.api.kalshi_client import KalshiClient
from src.api.polymarket_client import PolymarketClient
from src.matching.similarity import SimilarityCalculator
from src.models.market import KalshiMarket, PolymarketMarket


# ============================================================================
# SECTION 1: Filtering Functions
# ============================================================================

def is_true_binary_market(title: str, ticker: str) -> bool:
    """
    Check if market is truly binary (no thresholds/ranges)

    Args:
        title: Market title/question
        ticker: Market ticker (for Kalshi)

    Returns:
        True if market is truly binary (no incremental values)
    """
    # Threshold patterns that indicate submarkets
    threshold_patterns = [
        r'more than[\s$€£¥]*\d+',
        r'less than[\s$€£¥]*\d+',
        r'above[\s$€£¥]*\d+',
        r'below[\s$€£¥]*\d+',
        r'over[\s$€£¥]*\d+',
        r'under[\s$€£¥]*\d+',
        r'greater than[\s$€£¥]*\d+',
        r'higher than[\s$€£¥]*\d+',
        r'lower than[\s$€£¥]*\d+',
        r'at least[\s$€£¥]*\d+',
        r'minimum[\s$€£¥]*\d+',
        r'maximum[\s$€£¥]*\d+',
        r'or greater',
        r'or less',
        r'>=',
        r'<=',
        r'>',
        r'<',
        r'\d+[\s,\.]*-[\s,\.]*\d+',  # ranges like "250,000-500,000"
        r'\d+,\d+',  # numbers with commas like "250,000"
    ]

    # Check title for threshold patterns
    title_lower = title.lower()
    for pattern in threshold_patterns:
        if re.search(pattern, title_lower):
            return False

    # Check ticker for threshold indicators (e.g., -T4, -T5)
    if ticker:
        # Tickers with 4+ digit numbers are likely thresholds
        if re.search(r'-T?\d{4,}', ticker):
            return False

        # Tickers with -T followed by numbers
        if re.search(r'-T\d+\.?\d*', ticker):
            return False

    return True


def is_tradeable_kalshi(market: KalshiMarket) -> bool:
    """
    Check if Kalshi market is tradeable

    Args:
        market: KalshiMarket object

    Returns:
        True if market is tradeable
    """
    # 1. Status must be 'active'
    if market.status != 'active':
        return False

    # 2. Real prices (not defaults)
    if market.yes_ask == 0.0 and market.no_ask == 1.0:
        return False

    if market.yes_ask == 1.0 and market.no_ask == 0.0:
        return False

    # 3. Not a parlay (multi-leg market)
    if market.raw_data.get('mve_selected_legs'):
        return False

    return True


# ============================================================================
# SECTION 2: CLOB Data Fetching
# ============================================================================

def get_kalshi_orderbook(client: KalshiClient, ticker: str) -> Optional[Dict]:
    """
    Get Kalshi CLOB data (orderbook)

    Args:
        client: KalshiClient instance
        ticker: Market ticker

    Returns:
        Orderbook data or None
    """
    try:
        orderbook = client.get_orderbook(ticker=ticker)
        return orderbook
    except Exception:
        return None


def get_polymarket_prices(market: PolymarketMarket) -> Dict[str, float]:
    """
    Get Polymarket prices from market object

    Args:
        market: PolymarketMarket object (already has prices)

    Returns:
        Dictionary with yes_price and no_price
    """
    return {
        'yes_price': market.yes_price,
        'no_price': market.no_price
    }


# ============================================================================
# SECTION 3: Main Matching Loop
# ============================================================================

def find_matches(similarity_threshold: float = 0.60) -> List[Dict]:
    """
    Main matching function - finds matching markets with CLOB data

    Args:
        similarity_threshold: Minimum similarity score for matches (0-1)

    Returns:
        List of matched market pairs with pricing
    """
    print("=" * 80)
    print("REAL-TIME MARKET MATCHER WITH CLOB PRICING")
    print("=" * 80)

    # Initialize clients
    kalshi = KalshiClient()
    poly = PolymarketClient()

    # Step 1: Fetch Kalshi markets (fetch as many as possible before rate limit)
    print("\n1. Fetching Kalshi markets...")
    kalshi_markets = kalshi.get_all_markets(status='open', max_markets=50000)
    print(f"   Got {len(kalshi_markets)} Kalshi markets")

    # Step 2: Fetch Polymarket markets (Gamma API has prices built-in now!)
    print("\n2. Fetching Polymarket markets with prices...")
    poly_markets = poly.get_all_markets(closed=False, max_markets=10000)
    print(f"   Got {len(poly_markets)} Polymarket markets")

    # Step 3: Pre-filter Kalshi markets
    print("\n3. Filtering Kalshi markets...")
    print("   Applying filters: tradeable + true binary")

    kalshi_filtered = []
    for market in kalshi_markets:
        # Filter 1: Tradeable check
        if not is_tradeable_kalshi(market):
            continue

        # Filter 2: Binary check (no thresholds)
        if not is_true_binary_market(market.title, market.ticker):
            continue

        kalshi_filtered.append(market)

    print(f"   Filtered to {len(kalshi_filtered)} tradeable binary markets")

    # Step 4: Pre-filter Polymarket markets (binary only)
    print("\n4. Filtering Polymarket markets...")
    poly_filtered = []
    for market in poly_markets:
        # Only keep binary markets
        if len(market.outcomes) != 2:
            continue

        # Check if truly binary (no thresholds)
        if not is_true_binary_market(market.question, ''):
            continue

        poly_filtered.append(market)

    print(f"   Filtered to {len(poly_filtered)} binary markets")

    # Step 5: Matching loop
    print(f"\n5. Finding matches (threshold: {similarity_threshold:.0%})...")
    matches = []

    # Create similarity calculator
    calc = SimilarityCalculator()

    total_comparisons = len(kalshi_filtered) * len(poly_filtered)
    print(f"   Total comparisons needed: {total_comparisons:,}")

    for i, k_market in enumerate(kalshi_filtered, 1):
        # Progress indicator every 100 markets
        if i % 100 == 0:
            print(f"   Processed {i}/{len(kalshi_filtered)} Kalshi markets | Found {len(matches)} matches")

        # Find best Polymarket match
        best_match = None
        best_score = 0.0

        for p_market in poly_filtered:
            # Calculate similarity
            sim = calc.calculate_similarity(
                k_market.title,
                p_market.question
            )

            if sim['overall'] > best_score and sim['overall'] >= similarity_threshold:
                best_score = sim['overall']
                best_match = p_market

        # If match found, get CLOB data and add to results
        if best_match:
            # Get Kalshi orderbook (optional)
            k_orderbook = get_kalshi_orderbook(kalshi, k_market.ticker)

            # Get Polymarket prices (already fetched upfront)
            poly_prices = get_polymarket_prices(best_match)

            # Calculate spreads
            spread_yes = abs(k_market.yes_ask - poly_prices['yes_price'])
            spread_no = abs(k_market.no_ask - poly_prices['no_price'])

            # Add to matches
            match_data = {
                'kalshi': {
                    'ticker': k_market.ticker,
                    'title': k_market.title,
                    'yes_ask': k_market.yes_ask,
                    'yes_bid': k_market.yes_bid,
                    'no_ask': k_market.no_ask,
                    'no_bid': k_market.no_bid,
                    'volume': k_market.volume,
                    'liquidity': float(k_market.raw_data.get('liquidity_dollars', 0)),
                    'close_time': k_market.close_time.isoformat() if k_market.close_time else None,
                    'orderbook': k_orderbook
                },
                'polymarket': {
                    'condition_id': best_match.condition_id,
                    'question': best_match.question,
                    'yes_price': poly_prices['yes_price'],
                    'no_price': poly_prices['no_price'],
                    'liquidity': best_match.liquidity,
                    'volume': best_match.volume,
                    'end_date': best_match.end_date.isoformat() if best_match.end_date else None
                },
                'similarity_score': best_score,
                'spread': {
                    'yes': spread_yes,
                    'no': spread_no
                }
            }

            matches.append(match_data)

            # Small delay to avoid rate limits
            time.sleep(0.05)  # 50ms delay

    print(f"\n   ✓ Found {len(matches)} total matches")

    return matches


# ============================================================================
# SECTION 4: Export
# ============================================================================

def export_matches(matches: List[Dict], output_file: str = 'matched_markets.json'):
    """
    Export matches to JSON file with compact array formatting

    Args:
        matches: List of matched market pairs
        output_file: Output filename
    """
    output = {
        'exported_at': datetime.now().isoformat(),
        'total_matches': len(matches),
        'matches': matches
    }

    # First, dump with standard formatting
    json_str = json.dumps(output, indent=2)

    # Post-process to make small arrays (like [15, 1]) compact
    import re

    # Pattern to match arrays with 2 elements spread across multiple lines
    # Matches patterns like:
    #   [
    #     15,
    #     1
    #   ]
    pattern = r'\[\s*\n\s*([^,\[\]]+),\s*\n\s*([^,\[\]]+)\s*\n\s*\]'

    # Replace with compact format: [15, 1]
    json_str = re.sub(pattern, r'[\1, \2]', json_str)

    # Also handle string values like ["0.1500", 1]
    pattern_with_quotes = r'\[\s*\n\s*("(?:[^"\\]|\\.)*"),\s*\n\s*([^,\[\]]+)\s*\n\s*\]'
    json_str = re.sub(pattern_with_quotes, r'[\1, \2]', json_str)

    with open(output_file, 'w') as f:
        f.write(json_str)

    print(f"\n✓ Saved {len(matches)} matches to {output_file}")


def print_summary(matches: List[Dict]):
    """
    Print summary of matches

    Args:
        matches: List of matched market pairs
    """
    print("\n" + "=" * 80)
    print("MATCH SUMMARY")
    print("=" * 80)

    if not matches:
        print("\nNo matches found.")
        return

    # Show top matches by similarity
    print(f"\nTop 5 matches by similarity:")
    sorted_matches = sorted(matches, key=lambda x: x['similarity_score'], reverse=True)

    for i, match in enumerate(sorted_matches[:5], 1):
        k = match['kalshi']
        p = match['polymarket']

        print(f"\n{i}. Similarity: {match['similarity_score']:.1%}")
        print(f"   Kalshi:     {k['title']}")
        print(f"               {k['ticker']}")
        print(f"               YES: ${k['yes_ask']:.3f} | NO: ${k['no_ask']:.3f}")
        print(f"   Polymarket: {p['question']}")
        print(f"               YES: ${p['yes_price']:.3f} | NO: ${p['no_price']:.3f}")
        print(f"   Spread:     YES: ${match['spread']['yes']:.3f} | NO: ${match['spread']['no']:.3f}")

    # Show potential arbitrage opportunities
    arb_opportunities = [m for m in matches if m['spread']['yes'] > 0.02 or m['spread']['no'] > 0.02]

    print(f"\n" + "-" * 80)
    print(f"Potential arbitrage opportunities (spread > 2%): {len(arb_opportunities)}")

    if arb_opportunities:
        print("\nTop 3 arbitrage opportunities:")
        sorted_arb = sorted(arb_opportunities, key=lambda x: max(x['spread']['yes'], x['spread']['no']), reverse=True)

        for i, match in enumerate(sorted_arb[:3], 1):
            k = match['kalshi']
            p = match['polymarket']
            max_spread = max(match['spread']['yes'], match['spread']['no'])

            print(f"\n{i}. Max Spread: ${max_spread:.3f}")
            print(f"   {k['title']}")
            print(f"   Kalshi YES: ${k['yes_ask']:.3f} | Poly YES: ${p['yes_price']:.3f}")


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Main entry point"""
    import sys

    # Parse command-line arguments
    similarity_threshold = 0.60  # Default 60%
    output_file = 'matched_markets.json'

    if len(sys.argv) > 1:
        try:
            similarity_threshold = float(sys.argv[1])
            print(f"Using custom similarity threshold: {similarity_threshold:.0%}")
        except ValueError:
            print(f"Invalid threshold '{sys.argv[1]}', using default: 0.60")

    if len(sys.argv) > 2:
        output_file = sys.argv[2]

    # Find matches
    start_time = time.time()
    matches = find_matches(similarity_threshold=similarity_threshold)
    elapsed_time = time.time() - start_time

    # Export results
    export_matches(matches, output_file)

    # Print summary
    print_summary(matches)

    # Performance info
    print("\n" + "=" * 80)
    print(f"Total runtime: {elapsed_time:.1f} seconds")
    print(f"Output file: {output_file}")
    print("=" * 80)


if __name__ == '__main__':
    main()
