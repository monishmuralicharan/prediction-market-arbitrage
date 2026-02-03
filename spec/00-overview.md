# Prediction Market Arbitrage System - Overview

## Project Goal
Build an automated system to identify and execute arbitrage opportunities between Kalshi and Polymarket prediction markets by finding price discrepancies on correlated markets.

## System Architecture

### Core Components
1. **API Integrations** - Connect to Kalshi and Polymarket APIs
2. **Market Correlation Engine** - Match equivalent markets across platforms
3. **Arbitrage Detection** - Calculate arbitrage opportunities based on price differences
4. **Order Execution** - Place orders on both platforms to lock in profits
5. **Risk Management** - Monitor positions and manage exposure
6. **Data Storage** - Store market data and trade history

## High-Level Flow

```
┌─────────────────┐         ┌─────────────────┐
│   Kalshi API    │         │ Polymarket API  │
└────────┬────────┘         └────────┬────────┘
         │                           │
         v                           v
┌────────────────────────────────────────────┐
│     Market Data Collection & Sync          │
└────────────────┬───────────────────────────┘
                 │
                 v
┌────────────────────────────────────────────┐
│     Market Correlation Engine              │
│  (Match equivalent markets across platforms)│
└────────────────┬───────────────────────────┘
                 │
                 v
┌────────────────────────────────────────────┐
│     Arbitrage Detection Engine             │
│  (Calculate arbitrage opportunities)       │
└────────────────┬───────────────────────────┘
                 │
                 v
┌────────────────────────────────────────────┐
│     Risk Assessment & Position Sizing      │
└────────────────┬───────────────────────────┘
                 │
                 v
┌────────────────────────────────────────────┐
│     Order Execution Engine                 │
│  (Place orders on both platforms)          │
└────────────────┬───────────────────────────┘
                 │
                 v
┌────────────────────────────────────────────┐
│     Position Monitoring & Tracking         │
└────────────────────────────────────────────┘
```

## Arbitrage Strategy

### Basic Arbitrage Logic
When the combined probability of "Yes" on one platform and "No" on another platform is < 100%, there's an arbitrage opportunity.

**Example:**
- Kalshi: YES at 60% ($0.60)
- Polymarket: NO at 35% ($0.35)
- Combined cost: $0.95
- Guaranteed payout: $1.00
- Profit: $0.05 (5.26% ROI)

### Key Calculations
- **Arbitrage Opportunity**: `(Price_A_Yes + Price_B_No) < 1.00` OR `(Price_A_No + Price_B_Yes) < 1.00`
- **Expected Profit**: `1.00 - (Price_A + Price_B)`
- **ROI**: `Profit / Total Investment`

## Technical Stack

### Languages & Frameworks
- **Python 3.10+** - Main language
- **AsyncIO** - Concurrent API requests
- **SQLite/PostgreSQL** - Data storage
- **FastAPI** (optional) - Monitoring dashboard

### Key Libraries
- `requests` / `httpx` - HTTP requests
- `web3.py` - Polymarket blockchain interaction
- `pandas` - Data analysis
- `python-dotenv` - Environment configuration

## Documents Structure

- **00-overview.md** - This document
- **01-kalshi-api.md** - Kalshi API integration specification
- **02-polymarket-api.md** - Polymarket API integration specification
- **03-market-correlation.md** - Market matching logic
- **04-arbitrage-detection.md** - Arbitrage calculation engine
- **05-order-execution.md** - Order placement and execution
- **06-risk-management.md** - Risk controls and position management
- **07-data-storage.md** - Database schema and data management
- **08-configuration.md** - System configuration and environment setup

## Security Considerations

1. **API Keys** - Store securely in environment variables
2. **Private Keys** - Encrypt Polymarket wallet private keys
3. **Rate Limiting** - Respect API rate limits
4. **Error Handling** - Graceful failure and retry logic
5. **Position Limits** - Maximum exposure per trade

## Next Steps

1. Set up development environment
2. Implement API integrations
3. Build market correlation engine
4. Develop arbitrage detection logic
5. Create order execution system
6. Add monitoring and logging
7. Test with paper trading
8. Deploy to production with small capital
