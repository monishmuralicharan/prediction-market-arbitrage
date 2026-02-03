#!/usr/bin/env python3
"""
Export true binary tech markets
Kalshi: Specific tech/science series
Polymarket: Filtered tech markets (no sports)
"""
import json
from datetime import datetime
from src.api.kalshi_client import KalshiClient
from src.api.polymarket_client import PolymarketClient


def export_tech_final():
    """Export clean tech markets"""
    print("=" * 80)
    print("EXPORTING TRUE BINARY TECH MARKETS")
    print("=" * 80)

    kalshi = KalshiClient()
    poly = PolymarketClient()

    # Kalshi: Use specific tech/science series
    print("\n1. Fetching Kalshi tech/science markets...")

    kalshi_series = [
        'KXRECSSNBER',  # Recession
        'KXLAYOFFSYINFO',  # Yahoo layoffs
        'KXTECHLAYOFF',  # Tech layoffs
        'CHINAUSGDP',  # China GDP
        'KXCRYPTO',  # Crypto
        'KXBITCOIN',  # Bitcoin
        'KXETHEREUM',  # Ethereum
        'KXAI',  # AI
        'KXOPENAI',  # OpenAI
        'KXMETA',  # Meta
        'KXGOOGLE',  # Google
        'KXAPPLE',  # Apple
        'KXTESLA',  # Tesla
        'KXSPACEX',  # SpaceX
    ]

    kalshi_markets = []
    for series in kalshi_series:
        try:
            markets, _ = kalshi.get_markets(series_ticker=series, status='open', limit=50)
            for m in markets:
                # Skip default prices
                if (m.yes_ask == 0.0 and m.no_ask == 1.0) or (m.yes_ask == 1.0 and m.no_ask == 0.0):
                    continue
                kalshi_markets.append(m)
        except:
            continue

    print(f"   Found {len(kalshi_markets)} Kalshi markets")

    # Polymarket: Better tech filtering
    print("\n2. Fetching Polymarket tech markets...")
    poly_all = poly.get_all_markets(closed=False, max_markets=1000)

    # Tech keywords (more specific)
    tech_keywords = ['openai', 'chatgpt', 'ai', 'artificial intelligence', 'bitcoin',
                    'ethereum', 'crypto', 'blockchain', 'tesla', 'spacex', 'meta',
                    'google', 'apple', 'microsoft', 'amazon', 'nvidia', 'amd',
                    'layoff', 'tech company', 'startup', 'ipo', 'valuation']

    # Anti-keywords (exclude these)
    exclude_keywords = ['fifa', 'world cup', 'nba', 'nfl', 'soccer', 'football',
                       'baseball', 'hockey', 'olympics', 'sports', 'game', 'match',
                       'super bowl', 'championship']

    poly_tech = []
    for m in poly_all:
        question_lower = m.question.lower()

        # Must have tech keyword
        has_tech = any(keyword in question_lower for keyword in tech_keywords)

        # Must NOT have exclude keyword
        has_exclude = any(keyword in question_lower for keyword in exclude_keywords)

        if has_tech and not has_exclude:
            poly_tech.append(m)

    print(f"   Found {len(poly_tech)} Polymarket tech markets")

    # Export
    print("\n3. Exporting...")

    kalshi_data = []
    for m in kalshi_markets:
        kalshi_data.append({
            "ticker": m.ticker,
            "title": m.title,
            "yes_bid": m.yes_bid,
            "yes_ask": m.yes_ask,
            "no_bid": m.no_bid,
            "no_ask": m.no_ask,
            "volume": m.volume,
            "liquidity": m.raw_data.get("liquidity_dollars"),
            "close_time": m.close_time.isoformat() if m.close_time else None
        })

    poly_data = []
    for m in poly_tech:
        poly_data.append({
            "condition_id": m.condition_id,
            "question": m.question,
            "outcomes": m.outcomes,
            "liquidity": m.liquidity,
            "volume": m.volume,
            "end_date": m.end_date.isoformat() if m.end_date else None
        })

    output = {
        "exported_at": datetime.now().isoformat(),
        "description": "True binary tech markets (no submarkets)",
        "kalshi": {
            "total": len(kalshi_data),
            "markets": kalshi_data
        },
        "polymarket": {
            "total": len(poly_data),
            "markets": poly_data
        }
    }

    with open("tech-markets.json", "w") as f:
        json.dump(output, f, indent=2)

    print(f"   ✓ Saved to tech-markets.json")

    # Show samples
    print("\n" + "=" * 80)
    print("SAMPLE TECH MARKETS")
    print("=" * 80)

    print("\nKALSHI:")
    for m in kalshi_data[:10]:
        print(f"\n  {m['title']}")
        print(f"    YES: ${m['yes_ask']:.3f} | NO: ${m['no_bid']:.3f}")
        print(f"    Volume: ${m['volume']:,.0f}")

    print("\n\nPOLYMARKET:")
    for m in poly_data[:10]:
        print(f"\n  {m['question']}")
        print(f"    Liquidity: ${m['liquidity']:,.0f}")

    print("\n" + "=" * 80)
    print(f"Kalshi: {len(kalshi_data)} markets")
    print(f"Polymarket: {len(poly_data)} markets")
    print("Output: tech-markets.json")
    print("=" * 80)


if __name__ == '__main__':
    export_tech_final()
