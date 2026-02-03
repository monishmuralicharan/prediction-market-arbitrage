# Prediction Market Arbitrage System

Automated arbitrage bot for finding and exploiting price discrepancies between Kalshi and Polymarket prediction markets.

## Quick Start

### 1. Setup

```bash
git clone <your-repo-url>
cd prediction-market-arbitrage
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env and add your Kalshi API credentials
```

### 3. Test Connections

```bash
python test_connection.py
```

## Key Features

✅ **Data Collection**
- Fetch ALL markets from Kalshi (10,000+ markets)
- Fetch ALL markets from Polymarket (10,000+ markets)
- Full metadata extraction
- Cursor-based pagination

✅ **Market Matching**
- Dynamic similarity matching (no manual mappings needed)
- Text + number + date comparison
- Confidence scoring (high/medium/low)

✅ **Export Function**
- `python export_markets.py` - Export all current markets
- Creates `current-kalshi-events.json` and `current-polymarket-events.json`
- Always replaces files with latest data
- Full metadata for analysis

## Available Commands

```bash
# Test API connections
python test_connection.py

# Export all market data
python export_markets.py

# Test market matching
python test_matching.py

# Comprehensive market scan
python scan_all_markets.py

# Explore markets interactively
python explore_markets.py

# Diagnose market categories
python diagnose_markets.py
```

## Environment Variables

See `.env.example` for all options. Key settings:

| Variable | Description | Default |
|----------|-------------|---------|
| `KALSHI_API_KEY` | Your Kalshi API key | Required |
| `KALSHI_API_SECRET` | Your Kalshi API secret (RSA key) | Required |
| `PAPER_TRADING` | Simulate trades | `true` |
| `MAX_POSITION_PER_TRADE` | Max $ per arbitrage | `100` |
| `MIN_ROI` | Minimum ROI (0.02 = 2%) | `0.02` |

## Project Structure

```
.
├── spec/               # Detailed specifications
├── src/
│   ├── api/           # Kalshi & Polymarket clients
│   ├── models/        # Data models
│   ├── matching/      # Market correlation engine
│   └── utils/         # Utilities
├── export_markets.py  # Export all market data
├── test_connection.py # Test API connections
└── .env              # Your configuration
```

## Current Market Status (Feb 2026)

**Kalshi:** 10,000+ markets - 100% Sports (NBA, NFL, NHL parlays)
**Polymarket:** 10,000+ markets - 100% Politics/Crypto (Trump, DOGE, etc.)
**Current Overlap:** 0%

The system will automatically find arbitrage when both platforms have markets on the same events (elections, championships, etc.).

## API Credentials

### Kalshi
1. Sign up at https://kalshi.com
2. Go to Profile → API Keys
3. Copy API key and secret to `.env`
4. **Note:** Multi-line RSA key must be wrapped in quotes in `.env`

### Polymarket (Optional)
Only needed for trading:
1. Create Ethereum wallet
2. Fund with USDC on Polygon
3. Add private key to `.env`

For viewing markets only - no credentials needed!

## Documentation

- `spec/` - Complete system specifications
- `README_MATCHING.md` - Market matching guide
- API docs:
  - Kalshi: https://docs.kalshi.com
  - Polymarket: https://docs.polymarket.com

## Development Status

- [x] API clients (Kalshi & Polymarket)
- [x] Data models
- [x] Market correlation engine
- [x] Export functionality
- [ ] Arbitrage detection
- [ ] Order execution
- [ ] Risk management

## License

MIT

## Disclaimer

Educational purposes only. Prediction markets involve financial risk. Test thoroughly before using real money.
