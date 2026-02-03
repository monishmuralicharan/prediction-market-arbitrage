#!/usr/bin/env python3
"""
Export TRUE binary markets (no submarkets/incremental values)
Categories: Tech & Science for Kalshi, Tech for Polymarket
"""
import json
import re
from datetime import datetime
from collections import defaultdict
from src.api.kalshi_client import KalshiClient
from src.api.polymarket_client import PolymarketClient


def is_incremental_market(title, ticker):
    """
    Detect if this is a submarket with incremental values
    Returns True if it's a submarket (should be excluded)
    """
    # Check for numeric thresholds/ranges in title
    threshold_patterns = [
        r'more than[\s$]*\d+',
        r'less than[\s$]*\d+',
        r'above[\s$]*\d+',
        r'below[\s$]*\d+',
        r'over[\s$]*\d+',
        r'under[\s$]*\d+',
        r'greater than[\s$]*\d+',
        r'higher than[\s$]*\d+',
        r'lower than[\s$]*\d+',
        r'\d+[\s,\.]*-[\s,\.]*\d+',  # ranges like "250,000-500,000"
        r'\d+,\d+',  # numbers with commas like "250,000"
        r'>\s*[\$]?\d+',
        r'<\s*[\$]?\d+',
        r'at least[\s$]*\d+',
        r'minimum[\s$]*\d+',
        r'maximum[\s$]*\d+',
    ]

    for pattern in threshold_patterns:
        if re.search(pattern, title.lower()):
            return True

    # Check ticker for threshold indicators (e.g., -T4, -T5, or long numbers)
    if re.search(r'-T?\d{4,}', ticker):  # Tickets with 4+ digit numbers are likely thresholds
        return True

    if re.search(r'-T\d+\.?\d*', ticker):
        return True

    return False


def group_by_base_event(markets):
    """
    Group markets by their base event to detect submarkets
    Returns dict of base_event -> [markets]
    """
    groups = defaultdict(list)

    for market in markets:
        # Extract base from ticker (remove threshold part)
        ticker = market.ticker
        # Remove patterns like -T4.5, -T5, etc.
        base = re.sub(r'-T\d+\.?\d*$', '', ticker)
        # Remove date patterns that might have thresholds
        base = re.sub(r'-\d{6,8}$', '', base)
        groups[base].append(market)

    return groups


def filter_true_binary_kalshi(markets):
    """
    Filter Kalshi markets to only true binary (no submarkets)
    """
    # Simply filter out any market with threshold patterns
    # This is more aggressive but cleaner
    true_binary = []
    for m in markets:
        if not is_incremental_market(m.title, m.ticker):
            true_binary.append(m)

    return true_binary


def filter_true_binary_polymarket(markets):
    """
    Filter Polymarket markets to only true binary (no submarkets)
    """
    # Group by similar questions (likely from same event)
    groups = defaultdict(list)

    for m in markets:
        # Create a base question by removing numbers
        base_q = re.sub(r'\d[\d,\.\-\s]*', '', m.question)
        base_q = re.sub(r'\s+', ' ', base_q).strip()
        groups[base_q].append(m)

    true_binary = []
    for base_q, group_markets in groups.items():
        if len(group_markets) == 1:
            # Only one market with this base question
            if not is_incremental_market(group_markets[0].question, ''):
                true_binary.append(group_markets[0])
        # else: multiple markets with similar questions, likely submarkets

    return true_binary


def export_true_binary():
    """Export true binary markets from tech/science categories"""
    print("=" * 80)
    print("EXPORTING TRUE BINARY MARKETS")
    print("Tech & Science (Kalshi) | Tech (Polymarket)")
    print("=" * 80)

    kalshi = KalshiClient()
    poly = PolymarketClient()

    # Step 1: Get Kalshi Tech & Science series
    print("\n1. Finding Kalshi Tech & Science series...")

    import requests
    url = f'{kalshi.base_url}/series'
    response = kalshi.session.get(url, params={'limit': 10000}, timeout=30)
    series_data = response.json()
    all_series = series_data.get('series', [])

    # Tech & Science keywords
    tech_keywords = ['tech', 'technology', 'ai', 'crypto', 'bitcoin', 'ethereum',
                     'layoff', 'startup', 'ipo', 'science', 'space', 'spacex',
                     'tesla', 'meta', 'google', 'apple', 'amazon', 'microsoft',
                     'recession', 'gdp']

    tech_series = []
    for series in all_series:
        ticker = series.get('ticker', '').lower()
        title = series.get('title', '').lower()

        if any(keyword in ticker or keyword in title for keyword in tech_keywords):
            tech_series.append(series.get('ticker'))

    print(f"   Found {len(tech_series)} tech/science series")

    # Fetch markets from tech series (limit to avoid rate limits)
    print("\n2. Fetching Kalshi tech/science markets...")
    kalshi_all = []
    for i, series_ticker in enumerate(tech_series[:50], 1):
        try:
            markets, _ = kalshi.get_markets(series_ticker=series_ticker, status='open', limit=100)

            if markets:
                for m in markets:
                    # Skip parlays
                    if m.raw_data.get('mve_selected_legs'):
                        continue
                    # Skip default prices
                    if (m.yes_ask == 0.0 and m.no_ask == 1.0) or (m.yes_ask == 1.0 and m.no_ask == 0.0):
                        continue
                    kalshi_all.append(m)

            if i % 10 == 0:
                print(f"   Processed {i} series, found {len(kalshi_all)} markets")

        except Exception as e:
            continue

    print(f"   Total markets fetched: {len(kalshi_all)}")

    # Filter to true binary
    print("\n3. Filtering for true binary markets (no submarkets)...")
    kalshi_binary = filter_true_binary_kalshi(kalshi_all)
    print(f"   True binary Kalshi markets: {len(kalshi_binary)}")

    # Step 2: Get Polymarket Tech markets
    print("\n4. Fetching Polymarket tech markets...")
    poly_all = poly.get_all_markets(closed=False, max_markets=1000)

    # Filter for tech keywords
    tech_keywords_poly = ['tech', 'technology', 'ai', 'crypto', 'bitcoin', 'ethereum',
                         'layoff', 'startup', 'ipo', 'spacex', 'tesla', 'meta',
                         'google', 'apple', 'amazon', 'microsoft', 'openai', 'chatgpt']

    poly_tech = []
    for m in poly_all:
        question_lower = m.question.lower()
        if any(keyword in question_lower for keyword in tech_keywords_poly):
            poly_tech.append(m)

    print(f"   Total tech markets: {len(poly_tech)}")

    # Filter to true binary
    print("\n5. Filtering for true binary markets (no submarkets)...")
    poly_binary = filter_true_binary_polymarket(poly_tech)
    print(f"   True binary Polymarket markets: {len(poly_binary)}")

    # Export
    print("\n6. Exporting...")

    kalshi_data = []
    for m in kalshi_binary:
        kalshi_data.append({
            "ticker": m.ticker,
            "title": m.title,
            "yes_bid": m.yes_bid,
            "yes_ask": m.yes_ask,
            "no_bid": m.no_bid,
            "no_ask": m.no_ask,
            "volume": m.volume,
            "close_time": m.close_time.isoformat() if m.close_time else None
        })

    poly_data = []
    for m in poly_binary:
        poly_data.append({
            "condition_id": m.condition_id,
            "question": m.question,
            "outcomes": m.outcomes,
            "liquidity": m.liquidity,
            "end_date": m.end_date.isoformat() if m.end_date else None
        })

    output = {
        "exported_at": datetime.now().isoformat(),
        "filter": "true_binary_only",
        "categories": {
            "kalshi": "Tech & Science",
            "polymarket": "Tech"
        },
        "kalshi": {
            "total": len(kalshi_data),
            "markets": kalshi_data
        },
        "polymarket": {
            "total": len(poly_data),
            "markets": poly_data
        }
    }

    with open("true-binary-tech-markets.json", "w") as f:
        json.dump(output, f, indent=2)

    print(f"   ✓ Saved to true-binary-tech-markets.json")

    # Show samples
    print("\n" + "=" * 80)
    print("SAMPLE TRUE BINARY MARKETS")
    print("=" * 80)

    print("\nKALSHI (Tech & Science):")
    for m in kalshi_data[:5]:
        print(f"\n  {m['title']}")
        print(f"    Ticker: {m['ticker']}")
        print(f"    YES: ${m['yes_ask']:.3f} | NO: ${m['no_bid']:.3f}")

    print("\n\nPOLYMARKET (Tech):")
    for m in poly_data[:5]:
        print(f"\n  {m['question']}")

    print("\n" + "=" * 80)
    print(f"Kalshi: {len(kalshi_data)} true binary markets")
    print(f"Polymarket: {len(poly_data)} true binary markets")
    print("Output: true-binary-tech-markets.json")
    print("=" * 80)

    return len(kalshi_data), len(poly_data)


if __name__ == '__main__':
    export_true_binary()
