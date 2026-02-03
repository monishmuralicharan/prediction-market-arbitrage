"""
Kalshi API Client
Based on official docs: https://docs.kalshi.com/getting_started/quick_start_market_data
"""
import requests
from typing import List, Optional, Dict
from datetime import datetime

from config import config
from src.models.market import KalshiMarket


class KalshiClient:
    """Client for interacting with Kalshi API"""

    def __init__(self, api_key: str = None, api_secret: str = None):
        """
        Initialize Kalshi client

        Args:
            api_key: Kalshi API key (optional - not needed for market data)
            api_secret: Kalshi API secret (optional - not needed for market data)
        """
        self.api_key = api_key or config.KALSHI_API_KEY
        self.api_secret = api_secret or config.KALSHI_API_SECRET

        # Base URL - same for all environments (no separate demo)
        self.base_url = 'https://api.elections.kalshi.com/trade-api/v2'

        self.session = requests.Session()
        self.session.headers.update({
            'Accept': 'application/json'
        })

        print(f"Kalshi client initialized")
        print(f"  Base URL: {self.base_url}")
        print(f"  Note: Authentication not required for market data")

    def get_all_markets(self, status: str = 'open', max_markets: int = 10000) -> List[KalshiMarket]:
        """
        Get ALL markets using cursor-based pagination

        Args:
            status: Market status filter
                - 'open' (default): Active/tradeable markets (API returns status='active')
                - 'closed': Closed markets
                - 'settled': Settled markets
                - None: All markets (including non-tradeable)
            max_markets: Maximum markets to fetch

        Returns:
            List of all KalshiMarket objects
        """
        all_markets = []
        cursor = None
        page = 0

        print(f"Fetching all Kalshi markets (using pagination)...")

        while len(all_markets) < max_markets:
            page += 1
            batch, next_cursor = self.get_markets(status=status, limit=1000, cursor=cursor)

            if not batch:
                break

            all_markets.extend(batch)
            print(f"  Page {page}: {len(batch)} markets (total: {len(all_markets)})")

            # Check if there's more data
            if not next_cursor:
                break

            cursor = next_cursor

        print(f"✓ Fetched {len(all_markets)} total Kalshi markets across {page} pages")
        return all_markets

    def get_markets(self, series_ticker: str = None, status: str = 'open',
                    limit: int = 1000, cursor: str = None):
        """
        Get markets

        Args:
            series_ticker: Filter by series (optional)
            status: Market status filter
                - 'open' (default): Active/tradeable markets (API returns status='active')
                - 'closed': Closed markets
                - 'settled': Settled markets
                - None: All markets (including non-tradeable)
            limit: Maximum number of markets (default 1000)
            cursor: Pagination cursor (optional)

        Returns:
            Tuple of (List of KalshiMarket objects, next cursor)
        """
        url = f'{self.base_url}/markets'

        params = {
            'limit': limit
        }

        # Only add status filter if specified
        if status:
            params['status'] = status

        if series_ticker:
            params['series_ticker'] = series_ticker

        if cursor:
            params['cursor'] = cursor

        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            markets = []

            for market_data in data.get('markets', []):
                try:
                    market = KalshiMarket.from_api_response(market_data)
                    markets.append(market)
                except Exception as e:
                    # Skip markets that fail to parse
                    continue

            # Return markets and cursor for pagination
            cursor = data.get('cursor')

            if not cursor:
                print(f"✓ Retrieved {len(markets)} Kalshi markets")

            return markets, cursor

        except requests.exceptions.RequestException as e:
            print(f"✗ Error fetching Kalshi markets: {e}")
            if hasattr(e, 'response') and e.response is not None:
                print(f"  Status: {e.response.status_code}")
                try:
                    error_data = e.response.json()
                    print(f"  Error: {error_data}")
                except:
                    print(f"  Response: {e.response.text[:200]}")
            return [], None

    def get_market(self, ticker: str) -> Optional[KalshiMarket]:
        """
        Get a specific market by ticker

        Args:
            ticker: Market ticker (e.g., 'KXHIGHNY-25JAN31-T6.5')

        Returns:
            KalshiMarket object or None
        """
        url = f'{self.base_url}/markets/{ticker}'

        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            data = response.json()
            market_data = data.get('market', data)
            market = KalshiMarket.from_api_response(market_data)

            return market

        except requests.exceptions.RequestException as e:
            print(f"✗ Error fetching market {ticker}: {e}")
            return None

    def get_event(self, event_ticker: str) -> Optional[Dict]:
        """
        Get event details

        Args:
            event_ticker: Event ticker

        Returns:
            Event data dictionary
        """
        url = f'{self.base_url}/events/{event_ticker}'

        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            data = response.json()
            return data.get('event', data)

        except requests.exceptions.RequestException as e:
            print(f"✗ Error fetching event {event_ticker}: {e}")
            return None

    def get_series(self, series_ticker: str) -> Optional[Dict]:
        """
        Get series information

        Args:
            series_ticker: Series ticker

        Returns:
            Series data dictionary
        """
        url = f'{self.base_url}/series/{series_ticker}'

        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            data = response.json()
            return data.get('series', data)

        except requests.exceptions.RequestException as e:
            print(f"✗ Error fetching series {series_ticker}: {e}")
            return None

    def get_orderbook(self, ticker: str) -> Optional[Dict]:
        """
        Get orderbook for a market

        Args:
            ticker: Market ticker

        Returns:
            Orderbook data with bids and asks
        """
        url = f'{self.base_url}/markets/{ticker}/orderbook'

        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            data = response.json()
            return data.get('orderbook', data)

        except requests.exceptions.RequestException as e:
            print(f"✗ Error fetching orderbook for {ticker}: {e}")
            return None

    def _is_tradeable(self, market: KalshiMarket) -> bool:
        """
        Check if market is actually tradeable

        Args:
            market: KalshiMarket object

        Returns:
            True if market is tradeable, False otherwise
        """
        # Primary: status must be 'active' in response
        if market.status != 'active':
            return False

        # Secondary: check for real prices (not defaults)
        # Non-tradeable markets often have default prices (0.0, 1.0)
        if market.yes_ask == 0.0 and market.no_ask == 1.0:
            return False

        return True

    def get_tradeable_markets(self,
                             exclude_parlays: bool = False,
                             min_liquidity: float = 0.0,
                             min_volume: float = 0.0,
                             max_markets: int = 10000) -> List[KalshiMarket]:
        """
        Get only tradeable markets with additional filters

        Args:
            exclude_parlays: Filter out multi-leg parlay markets
            min_liquidity: Minimum liquidity in dollars
            min_volume: Minimum 24h volume
            max_markets: Maximum markets to fetch

        Returns:
            List of filtered tradeable markets
        """
        # Start with open/active markets
        markets = self.get_all_markets(status='open', max_markets=max_markets)

        # Apply additional filters
        filtered = []
        for market in markets:
            # Must be actually tradeable
            if not self._is_tradeable(market):
                continue

            # Exclude parlays if requested
            if exclude_parlays and market.raw_data.get('mve_selected_legs'):
                continue

            # Check liquidity
            liquidity = float(market.raw_data.get('liquidity_dollars', '0'))
            if liquidity < min_liquidity:
                continue

            # Check volume
            if market.volume < min_volume:
                continue

            filtered.append(market)

        print(f"✓ Filtered to {len(filtered)} tradeable markets (from {len(markets)} open markets)")
        return filtered

    def stream_markets(self, status: str = 'open', interval: int = 5) -> List[KalshiMarket]:
        """
        Stream market data at regular intervals

        Args:
            status: Market status filter
            interval: Update interval in seconds

        Yields:
            List of updated KalshiMarket objects
        """
        import time

        while True:
            markets = self.get_markets(status=status)
            yield markets
            time.sleep(interval)

    def test_connection(self) -> bool:
        """Test API connection"""
        try:
            # Try to get markets
            markets = self.get_markets(limit=5)

            if markets:
                print(f"✓ Kalshi connection test successful")
                print(f"  Retrieved {len(markets)} sample markets")
                return True
            else:
                print(f"✗ Kalshi connection test failed: No markets returned")
                return False

        except Exception as e:
            print(f"✗ Kalshi connection test failed: {e}")
            return False


if __name__ == '__main__':
    # Test the client
    print("Testing Kalshi API Client")
    print("=" * 60)

    client = KalshiClient()

    # Test connection
    if client.test_connection():
        print()
        # Get some markets
        markets = client.get_markets(limit=5)
        print(f"\nSample markets:")
        for i, market in enumerate(markets[:3], 1):
            print(f"\n{i}. {market.ticker}")
            print(f"   {market.title}")
            print(f"   YES: ${market.best_yes_price:.3f} | NO: ${market.best_no_price:.3f}")
            print(f"   Status: {market.status}")
            print(f"   Closes: {market.close_time}")
