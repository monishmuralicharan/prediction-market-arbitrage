# Polymarket API Integration

## Overview
Polymarket is a decentralized prediction market on Polygon blockchain. It uses a combination of REST API for market data and on-chain transactions for trading.

## API Components

### 1. CLOB (Central Limit Order Book) API
- Base URL: `https://clob.polymarket.com`
- Purpose: Market data and orderbook
- No authentication required for read operations

### 2. Gamma API (Market Data)
- Base URL: `https://gamma-api.polymarket.com`
- Purpose: Market metadata and historical data
- Public access

### 3. On-Chain Trading
- Network: Polygon (Chain ID: 137)
- DEX: Uses CTF Exchange contract
- Requires: Web3 wallet and USDC on Polygon

## Key Endpoints

### 1. Get All Markets
```
GET https://gamma-api.polymarket.com/markets
```

**Query Parameters**:
- `closed=false` - Get open markets only
- `limit=100` - Number of results
- `offset=0` - Pagination

**Response Fields**:
- `condition_id` - Unique market identifier
- `question` - Market question
- `outcomes` - Array of outcome names (usually ["Yes", "No"])
- `end_date_iso` - Market end date
- `active` - Market is active
- `closed` - Market is closed
- `tags` - Category tags

### 2. Get Market by ID
```
GET https://gamma-api.polymarket.com/markets/{condition_id}
```

**Purpose**: Get detailed market information

### 3. Get Orderbook
```
GET https://clob.polymarket.com/book?token_id={token_id}
```

**Purpose**: Get current orderbook for a specific outcome token

**Response**:
```json
{
  "bids": [
    {"price": "0.65", "size": "100"},
    {"price": "0.64", "size": "250"}
  ],
  "asks": [
    {"price": "0.66", "size": "150"},
    {"price": "0.67", "size": "200"}
  ]
}
```

### 4. Get Markets with Prices
```
GET https://clob.polymarket.com/markets
```

**Purpose**: Get markets with current pricing info

**Response Includes**:
- `tokens` - Array of outcome tokens with IDs
- `outcome_prices` - Current prices (as strings "0.XX")

### 5. Get Trades
```
GET https://clob.polymarket.com/trades?market={condition_id}
```

**Purpose**: Get recent trades for a market

## Trading Flow

### Setup
1. Create Web3 wallet (or import existing)
2. Fund wallet with USDC on Polygon
3. Approve USDC spending for CTF Exchange contract
4. Generate API credentials for CLOB

### Order Placement
Polymarket uses a hybrid model:
1. Create order off-chain via CLOB API
2. Sign order with wallet
3. Order matched by CLOB
4. Settlement occurs on-chain

**Steps**:
```python
# 1. Get orderbook to determine price
orderbook = get_orderbook(token_id)

# 2. Create order payload
order = {
    "market": condition_id,
    "token_id": token_id,
    "side": "BUY",  # or "SELL"
    "size": "10",
    "price": "0.65",
    "expiration": timestamp
}

# 3. Sign order with wallet
signature = sign_order(order, private_key)

# 4. Submit to CLOB
response = post_order(order, signature)
```

## Authentication (For Trading)

### API Key Generation
```
POST https://clob.polymarket.com/auth/api-key
```

**Body**:
```json
{
  "address": "0xYourWalletAddress",
  "signature": "signed_message",
  "timestamp": 1234567890
}
```

### Using API Key
- Header: `POLY_ADDRESS: your_address`
- Header: `POLY_SIGNATURE: signature`
- Header: `POLY_TIMESTAMP: timestamp`
- Header: `POLY_NONCE: nonce`
- Header: `POLY_API_KEY: api_key`

## Price Format
- All prices as **decimals** (0.00 - 1.00)
- 0.65 = $0.65 = 65% probability
- Contract size in USDC (e.g., "10" = $10)

## Token IDs
Each outcome has a unique token ID:
- Market has multiple outcomes (usually Yes/No)
- Each outcome is an ERC-1155 token
- Must map outcome name to token_id

**Example**:
- Market: "Will it rain tomorrow?"
- Yes token: `0x123abc...`
- No token: `0x456def...`

## Implementation Requirements

### Market Data Client
```python
class PolymarketClient:
    def __init__(self, private_key=None, rpc_url=None)
    def get_all_markets(self, closed=False) -> List[Market]
    def get_market(self, condition_id) -> Market
    def get_orderbook(self, token_id) -> Orderbook
    def get_market_prices(self, condition_id) -> Dict[str, float]
```

### Trading Client
```python
class PolymarketTrader:
    def __init__(self, private_key, rpc_url)
    def approve_usdc(self, amount) -> bool
    def place_order(self, token_id, side, size, price) -> Order
    def cancel_order(self, order_id) -> bool
    def get_orders(self) -> List[Order]
    def get_positions(self) -> List[Position]
```

## Smart Contracts

### Key Contracts (Polygon)
- **CTF Exchange**: Main trading contract
- **USDC**: `0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174`
- **Conditional Tokens**: `0x4D97DCd97eC945f40cF65F87097ACe5EA0476045`

### Web3 Setup
```python
from web3 import Web3

w3 = Web3(Web3.HTTPProvider('https://polygon-rpc.com'))
account = w3.eth.account.from_key(private_key)
```

## Rate Limits
- Market data: 100 requests per minute
- Trading API: 20 requests per minute
- No explicit limits on read-only endpoints

## Error Handling

### Common Errors
- `401` - Invalid authentication
- `400` - Invalid order parameters
- `429` - Rate limit exceeded
- Insufficient balance
- Slippage protection triggered

### Retry Strategy
- Retry 5xx errors with backoff
- Don't retry 4xx errors
- Re-fetch orderbook if price moved

## Data Model

```python
@dataclass
class PolymarketMarket:
    condition_id: str
    question: str
    outcomes: List[str]
    tokens: List[Dict[str, str]]  # [{outcome: "Yes", token_id: "0x..."}]
    end_date: datetime
    active: bool
    prices: Dict[str, float]  # {"Yes": 0.65, "No": 0.35}

    def get_token_id(self, outcome: str) -> str:
        """Get token ID for a specific outcome"""
        for token in self.tokens:
            if token['outcome'] == outcome:
                return token['token_id']
        raise ValueError(f"Outcome {outcome} not found")

    def get_best_price(self, outcome: str, side: str) -> float:
        """Get best price for buying/selling an outcome"""
        token_id = self.get_token_id(outcome)
        orderbook = self.get_orderbook(token_id)
        if side == 'buy':
            return float(orderbook['asks'][0]['price'])
        else:
            return float(orderbook['bids'][0]['price'])
```

## Testing Considerations
- Test on Mumbai testnet first
- Use small amounts for initial trades
- Verify USDC approval
- Test wallet signing
- Mock blockchain interactions in unit tests
- Monitor gas prices on Polygon
