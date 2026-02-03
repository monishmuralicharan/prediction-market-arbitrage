"""
Market data models
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict
from enum import Enum


class MarketStatus(Enum):
    """Market status enum"""
    OPEN = "open"
    CLOSED = "closed"
    SETTLED = "settled"


@dataclass
class KalshiMarket:
    """Kalshi market data model"""
    ticker: str
    title: str
    close_time: datetime
    status: str

    # Pricing (in dollars 0.00-1.00)
    yes_bid: float = 0.0
    yes_ask: float = 0.0
    no_bid: float = 0.0
    no_ask: float = 0.0

    # Metadata
    category: Optional[str] = None
    volume: int = 0
    open_interest: int = 0

    # Raw API response
    raw_data: Dict = field(default_factory=dict, repr=False)

    @property
    def best_yes_price(self) -> float:
        """Best price to BUY Yes (ask price)"""
        return self.yes_ask

    @property
    def best_no_price(self) -> float:
        """Best price to BUY No (ask price)"""
        return self.no_ask

    @property
    def spread(self) -> float:
        """Bid-ask spread for Yes"""
        return self.yes_ask - self.yes_bid

    @property
    def is_open(self) -> bool:
        """Check if market is open for trading"""
        return self.status == MarketStatus.OPEN.value

    @property
    def time_to_close(self) -> float:
        """Time remaining until market closes (in hours)"""
        if self.close_time:
            delta = self.close_time - datetime.now()
            return delta.total_seconds() / 3600
        return 0.0

    @classmethod
    def from_api_response(cls, data: Dict) -> 'KalshiMarket':
        """Create KalshiMarket from API response"""
        # Parse close time
        close_time = None
        if 'close_time' in data:
            close_time = datetime.fromisoformat(data['close_time'].replace('Z', '+00:00'))

        # Convert prices from cents to dollars
        yes_bid = data.get('yes_bid', 0) / 100.0 if data.get('yes_bid') else 0.0
        yes_ask = data.get('yes_ask', 0) / 100.0 if data.get('yes_ask') else 0.0
        no_bid = data.get('no_bid', 0) / 100.0 if data.get('no_bid') else 0.0
        no_ask = data.get('no_ask', 0) / 100.0 if data.get('no_ask') else 0.0

        return cls(
            ticker=data.get('ticker', ''),
            title=data.get('title', ''),
            close_time=close_time,
            status=data.get('status', 'open'),
            yes_bid=yes_bid,
            yes_ask=yes_ask,
            no_bid=no_bid,
            no_ask=no_ask,
            category=data.get('category'),
            volume=data.get('volume', 0),
            open_interest=data.get('open_interest', 0),
            raw_data=data
        )

    def __repr__(self):
        return f"KalshiMarket(ticker={self.ticker}, yes={self.yes_ask:.3f}, no={self.no_ask:.3f})"


@dataclass
class PolymarketMarket:
    """Polymarket market data model"""
    condition_id: str
    question: str
    end_date: datetime
    active: bool

    # Outcomes and tokens
    outcomes: List[str] = field(default_factory=list)
    tokens: List[Dict[str, str]] = field(default_factory=list)

    # Pricing (in dollars 0.00-1.00)
    prices: Dict[str, float] = field(default_factory=dict)  # {"Yes": 0.65, "No": 0.35}

    # Metadata
    tags: List[str] = field(default_factory=list)
    volume: float = 0.0
    liquidity: float = 0.0

    # Raw API response
    raw_data: Dict = field(default_factory=dict, repr=False)

    @property
    def yes_price(self) -> float:
        """Get Yes price"""
        return self.prices.get('Yes', 0.0)

    @property
    def no_price(self) -> float:
        """Get No price"""
        return self.prices.get('No', 0.0)

    @property
    def is_binary(self) -> bool:
        """Check if this is a binary market"""
        return len(self.outcomes) == 2

    @property
    def time_to_close(self) -> float:
        """Time remaining until market closes (in hours)"""
        if self.end_date:
            delta = self.end_date - datetime.now()
            return delta.total_seconds() / 3600
        return 0.0

    def get_token_id(self, outcome: str) -> Optional[str]:
        """Get token ID for a specific outcome"""
        for token in self.tokens:
            if token.get('outcome') == outcome:
                return token.get('token_id')
        return None

    @classmethod
    def from_api_response(cls, data: Dict) -> 'PolymarketMarket':
        """Create PolymarketMarket from API response"""
        # Parse end date (try multiple field names)
        end_date = None
        if 'end_date_iso' in data:
            end_date = datetime.fromisoformat(data['end_date_iso'].replace('Z', '+00:00'))
        elif 'endDate' in data:
            try:
                end_date = datetime.fromisoformat(data['endDate'].replace('Z', '+00:00'))
            except:
                pass

        # Extract outcomes
        outcomes_raw = data.get('outcomes', ['Yes', 'No'])

        # Handle case where outcomes is a string (e.g., '["Yes", "No"]')
        if isinstance(outcomes_raw, str):
            import json
            try:
                outcomes = json.loads(outcomes_raw)
            except:
                outcomes = ['Yes', 'No']  # fallback
        else:
            outcomes = outcomes_raw

        # Extract tokens
        tokens = []
        if 'tokens' in data:
            for token_data in data['tokens']:
                tokens.append({
                    'outcome': token_data.get('outcome'),
                    'token_id': token_data.get('token_id')
                })

        # Extract prices from multiple possible fields
        prices = {}

        # Try 'outcome_prices' first (CLOB API format)
        if 'outcome_prices' in data:
            if isinstance(data['outcome_prices'], list):
                for i, outcome in enumerate(outcomes):
                    if i < len(data['outcome_prices']):
                        prices[outcome] = float(data['outcome_prices'][i])
            elif isinstance(data['outcome_prices'], str):
                prices[outcomes[0]] = float(data['outcome_prices'])

        # Try 'outcomePrices' (Gamma API format - JSON string)
        elif 'outcomePrices' in data:
            import json
            try:
                if isinstance(data['outcomePrices'], str):
                    price_list = json.loads(data['outcomePrices'])
                    for i, outcome in enumerate(outcomes):
                        if i < len(price_list):
                            prices[outcome] = float(price_list[i])
                elif isinstance(data['outcomePrices'], list):
                    for i, outcome in enumerate(outcomes):
                        if i < len(data['outcomePrices']):
                            prices[outcome] = float(data['outcomePrices'][i])
            except (json.JSONDecodeError, ValueError, TypeError):
                pass  # Fall back to empty prices

        return cls(
            condition_id=data.get('condition_id') or data.get('conditionId', ''),
            question=data.get('question', ''),
            end_date=end_date,
            active=data.get('active', True),
            outcomes=outcomes,
            tokens=tokens,
            prices=prices,
            tags=data.get('tags', []),
            volume=float(data.get('volume', 0)),
            liquidity=float(data.get('liquidity', 0)),
            raw_data=data
        )

    def __repr__(self):
        return f"PolymarketMarket(id={self.condition_id[:8]}..., yes={self.yes_price:.3f}, no={self.no_price:.3f})"


@dataclass
class Market:
    """Unified market representation"""
    platform: str  # 'kalshi' or 'polymarket'
    market_id: str
    title: str
    close_time: datetime
    yes_price: float
    no_price: float

    # Original market object
    original: object = None

    @classmethod
    def from_kalshi(cls, kalshi_market: KalshiMarket) -> 'Market':
        """Create unified Market from KalshiMarket"""
        return cls(
            platform='kalshi',
            market_id=kalshi_market.ticker,
            title=kalshi_market.title,
            close_time=kalshi_market.close_time,
            yes_price=kalshi_market.best_yes_price,
            no_price=kalshi_market.best_no_price,
            original=kalshi_market
        )

    @classmethod
    def from_polymarket(cls, poly_market: PolymarketMarket) -> 'Market':
        """Create unified Market from PolymarketMarket"""
        return cls(
            platform='polymarket',
            market_id=poly_market.condition_id,
            title=poly_market.question,
            close_time=poly_market.end_date,
            yes_price=poly_market.yes_price,
            no_price=poly_market.no_price,
            original=poly_market
        )
