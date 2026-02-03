# Kalshi API Integration

## Overview
Kalshi is a regulated prediction market platform in the US. The API provides RESTful endpoints for market data and trading.

## API Documentation
- Base URL: `https://api.elections.kalshi.com` (prod) or `https://demo-api.kalshi.co` (demo)
- Documentation: https://trading-api.readme.io/reference/getting-started

## Authentication

### API Key Setup
1. Create account on Kalshi
2. Generate API key from account settings
3. Store credentials securely:
   - `KALSHI_API_KEY`
   - `KALSHI_API_SECRET`

### Authentication Method
- Uses API key + secret for signing requests
- Header: `Authorization: Bearer <token>`

## Key Endpoints

### 1. Get All Markets
```
GET /v1/markets
```

**Purpose**: Fetch all available markets

**Response Fields**:
- `ticker` - Unique market identifier
- `title` - Market description
- `yes_bid` - Current highest bid for YES
- `yes_ask` - Current lowest ask for YES
- `no_bid` - Current highest bid for NO
- `no_ask` - Current lowest ask for NO
- `close_time` - Market close timestamp
- `status` - Market status (open, closed, settled)
- `volume` - Trading volume

**Query Parameters**:
- `status` - Market status filter (default: 'open' for tradeable markets only)
  - `'open'` - Active/tradeable markets (recommended)
  - `'closed'` - Closed markets
  - `'settled'` - Settled markets
  - `null` - All markets including non-tradeable
- `series_ticker` - Filter by market series
- `limit` - Number of results per page (default: 1000)
- `cursor` - Pagination cursor

### 2. Get Market Details
```
GET /v1/markets/{ticker}
```

**Purpose**: Get detailed information about a specific market

**Response Includes**:
- Full market metadata
- Current orderbook summary
- Settlement rules
- Category tags

### 3. Get Orderbook
```
GET /v1/markets/{ticker}/orderbook
```

**Purpose**: Get full orderbook depth

**Response**:
- `yes` - Array of YES orders `[{price, quantity}]`
- `no` - Array of NO orders `[{price, quantity}]`

### 4. Place Order
```
POST /v1/orders
```

**Request Body**:
```json
{
  "ticker": "MARKET-TICKER",
  "client_order_id": "unique-id",
  "side": "yes",
  "action": "buy",
  "count": 10,
  "type": "limit",
  "yes_price": 65,
  "expiration_ts": 1234567890
}
```

**Fields**:
- `side` - "yes" or "no"
- `action` - "buy" or "sell"
- `count` - Number of contracts
- `type` - "limit" or "market"
- `yes_price` - Price in cents (for limit orders)

### 5. Get Orders
```
GET /v1/orders
```

**Purpose**: Get user's orders

**Query Parameters**:
- `ticker` - Filter by market
- `status` - Filter by status (resting, canceled, executed)

### 6. Cancel Order
```
DELETE /v1/orders/{order_id}
```

**Purpose**: Cancel an existing order

## Rate Limits
- 10 requests per second per API key
- 100 requests per minute for market data
- 20 requests per minute for trading endpoints

## Price Format
- All prices in **cents** (0-100)
- 65 = $0.65 = 65% probability

## Market Status Values

### Filter Parameters (Request)
When making API requests, use these status values in the `status` parameter:
- `open` - Returns active/tradeable markets
- `closed` - Returns closed markets
- `settled` - Returns settled markets
- `unopened` - Returns unopened markets
- `null` / omit - Returns all markets (including non-tradeable)

### Response Status Values
The API returns different status values in responses:
- `active` - Currently tradeable (matches filter='open')
- `initialized` - Created but not yet tradeable (no real prices)
- `closed` - No longer accepting trades
- `settled` / `finalized` - Completed markets

**Important:** To get only tradeable markets, filter with `status='open'` which returns markets with response `status='active'`.

### Status Lifecycle
```
initialized → active → closed → settled → finalized
    ↑                                         ↓
    └─────────── (non-tradeable) ────────────┘
```

**Note:** Markets with `status='initialized'` often have default prices (yes_ask=0.0, no_ask=1.0) and should be filtered out for trading operations.

## Implementation Requirements

### Market Data Fetcher
```python
class KalshiClient:
    def __init__(self, api_key, api_secret, environment='prod')
    def get_all_markets(self, status='open') -> List[Market]
    def get_market(self, ticker) -> Market
    def get_orderbook(self, ticker) -> Orderbook
```

### Order Manager
```python
class KalshiOrderManager:
    def place_order(self, ticker, side, action, count, price) -> Order
    def cancel_order(self, order_id) -> bool
    def get_orders(self, ticker=None) -> List[Order]
    def get_positions(self) -> List[Position]
```

## Error Handling

### Common Errors
- `401` - Authentication failed
- `429` - Rate limit exceeded
- `400` - Invalid request parameters
- `404` - Market not found
- `503` - Service unavailable

### Retry Strategy
- Exponential backoff for 5xx errors
- No retry for 4xx errors (except 429)
- Max 3 retries with 1s, 2s, 4s delays

## Data Model

```python
@dataclass
class KalshiMarket:
    ticker: str
    title: str
    yes_bid: float  # 0-100
    yes_ask: float  # 0-100
    no_bid: float   # 0-100
    no_ask: float   # 0-100
    close_time: datetime
    status: str
    volume: int
    category: str

    @property
    def best_yes_price(self) -> float:
        """Return best available YES price for buying"""
        return self.yes_ask

    @property
    def best_no_price(self) -> float:
        """Return best available NO price for buying"""
        return self.no_ask
```

## Testing Considerations
- Use demo environment for testing
- Test order placement with small amounts
- Verify authentication handling
- Test rate limit handling
- Mock API responses for unit tests
