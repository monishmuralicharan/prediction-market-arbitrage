# Risk Management

## Overview
Risk management protects capital and ensures long-term profitability. Even "risk-free" arbitrage has operational risks that must be managed.

## Types of Risks

### 1. Execution Risk
**Risk**: Orders don't execute simultaneously, leaving partial position.

**Mitigation**:
- Use limit orders close to market price
- Small slippage tolerance (0.5%)
- Quick execution timeout (5 seconds)
- Immediate retry on first leg failure
- Close out orphaned positions quickly

### 2. Price Movement Risk
**Risk**: Prices change between detection and execution.

**Mitigation**:
- Refresh prices immediately before execution
- Recalculate arbitrage with fresh prices
- Abort if opportunity disappeared
- Use price validation checks

### 3. Liquidity Risk
**Risk**: Insufficient liquidity to execute desired size.

**Mitigation**:
- Check orderbook depth before execution
- Limit position size to available liquidity
- Monitor bid-ask spread
- Avoid thin markets

### 4. Settlement Risk
**Risk**: Markets settle differently than expected.

**Mitigation**:
- Verify market definitions match exactly
- Check settlement criteria on both platforms
- Avoid ambiguous outcome definitions
- Review historical settlement of similar markets

### 5. Platform Risk
**Risk**: Platform downtime, bugs, or policy changes.

**Mitigation**:
- Monitor platform status
- Diversify across platforms
- Keep minimal capital on platforms
- Regular withdrawal of profits

### 6. Counterparty Risk
**Risk**: Platform insolvency or funds locked.

**Mitigation**:
- Use regulated platforms (Kalshi is CFTC-regulated)
- Polymarket: Keep private keys secure
- Withdraw to personal wallet regularly
- Monitor platform health

## Position Limits

### Per-Trade Limits
```python
MAX_POSITION_PER_TRADE = 100  # $100 max per arbitrage
MIN_POSITION = 10              # $10 minimum

def calculate_position_size(opportunity, max_position=MAX_POSITION_PER_TRADE):
    """Calculate safe position size"""
    # Base on opportunity size
    cost = opportunity.best_cost

    # Check liquidity
    available_liquidity = min(
        get_liquidity(opportunity.kalshi_market),
        get_liquidity(opportunity.poly_market)
    )

    # Use minimum of configured max and available liquidity
    position = min(max_position, available_liquidity * 0.5)  # Use 50% of liquidity

    if position < MIN_POSITION:
        return 0  # Too small, skip

    return position
```

### Total Exposure Limits
```python
MAX_TOTAL_EXPOSURE = 1000  # $1000 max total open positions

def check_total_exposure():
    """Check if we're within exposure limits"""
    open_positions = get_open_positions()
    total_exposure = sum(p.contracts * p.entry_price for p in open_positions)

    return total_exposure < MAX_TOTAL_EXPOSURE

def get_available_capital():
    """Get capital available for new positions"""
    total_exposure = sum(p.contracts * p.entry_price for p in get_open_positions())
    return MAX_TOTAL_EXPOSURE - total_exposure
```

### Per-Market Limits
```python
MAX_POSITIONS_PER_MARKET = 3  # Max 3 arb positions on same market pair

def check_market_limit(kalshi_ticker, poly_condition_id):
    """Check if we're at limit for this market pair"""
    existing = count_open_positions(kalshi_ticker, poly_condition_id)
    return existing < MAX_POSITIONS_PER_MARKET
```

## Stop-Loss Mechanisms

### Orphaned Position Stop-Loss
```python
ORPHAN_STOP_LOSS = 0.05  # 5% max loss on orphaned position

async def monitor_orphaned_positions():
    """Monitor and close orphaned positions"""
    orphans = get_orphaned_positions()

    for position in orphans:
        current_value = get_position_value(position)
        loss = position.entry_price - current_value
        loss_pct = loss / position.entry_price

        if loss_pct > ORPHAN_STOP_LOSS:
            # Close position to limit loss
            await close_position(position)
            log_stop_loss(position, loss)
```

### Time-Based Stops
```python
MAX_POSITION_AGE = timedelta(days=7)

async def monitor_stale_positions():
    """Close positions held too long"""
    positions = get_open_positions()

    for position in positions:
        age = datetime.now() - position.timestamp

        if age > MAX_POSITION_AGE:
            await close_position(position)
            log_stale_position_closed(position)
```

## Capital Management

### Bankroll Management
```python
@dataclass
class Bankroll:
    total_capital: float
    allocated: float
    available: float

    @classmethod
    def get_current(cls):
        total = get_total_balance()
        allocated = sum(p.value for p in get_open_positions())
        available = total - allocated
        return cls(total, allocated, available)

def check_sufficient_capital(required: float) -> bool:
    """Check if we have enough capital"""
    bankroll = Bankroll.get_current()
    return bankroll.available >= required
```

### Profit Withdrawal Strategy
```python
PROFIT_WITHDRAWAL_THRESHOLD = 500  # Withdraw profits above $500

async def manage_profits():
    """Withdraw profits periodically"""
    bankroll = Bankroll.get_current()

    if bankroll.available > PROFIT_WITHDRAWAL_THRESHOLD:
        withdraw_amount = bankroll.available - PROFIT_WITHDRAWAL_THRESHOLD
        await withdraw_profits(withdraw_amount)
        log_withdrawal(withdraw_amount)
```

## Market Quality Filters

### Avoid Risky Markets
```python
def assess_market_quality(market) -> bool:
    """Assess if market is safe to trade"""

    # Check 1: Sufficient time to expiration
    time_to_expiry = market.close_time - datetime.now()
    if time_to_expiry < timedelta(hours=2):
        return False

    # Check 2: Sufficient volume
    MIN_VOLUME = 1000
    if market.volume < MIN_VOLUME:
        return False

    # Check 3: Reasonable spread
    MAX_SPREAD = 0.05  # 5 cents
    spread = market.yes_ask - market.yes_bid
    if spread > MAX_SPREAD:
        return False

    # Check 4: Not too close to 0 or 100
    MIN_PRICE, MAX_PRICE = 0.05, 0.95
    if market.yes_ask < MIN_PRICE or market.yes_ask > MAX_PRICE:
        return False

    return True
```

### Market Blacklist
```python
# Markets with known issues
BLACKLISTED_MARKETS = {
    'KALSHI-TICKER-123': 'Settlement dispute',
    'poly-condition-456': 'Low liquidity'
}

def is_blacklisted(market_id) -> bool:
    return market_id in BLACKLISTED_MARKETS
```

## Monitoring & Alerts

### Position Monitoring
```python
class PositionMonitor:
    def __init__(self):
        self.alert_threshold = 0.03  # 3% loss alert

    async def monitor_positions(self):
        """Continuously monitor open positions"""
        while True:
            positions = get_open_positions()

            for position in positions:
                # Check for unexpected loss
                current_value = await get_position_value(position)
                unrealized_pnl = current_value - position.entry_price
                pnl_pct = unrealized_pnl / position.entry_price

                if pnl_pct < -self.alert_threshold:
                    self.alert_unexpected_loss(position, pnl_pct)

            await asyncio.sleep(60)  # Check every minute

    def alert_unexpected_loss(self, position, loss_pct):
        """Alert on unexpected loss"""
        message = f"""
        ⚠️ UNEXPECTED LOSS ALERT

        Position: {position.market_id}
        Entry: ${position.entry_price:.2f}
        Current: ${position.current_value:.2f}
        Loss: {loss_pct:.2%}

        This position should be risk-free. Investigate immediately.
        """
        send_alert(message)
```

### System Health Monitoring
```python
class SystemHealthMonitor:
    def __init__(self):
        self.max_failure_rate = 0.2  # 20%

    def check_health(self) -> bool:
        """Check if system is healthy"""
        metrics = get_execution_metrics()

        # Check failure rate
        if metrics.failure_rate > self.max_failure_rate:
            self.alert_high_failure_rate(metrics.failure_rate)
            return False

        # Check API connectivity
        if not check_api_connectivity('kalshi'):
            self.alert_api_down('kalshi')
            return False

        if not check_api_connectivity('polymarket'):
            self.alert_api_down('polymarket')
            return False

        # Check balance sufficiency
        if not check_sufficient_capital(MIN_POSITION):
            self.alert_insufficient_capital()
            return False

        return True
```

## Emergency Procedures

### Circuit Breaker
```python
class CircuitBreaker:
    def __init__(self):
        self.max_consecutive_failures = 5
        self.consecutive_failures = 0
        self.is_open = False

    def record_failure(self):
        """Record execution failure"""
        self.consecutive_failures += 1

        if self.consecutive_failures >= self.max_consecutive_failures:
            self.trip()

    def record_success(self):
        """Record execution success"""
        self.consecutive_failures = 0

    def trip(self):
        """Open circuit breaker - stop trading"""
        self.is_open = True
        log_circuit_breaker_tripped()
        send_alert("🚨 CIRCUIT BREAKER TRIPPED - Trading halted")

    def reset(self):
        """Manually reset circuit breaker"""
        self.is_open = False
        self.consecutive_failures = 0
        log_circuit_breaker_reset()
```

### Emergency Position Close
```python
async def emergency_close_all_positions():
    """Close all positions immediately"""
    positions = get_open_positions()

    print(f"⚠️ EMERGENCY: Closing {len(positions)} positions...")

    results = await asyncio.gather(
        *[close_position(p) for p in positions],
        return_exceptions=True
    )

    for position, result in zip(positions, results):
        if isinstance(result, Exception):
            log_emergency_close_failure(position, result)
        else:
            log_emergency_close_success(position, result)
```

## Risk Metrics

### Key Metrics to Track
```python
class RiskMetrics:
    # Execution metrics
    success_rate: float
    partial_fill_rate: float
    average_slippage: float

    # Position metrics
    total_exposure: float
    largest_position: float
    num_open_positions: int

    # P&L metrics
    total_profit: float
    win_rate: float
    average_profit: float
    largest_loss: float
    sharpe_ratio: float

    def calculate_sharpe_ratio(self, returns: List[float], risk_free_rate=0.0):
        """Calculate Sharpe ratio"""
        if not returns:
            return 0.0

        mean_return = np.mean(returns)
        std_return = np.std(returns)

        if std_return == 0:
            return 0.0

        return (mean_return - risk_free_rate) / std_return
```

### Daily Risk Report
```python
def generate_risk_report():
    """Generate daily risk report"""
    metrics = calculate_risk_metrics()

    report = f"""
    📊 DAILY RISK REPORT
    {datetime.now().strftime('%Y-%m-%d')}

    EXECUTION METRICS
    - Success Rate: {metrics.success_rate:.1%}
    - Partial Fills: {metrics.partial_fill_rate:.1%}
    - Avg Slippage: {metrics.average_slippage:.2%}

    POSITION METRICS
    - Total Exposure: ${metrics.total_exposure:.2f}
    - Open Positions: {metrics.num_open_positions}
    - Largest Position: ${metrics.largest_position:.2f}

    P&L METRICS
    - Total Profit: ${metrics.total_profit:.2f}
    - Win Rate: {metrics.win_rate:.1%}
    - Avg Profit: ${metrics.average_profit:.2f}
    - Largest Loss: ${metrics.largest_loss:.2f}
    - Sharpe Ratio: {metrics.sharpe_ratio:.2f}
    """

    return report
```
