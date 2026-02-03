#!/usr/bin/env python3
"""
Test script to verify Kalshi and Polymarket API connections
"""
import sys
from config import config
from src.api.kalshi_client import KalshiClient
from src.api.polymarket_client import PolymarketClient


def test_connections():
    """Test both API connections"""
    print("=" * 60)
    print("TESTING API CONNECTIONS")
    print("=" * 60)
    print()

    # Display config
    config.display_config()
    print()

    # Test Kalshi
    print("Testing Kalshi connection...")
    print("-" * 60)
    kalshi_client = KalshiClient()
    kalshi_ok = kalshi_client.test_connection()
    print()

    if kalshi_ok:
        print("Fetching sample Kalshi markets...")
        markets = kalshi_client.get_markets(limit=3)
        for i, market in enumerate(markets, 1):
            print(f"\n{i}. {market.ticker}")
            print(f"   Title: {market.title}")
            print(f"   YES: ${market.best_yes_price:.3f} | NO: ${market.best_no_price:.3f}")
            print(f"   Closes: {market.close_time}")
    print()

    # Test Polymarket
    print("Testing Polymarket connection...")
    print("-" * 60)
    poly_client = PolymarketClient()
    poly_ok = poly_client.test_connection()
    print()

    if poly_ok:
        print("Fetching sample Polymarket markets...")
        markets = poly_client.get_markets(limit=3)
        for i, market in enumerate(markets, 1):
            print(f"\n{i}. {market.question}")
            print(f"   YES: ${market.yes_price:.3f} | NO: ${market.no_price:.3f}")
            print(f"   Closes: {market.end_date}")
    print()

    # Summary
    print("=" * 60)
    print("CONNECTION TEST SUMMARY")
    print("=" * 60)
    print(f"Kalshi:     {'✓ CONNECTED' if kalshi_ok else '✗ FAILED'}")
    print(f"Polymarket: {'✓ CONNECTED' if poly_ok else '✗ FAILED'}")
    print("=" * 60)

    if kalshi_ok and poly_ok:
        print("\n✓ All connections successful!")
        print("You're ready to start scanning for arbitrage opportunities.")
        return 0
    else:
        print("\n✗ Some connections failed.")
        print("Please check your .env file and API credentials.")
        return 1


if __name__ == '__main__':
    sys.exit(test_connections())
