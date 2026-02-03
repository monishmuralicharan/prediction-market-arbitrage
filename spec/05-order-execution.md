# Order Execution Engine

## Overview
The Order Execution Engine places synchronized orders on both Kalshi and Polymarket to lock in arbitrage opportunities. Speed and reliability are critical.

## Execution Strategy

### Race Against Time
Arbitrage opportunities are fleeting:
- Prices update frequently
- Other arbitrageurs compete
- Must execute both legs quickly
- Failed execution = missed opportunity

### Atomic Execution Goal
Ideally, both orders execute or neither does:
- **Problem**: Orders on different platforms
- **Reality**: Can't guarantee atomicity
- **Mitigation**: Execute fastest platform first, then immediately execute second

## Execution Flow

### Step 1: Opportunity Detected
```python
opportunity = detect_arbitrage(kalshi_market, poly_market)
```

### Step 2: Pre-Flight Checks
```python
def validate_before_execution(opportunity) -> bool:
    """Verify opportunity still valid before executing"""

    # Refresh prices (they may have changed)
    kalshi_market = get_fresh_market_data(opportunity.kalshi_market.ticker)
    poly_market = get_fresh_market_data(opportunity.poly_market.condition_id)

    # Recalculate arbitrage
    fresh_opp = detect_arbitrage(kalshi_market, poly_market)

    # Check still profitable
    if not fresh_opp or fresh_opp.best_roi < MIN_ROI:
        log_stale_opportunity(opportunity)
        return False

    # Check account balances
    if not has_sufficient_balance('kalshi', opportunity.kalshi_cost):
        log_insufficient_balance('kalshi')
        return False

    if not has_sufficient_balance('polymarket', opportunity.poly_cost):
        log_insufficient_balance('polymarket')
        return False

    # Check liquidity
    if not verify_liquidity(kalshi_market, position_size):
        return False

    if not verify_liquidity(poly_market, position_size):
        return False

    return True
```

### Step 3: Calculate Position Size
```python
def calculate_position_size(opportunity, max_position=100):
    """Determine how much to invest"""

    # Get available capital
    kalshi_balance = get_balance('kalshi')
    poly_balance = get_balance('polymarket')

    # Calculate max position based on capital
    max_by_capital = min(kalshi_balance, poly_balance)

    # Use configured max position
    position = min(max_position, max_by_capital)

    # Calculate contracts
    cost_per_pair = opportunity.best_cost
    contracts = int(position / cost_per_pair)

    return contracts
```

### Step 4: Execute Both Legs
```python
async def execute_arbitrage(opportunity: ArbitrageOpportunity,
                           contracts: int) -> ExecutionResult:
    """Execute both legs of arbitrage"""

    if opportunity.best_strategy == 'A':
        # Buy Kalshi YES + Polymarket NO
        leg1 = ('kalshi', 'yes', opportunity.kalshi_yes_price)
        leg2 = ('polymarket', 'no', opportunity.poly_no_price)
    else:
        # Buy Polymarket YES + Kalshi NO
        leg1 = ('polymarket', 'yes', opportunity.poly_yes_price)
        leg2 = ('kalshi', 'no', opportunity.kalshi_no_price)

    # Execute both legs concurrently
    results = await asyncio.gather(
        execute_order(*leg1, contracts),
        execute_order(*leg2, contracts),
        return_exceptions=True
    )

    leg1_result, leg2_result = results

    # Handle execution results
    return handle_execution_results(leg1_result, leg2_result, opportunity)
```

### Step 5: Handle Execution Results

#### Case 1: Both Succeed ✅
```python
if leg1_result.success and leg2_result.success:
    log_successful_arbitrage(opportunity, contracts)
    update_positions(leg1_result, leg2_result)
    return ExecutionResult(success=True, profit=calculate_profit())
```

#### Case 2: Both Fail ❌
```python
if not leg1_result.success and not leg2_result.success:
    log_failed_arbitrage(opportunity)
    return ExecutionResult(success=False, error="Both orders failed")
```

#### Case 3: Partial Fill ⚠️
```python
if leg1_result.success and not leg2_result.success:
    # Danger: Have position on one side only
    log_partial_fill(leg1_result)

    # Options:
    # 1. Retry second leg immediately
    retry_result = await execute_order(*leg2, contracts)

    if retry_result.success:
        return ExecutionResult(success=True)

    # 2. Close out first position
    close_result = await close_position(leg1_result)

    return ExecutionResult(success=False,
                          error="Partial fill - closed out",
                          loss=close_result.loss)
```

## Order Types

### Limit Orders
Specify exact price:
```python
def place_limit_order(platform, market, side, contracts, price):
    """Place limit order at specific price"""
    if platform == 'kalshi':
        return kalshi_client.place_order(
            ticker=market.ticker,
            side=side,
            action='buy',
            count=contracts,
            type='limit',
            yes_price=int(price * 100)  # Convert to cents
        )
    else:
        return poly_client.place_order(
            token_id=market.get_token_id(side),
            side='BUY',
            size=str(contracts),
            price=str(price)
        )
```

**Pros**: Guaranteed price if executed
**Cons**: May not execute if price moves

### Market Orders
Execute immediately at best available price:
```python
def place_market_order(platform, market, side, contracts):
    """Place market order"""
    # Get best current price with slippage buffer
    best_price = get_best_price(market, side)
    slippage_buffer = best_price * 0.01  # 1% slippage
    max_price = best_price + slippage_buffer

    # Place limit order at max price (acts as market order)
    return place_limit_order(platform, market, side, contracts, max_price)
```

**Pros**: High execution probability
**Cons**: Price slippage risk

### Hybrid Approach (Recommended)
```python
def place_smart_order(platform, market, side, contracts, target_price):
    """Place order with price protection"""
    # Try limit order at target price first
    order = place_limit_order(platform, market, side, contracts, target_price)

    # Wait briefly for fill
    await asyncio.sleep(0.5)

    # Check if filled
    if not order.is_filled():
        # Cancel and retry with small slippage allowance
        cancel_order(order.id)
        max_price = target_price * 1.005  # 0.5% slippage
        return place_limit_order(platform, market, side, contracts, max_price)

    return order
```

## Risk Management During Execution

### Price Movement Protection
```python
MAX_SLIPPAGE = 0.005  # 0.5%

def verify_price_still_good(opportunity, executed_price):
    """Verify executed price still allows profit"""
    expected_price = opportunity.best_cost / 2  # Per leg
    slippage = abs(executed_price - expected_price) / expected_price

    if slippage > MAX_SLIPPAGE:
        log_excessive_slippage(slippage)
        return False

    return True
```

### Timeout Protection
```python
EXECUTION_TIMEOUT = 5  # seconds

async def execute_with_timeout(order_func):
    """Execute order with timeout"""
    try:
        result = await asyncio.wait_for(order_func(), timeout=EXECUTION_TIMEOUT)
        return result
    except asyncio.TimeoutError:
        log_timeout()
        return OrderResult(success=False, error="Timeout")
```

### Retry Logic
```python
MAX_RETRIES = 2

async def execute_with_retry(order_func, retries=MAX_RETRIES):
    """Execute order with retry logic"""
    for attempt in range(retries + 1):
        try:
            result = await order_func()
            if result.success:
                return result
        except Exception as e:
            log_execution_error(e, attempt)
            if attempt < retries:
                await asyncio.sleep(0.5 * (attempt + 1))  # Backoff

    return OrderResult(success=False, error="Max retries exceeded")
```

## Position Tracking

### Track Open Positions
```python
@dataclass
class Position:
    platform: str
    market_id: str
    side: str  # 'yes' or 'no'
    contracts: int
    entry_price: float
    timestamp: datetime
    pair_id: Optional[str]  # Links both legs of arbitrage
```

### Database Schema
```sql
CREATE TABLE positions (
    id INTEGER PRIMARY KEY,
    platform TEXT NOT NULL,
    market_id TEXT NOT NULL,
    side TEXT NOT NULL,
    contracts INTEGER NOT NULL,
    entry_price REAL NOT NULL,
    current_value REAL,
    timestamp TIMESTAMP,
    pair_id TEXT,
    closed BOOLEAN DEFAULT FALSE
);

CREATE TABLE arbitrage_trades (
    id TEXT PRIMARY KEY,  -- UUID
    kalshi_position_id INTEGER,
    poly_position_id INTEGER,
    contracts INTEGER,
    total_cost REAL,
    expected_profit REAL,
    actual_profit REAL,
    status TEXT,  -- 'open', 'closed', 'partial'
    opened_at TIMESTAMP,
    closed_at TIMESTAMP,
    FOREIGN KEY (kalshi_position_id) REFERENCES positions(id),
    FOREIGN KEY (poly_position_id) REFERENCES positions(id)
);
```

## Execution Monitoring

### Real-Time Dashboard
```python
class ExecutionMonitor:
    def log_execution_attempt(self, opportunity):
        print(f"⏳ Attempting arbitrage:")
        print(f"   Markets: {opportunity.kalshi_market.title}")
        print(f"   Expected ROI: {opportunity.best_roi:.2%}")

    def log_execution_success(self, trade_id, profit):
        print(f"✅ Arbitrage executed successfully!")
        print(f"   Trade ID: {trade_id}")
        print(f"   Expected profit: ${profit:.2f}")

    def log_execution_failure(self, reason):
        print(f"❌ Arbitrage execution failed")
        print(f"   Reason: {reason}")

    def log_partial_fill(self, filled_leg, unfilled_leg):
        print(f"⚠️  Partial fill detected")
        print(f"   Filled: {filled_leg}")
        print(f"   Unfilled: {unfilled_leg}")
```

### Metrics Tracking
```python
class ExecutionMetrics:
    total_attempts: int = 0
    successful_executions: int = 0
    failed_executions: int = 0
    partial_fills: int = 0
    total_profit: float = 0.0

    @property
    def success_rate(self) -> float:
        if self.total_attempts == 0:
            return 0.0
        return self.successful_executions / self.total_attempts

    def record_execution(self, result: ExecutionResult):
        self.total_attempts += 1
        if result.success:
            self.successful_executions += 1
            self.total_profit += result.profit
        elif result.partial:
            self.partial_fills += 1
        else:
            self.failed_executions += 1
```

## Testing Strategy

### Paper Trading Mode
```python
PAPER_TRADING = True

async def execute_arbitrage(opportunity, contracts):
    if PAPER_TRADING:
        # Simulate execution
        log_paper_trade(opportunity, contracts)
        return simulate_execution(opportunity, contracts)
    else:
        # Real execution
        return await execute_real_arbitrage(opportunity, contracts)
```

### Execution Simulation
```python
def simulate_execution(opportunity, contracts):
    """Simulate order execution for testing"""
    # Simulate random success/failure
    success_rate = 0.95

    if random.random() < success_rate:
        profit = opportunity.best_profit * contracts
        return ExecutionResult(success=True, profit=profit)
    else:
        return ExecutionResult(success=False, error="Simulated failure")
```
