"""
Polymarket API Client
"""
import requests
from typing import List, Optional, Dict
from datetime import datetime

from config import config
from src.models.market import PolymarketMarket


class PolymarketClient:
    """Client for interacting with Polymarket API"""

    def __init__(self, private_key: str = None, rpc_url: str = None):
        """
        Initialize Polymarket client

        Args:
            private_key: Ethereum wallet private key (for trading)
            rpc_url: Polygon RPC URL
        """
        self.private_key = private_key or config.POLYMARKET_PRIVATE_KEY
        self.rpc_url = rpc_url or config.POLYMARKET_RPC_URL

        # API endpoints
        self.clob_url = config.POLYMARKET_CLOB_URL
        self.gamma_url = config.POLYMARKET_GAMMA_URL

        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json'
        })

        print("Polymarket client initialized")

    def get_all_markets(self, closed: bool = False, max_markets: int = 10000) -> List[PolymarketMarket]:
        """
        Get ALL markets using pagination (without CLOB price data)

        Args:
            closed: Include closed markets
            max_markets: Maximum markets to fetch

        Returns:
            List of all PolymarketMarket objects
        """
        all_markets = []
        offset = 0
        batch_size = 100

        print(f"Fetching all Polymarket markets (this may take a moment)...")

        while len(all_markets) < max_markets:
            batch = self.get_markets(closed=closed, limit=batch_size, offset=offset)

            if not batch:
                break

            all_markets.extend(batch)
            print(f"  Fetched {len(all_markets)} markets so far...")

            if len(batch) < batch_size:
                break

            offset += batch_size

        print(f"✓ Fetched {len(all_markets)} total Polymarket markets")
        return all_markets

    def get_markets(self, closed: bool = False, limit: int = 100, offset: int = 0,
                    fetch_prices: bool = False) -> List[PolymarketMarket]:
        """
        Get markets from Gamma API (lightweight - no CLOB prices by default)

        Args:
            closed: Include closed markets
            limit: Maximum number of markets
            offset: Pagination offset
            fetch_prices: Whether to fetch CLOB prices (slower, only do for matched markets)

        Returns:
            List of PolymarketMarket objects
        """
        url = f'{self.gamma_url}/markets'

        params = {
            'closed': str(closed).lower(),
            'limit': limit,
            'offset': offset
        }

        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()

            # Check if data is a list
            if not isinstance(data, list):
                print(f"✗ Unexpected response format: {type(data)}")
                return []

            markets = []

            # Only fetch CLOB prices if requested (expensive operation)
            price_map = {}
            if fetch_prices:
                markets_with_prices = self._get_markets_with_prices()
                price_map = {m['condition_id']: m for m in markets_with_prices if isinstance(m, dict)}

            for market_data in data:
                # Skip if not a dict
                if not isinstance(market_data, dict):
                    continue

                try:
                    # Enhance with price data if we fetched it
                    if fetch_prices:
                        condition_id = market_data.get('condition_id')
                        if condition_id and condition_id in price_map:
                            price_data = price_map[condition_id]
                            market_data['outcome_prices'] = price_data.get('outcome_prices', [])
                            market_data['tokens'] = price_data.get('tokens', [])

                    market = PolymarketMarket.from_api_response(market_data)
                    markets.append(market)
                except Exception as e:
                    # Skip markets that fail to parse
                    continue

            if not fetch_prices:
                print(f"✓ Retrieved {len(markets)} Polymarket markets (titles only, no prices)")
            else:
                print(f"✓ Retrieved {len(markets)} Polymarket markets (with prices)")
            return markets

        except requests.exceptions.RequestException as e:
            print(f"✗ Error fetching Polymarket markets: {e}")
            return []
        except Exception as e:
            print(f"✗ Unexpected error: {e}")
            return []

    def _get_markets_with_prices(self) -> List[Dict]:
        """Get markets with current prices from CLOB API"""
        url = f'{self.clob_url}/markets'

        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            data = response.json()

            # Handle both old and new response formats
            if isinstance(data, dict) and 'data' in data:
                # New format: {"data": [...], "next_cursor": ...}
                market_list = data.get('data', [])
            elif isinstance(data, list):
                # Old format: just a list
                market_list = data
            else:
                print(f"Warning: Unexpected CLOB markets response format: {type(data)}")
                return []

            # Parse the response
            markets = []
            for market_data in market_list:
                # Skip if not a dict
                if not isinstance(market_data, dict):
                    continue

                # Extract condition_id and prices
                condition_id = market_data.get('condition_id')
                if not condition_id:
                    continue

                tokens = market_data.get('tokens', [])
                if not isinstance(tokens, list):
                    continue

                # Get outcome prices
                outcome_prices = []
                token_list = []

                for token in tokens:
                    if not isinstance(token, dict):
                        continue

                    outcome = token.get('outcome')
                    token_id = token.get('token_id')
                    price = token.get('price', 0)

                    try:
                        price_float = float(price) if price else 0.0
                    except (ValueError, TypeError):
                        price_float = 0.0

                    outcome_prices.append(price_float)
                    token_list.append({
                        'outcome': outcome,
                        'token_id': token_id
                    })

                markets.append({
                    'condition_id': condition_id,
                    'outcome_prices': outcome_prices,
                    'tokens': token_list
                })

            return markets

        except requests.exceptions.RequestException as e:
            print(f"Warning: Could not fetch prices from CLOB: {e}")
            return []
        except Exception as e:
            print(f"Warning: Unexpected error fetching CLOB prices: {e}")
            return []

    def get_market(self, condition_id: str) -> Optional[PolymarketMarket]:
        """
        Get a specific market by condition ID

        Args:
            condition_id: Market condition ID

        Returns:
            PolymarketMarket object or None
        """
        url = f'{self.gamma_url}/markets/{condition_id}'

        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            data = response.json()

            if not isinstance(data, dict):
                print(f"✗ Unexpected response format for market {condition_id}")
                return None

            # Get current prices
            markets_with_prices = self._get_markets_with_prices()
            price_data = next((m for m in markets_with_prices if isinstance(m, dict) and m.get('condition_id') == condition_id), None)

            if price_data:
                data['outcome_prices'] = price_data.get('outcome_prices', [])
                data['tokens'] = price_data.get('tokens', [])

            market = PolymarketMarket.from_api_response(data)
            return market

        except requests.exceptions.RequestException as e:
            print(f"✗ Error fetching market {condition_id}: {e}")
            return None
        except Exception as e:
            print(f"✗ Unexpected error: {e}")
            return None

    def get_orderbook(self, token_id: str) -> Optional[Dict]:
        """
        Get orderbook for a specific outcome token

        Args:
            token_id: Token ID for the outcome

        Returns:
            Orderbook with bids and asks
        """
        url = f'{self.clob_url}/book'
        params = {'token_id': token_id}

        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            return {
                'bids': data.get('bids', []),
                'asks': data.get('asks', [])
            }

        except requests.exceptions.RequestException as e:
            print(f"✗ Error fetching orderbook for {token_id}: {e}")
            return None

    def search_markets(self, query: str, limit: int = 10) -> List[PolymarketMarket]:
        """
        Search markets by query string

        Args:
            query: Search query
            limit: Maximum results

        Returns:
            List of matching markets
        """
        markets = self.get_markets(limit=1000)

        # Filter markets by query
        results = []
        query_lower = query.lower()

        for market in markets:
            if query_lower in market.question.lower():
                results.append(market)
                if len(results) >= limit:
                    break

        return results

    def stream_markets(self, interval: int = 5) -> List[PolymarketMarket]:
        """
        Stream market data at regular intervals

        Args:
            interval: Update interval in seconds

        Yields:
            List of updated PolymarketMarket objects
        """
        import time

        while True:
            markets = self.get_markets()
            yield markets
            time.sleep(interval)

    def test_connection(self) -> bool:
        """Test API connection"""
        try:
            markets = self.get_markets(limit=1)
            if markets:
                print(f"✓ Polymarket connection test successful")
                return True
            else:
                print(f"✗ Polymarket connection test failed: No markets returned")
                return False
        except Exception as e:
            print(f"✗ Polymarket connection test failed: {e}")
            return False


if __name__ == '__main__':
    # Test the client
    client = PolymarketClient()

    # Test connection
    if client.test_connection():
        # Get some markets
        markets = client.get_markets(limit=5)
        print(f"\nSample markets:")
        for market in markets[:3]:
            print(f"  {market.question}")
            print(f"    YES: ${market.yes_price:.3f} | NO: ${market.no_price:.3f}")
