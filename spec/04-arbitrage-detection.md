# Arbitrage Detection Engine

## Overview
The Arbitrage Detection Engine identifies profitable trading opportunities by analyzing price differences between matched markets on Kalshi and Polymarket.

## Arbitrage Theory

### Basic Principle
In efficient markets, the sum of complementary outcome probabilities equals 100%:
```
P(Yes) + P(No) = 1.00
```

When markets are inefficient, we can buy both outcomes for less than $1:
```
Price(Yes on Platform A) + Price(No on Platform B) < $1.00
```

This guarantees profit regardless of outcome.

## Arbitrage Types

### 1. Pure Arbitrage (Risk-Free)
Buy complementary positions where total cost < $1.00

**Example**:
- Kalshi: YES @ $0.58
- Polymarket: NO @ $0.40
- Total cost: $0.98
- Guaranteed payout: $1.00
- **Profit: $0.02 (2.04% ROI)**

### 2. Two-Way Arbitrage
Opportunities exist in both directions.

**Check both**:
- `Kalshi_Yes + Poly_No < 1.00`
- `Poly_Yes + Kalshi_No < 1.00`

### 3. No Arbitrage (Market Efficient)
```
Kalshi_Yes + Poly_No ≥ 1.00
AND
Poly_Yes + Kalshi_No ≥ 1.00
```

## Calculation Method

### Step 1: Get Best Prices
```python
def get_best_prices(kalshi_market, poly_market):
    """Get best executable prices from both platforms"""
    return {
        'kalshi_yes': kalshi_market.yes_ask,  # Price to BUY Yes
        'kalshi_no': kalshi_market.no_ask,    # Price to BUY No
        'poly_yes': poly_market.prices['Yes'],  # Price to BUY Yes
        'poly_no': poly_market.prices['No'],    # Price to BUY No
    }
```

### Step 2: Calculate Arbitrage
```python
@dataclass
class ArbitrageOpportunity:
    kalshi_market: KalshiMarket
    poly_market: PolymarketMarket

    # Strategy A: Buy Kalshi Yes + Poly No
    kalshi_yes_price: float
    poly_no_price: float
    strategy_a_cost: float
    strategy_a_profit: float
    strategy_a_roi: float

    # Strategy B: Buy Poly Yes + Kalshi No
    poly_yes_price: float
    kalshi_no_price: float
    strategy_b_cost: float
    strategy_b_profit: float
    strategy_b_roi: float

    # Best strategy
    best_strategy: str  # 'A' or 'B' or 'none'
    best_roi: float

    timestamp: datetime

def detect_arbitrage(kalshi_market, poly_market) -> Optional[ArbitrageOpportunity]:
    """Detect arbitrage opportunity between two markets"""

    prices = get_best_prices(kalshi_market, poly_market)

    # Strategy A: Kalshi Yes + Poly No
    cost_a = prices['kalshi_yes'] + prices['poly_no']
    profit_a = 1.00 - cost_a
    roi_a = profit_a / cost_a if cost_a > 0 else 0

    # Strategy B: Poly Yes + Kalshi No
    cost_b = prices['poly_yes'] + prices['kalshi_no']
    profit_b = 1.00 - cost_b
    roi_b = profit_b / cost_b if cost_b > 0 else 0

    # Determine best strategy
    if profit_a > 0 and profit_a > profit_b:
        best = 'A'
        best_roi = roi_a
    elif profit_b > 0:
        best = 'B'
        best_roi = roi_b
    else:
        return None  # No arbitrage

    return ArbitrageOpportunity(
        kalshi_market=kalshi_market,
        poly_market=poly_market,
        kalshi_yes_price=prices['kalshi_yes'],
        poly_no_price=prices['poly_no'],
        strategy_a_cost=cost_a,
        strategy_a_profit=profit_a,
        strategy_a_roi=roi_a,
        poly_yes_price=prices['poly_yes'],
        kalshi_no_price=prices['kalshi_no'],
        strategy_b_cost=cost_b,
        strategy_b_profit=profit_b,
        strategy_b_roi=roi_b,
        best_strategy=best,
        best_roi=best_roi,
        timestamp=datetime.now()
    )
```

## Filtering Criteria

### Minimum ROI Threshold
Only pursue opportunities above minimum ROI:
```python
MIN_ROI = 0.02  # 2% minimum

def is_profitable(opportunity: ArbitrageOpportunity) -> bool:
    return opportunity.best_roi >= MIN_ROI
```

### Liquidity Check
Ensure sufficient liquidity to execute:
```python
def has_sufficient_liquidity(market, size: float) -> bool:
    """Check if market has enough liquidity at best price"""
    # Check orderbook depth
    orderbook = get_orderbook(market)
    available = orderbook.get_available_size_at_best_price()
    return available >= size
```

### Time to Expiration
Avoid markets closing soon:
```python
MIN_TIME_TO_EXPIRY = timedelta(hours=2)

def has_sufficient_time(market) -> bool:
    time_left = market.close_time - datetime.now()
    return time_left >= MIN_TIME_TO_EXPIRY
```

## Transaction Costs

### Kalshi Fees
- Trading fee: ~2-5% of profit (varies by account tier)
- Withdrawal fee: $0 (ACH), small for wire

### Polymarket Fees
- Gas fees: ~$0.01-0.10 on Polygon
- Trading fee: Usually 0% (varies by market maker)
- Bridge fees: If moving USDC to Polygon

### Net Profit Calculation
```python
def calculate_net_profit(opportunity, position_size):
    """Calculate profit after all fees"""
    gross_profit = opportunity.best_profit * position_size

    # Kalshi fees (assume 3% of profit)
    kalshi_fee = gross_profit * 0.03

    # Polymarket gas (assume $0.05)
    poly_gas = 0.05

    # Total fees
    total_fees = kalshi_fee + poly_gas

    # Net profit
    net_profit = gross_profit - total_fees
    net_roi = net_profit / (opportunity.best_cost * position_size)

    return {
        'gross_profit': gross_profit,
        'total_fees': total_fees,
        'net_profit': net_profit,
        'net_roi': net_roi
    }
```

## Position Sizing

### Fixed Dollar Amount
```python
POSITION_SIZE = 100  # $100 per arbitrage

def calculate_contracts(opportunity, position_size):
    """Calculate number of contracts to buy"""
    cost_per_pair = opportunity.best_cost
    contracts = position_size / cost_per_pair
    return int(contracts)
```

### Kelly Criterion (Advanced)
```python
def kelly_position_size(opportunity, bankroll, win_prob=1.0):
    """Calculate optimal position size using Kelly Criterion"""
    # For arbitrage, win_prob = 1.0 (guaranteed win)
    # Kelly = (p * b - q) / b
    # Where p = win probability, q = 1-p, b = odds

    roi = opportunity.best_roi
    kelly_fraction = roi  # Simplified for arbitrage

    # Use fractional Kelly (e.g., 25%) for safety
    position = bankroll * kelly_fraction * 0.25

    return min(position, POSITION_SIZE)  # Cap at max position size
```

## Scanning Strategy

### Continuous Scan
```python
class ArbitrageScanner:
    def __init__(self, matcher: MarketMatcher):
        self.matcher = matcher
        self.min_roi = 0.02
        self.scan_interval = 5  # seconds

    async def scan_all_markets(self) -> List[ArbitrageOpportunity]:
        """Scan all matched market pairs for arbitrage"""
        opportunities = []

        # Get all matched pairs
        pairs = self.matcher.get_all_matched_pairs()

        # Check each pair
        for kalshi_market, poly_market in pairs:
            opp = detect_arbitrage(kalshi_market, poly_market)

            if opp and is_profitable(opp):
                if self.validate_opportunity(opp):
                    opportunities.append(opp)

        return opportunities

    def validate_opportunity(self, opp: ArbitrageOpportunity) -> bool:
        """Validate opportunity meets all criteria"""
        # ROI check
        if opp.best_roi < self.min_roi:
            return False

        # Liquidity check
        if not has_sufficient_liquidity(opp.kalshi_market, 10):
            return False
        if not has_sufficient_liquidity(opp.poly_market, 10):
            return False

        # Time check
        if not has_sufficient_time(opp.kalshi_market):
            return False
        if not has_sufficient_time(opp.poly_market):
            return False

        return True

    async def run_continuous(self, callback):
        """Run scanner continuously"""
        while True:
            opportunities = await self.scan_all_markets()

            for opp in opportunities:
                await callback(opp)

            await asyncio.sleep(self.scan_interval)
```

## Alert System

### Opportunity Ranking
```python
def rank_opportunities(opportunities: List[ArbitrageOpportunity]) -> List:
    """Rank opportunities by attractiveness"""
    return sorted(opportunities,
                  key=lambda o: o.best_roi,
                  reverse=True)
```

### Notification
```python
def notify_opportunity(opp: ArbitrageOpportunity):
    """Send notification about arbitrage opportunity"""
    message = f"""
    🔔 ARBITRAGE FOUND!

    Markets:
    - Kalshi: {opp.kalshi_market.title}
    - Polymarket: {opp.poly_market.question}

    Strategy: {opp.best_strategy}
    ROI: {opp.best_roi:.2%}
    Profit: ${opp.best_profit:.2f} per $1 invested

    Action:
    {get_strategy_description(opp)}
    """

    print(message)
    # Can also send via email, SMS, Discord, etc.
```

## Historical Tracking

### Log All Scans
```sql
CREATE TABLE arbitrage_scans (
    id INTEGER PRIMARY KEY,
    scan_time TIMESTAMP,
    markets_scanned INTEGER,
    opportunities_found INTEGER,
    best_roi REAL
);
```

### Log Opportunities
```sql
CREATE TABLE arbitrage_opportunities (
    id INTEGER PRIMARY KEY,
    timestamp TIMESTAMP,
    kalshi_ticker TEXT,
    polymarket_condition_id TEXT,
    strategy TEXT,
    roi REAL,
    profit REAL,
    executed BOOLEAN DEFAULT FALSE
);
```

## Testing & Validation

### Backtesting
Use historical price data to validate detection logic:
```python
def backtest_detection(historical_data):
    """Test arbitrage detection on historical data"""
    detected = []

    for snapshot in historical_data:
        opp = detect_arbitrage(
            snapshot.kalshi_market,
            snapshot.poly_market
        )
        if opp:
            detected.append(opp)

    return analyze_backtest_results(detected)
```

### Simulation
Paper trade without real money:
```python
PAPER_TRADING = True

if PAPER_TRADING:
    log_opportunity(opp)
else:
    execute_arbitrage(opp)
```
