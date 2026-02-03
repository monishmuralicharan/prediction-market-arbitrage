# Configuration & Setup

## Environment Setup

### Prerequisites
- Python 3.10 or higher
- pip package manager
- Git
- Kalshi account with API access
- Polymarket account with wallet

### Development Environment
```bash
# Clone repository
git clone <repository-url>
cd prediction-market-arbitrage

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Environment Variables

### .env File Structure
```bash
# Kalshi API Credentials
KALSHI_API_KEY=your_kalshi_api_key
KALSHI_API_SECRET=your_kalshi_api_secret
KALSHI_ENVIRONMENT=demo  # or 'prod'

# Polymarket Credentials
POLYMARKET_PRIVATE_KEY=your_wallet_private_key
POLYMARKET_RPC_URL=https://polygon-rpc.com

# Trading Configuration
MAX_POSITION_PER_TRADE=100
MAX_TOTAL_EXPOSURE=1000
MIN_ROI=0.02
PAPER_TRADING=true

# Risk Management
MAX_SLIPPAGE=0.005
EXECUTION_TIMEOUT=5
MAX_RETRIES=2

# Database
DATABASE_PATH=arbitrage.db

# Logging
LOG_LEVEL=INFO
LOG_FILE=arbitrage.log

# Notifications (Optional)
DISCORD_WEBHOOK_URL=
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```

### Loading Configuration
```python
from dotenv import load_dotenv
import os

load_dotenv()

class Config:
    # Kalshi
    KALSHI_API_KEY = os.getenv('KALSHI_API_KEY')
    KALSHI_API_SECRET = os.getenv('KALSHI_API_SECRET')
    KALSHI_ENVIRONMENT = os.getenv('KALSHI_ENVIRONMENT', 'demo')

    # Polymarket
    POLYMARKET_PRIVATE_KEY = os.getenv('POLYMARKET_PRIVATE_KEY')
    POLYMARKET_RPC_URL = os.getenv('POLYMARKET_RPC_URL')

    # Trading
    MAX_POSITION_PER_TRADE = float(os.getenv('MAX_POSITION_PER_TRADE', '100'))
    MAX_TOTAL_EXPOSURE = float(os.getenv('MAX_TOTAL_EXPOSURE', '1000'))
    MIN_ROI = float(os.getenv('MIN_ROI', '0.02'))
    PAPER_TRADING = os.getenv('PAPER_TRADING', 'true').lower() == 'true'

    # Risk Management
    MAX_SLIPPAGE = float(os.getenv('MAX_SLIPPAGE', '0.005'))
    EXECUTION_TIMEOUT = int(os.getenv('EXECUTION_TIMEOUT', '5'))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '2'))

    # Database
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'arbitrage.db')

    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'arbitrage.log')
```

## Dependencies (requirements.txt)

```txt
# Core
python-dotenv==1.0.0
requests==2.31.0
httpx==0.25.0

# Async
aiohttp==3.9.0
asyncio==3.4.3

# Web3 (for Polymarket)
web3==6.11.0
eth-account==0.9.0

# Data Processing
pandas==2.1.3
numpy==1.26.2

# Database
sqlalchemy==2.0.23

# Logging
loguru==0.7.2

# NLP (for market matching)
scikit-learn==1.3.2
nltk==3.8.1

# Testing
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-mock==3.12.0

# API Client Generation
pydantic==2.5.0

# Utilities
schedule==1.2.0
python-dateutil==2.8.2

# Optional: Notifications
discord-webhook==1.3.0
python-telegram-bot==20.7
```

## Project Structure

```
prediction-market-arbitrage/
│
├── spec/                          # Specification documents
│   ├── 00-overview.md
│   ├── 01-kalshi-api.md
│   ├── 02-polymarket-api.md
│   ├── 03-market-correlation.md
│   ├── 04-arbitrage-detection.md
│   ├── 05-order-execution.md
│   ├── 06-risk-management.md
│   ├── 07-data-storage.md
│   └── 08-configuration.md
│
├── src/                           # Source code
│   ├── __init__.py
│   │
│   ├── api/                       # API clients
│   │   ├── __init__.py
│   │   ├── kalshi_client.py
│   │   └── polymarket_client.py
│   │
│   ├── matching/                  # Market correlation
│   │   ├── __init__.py
│   │   ├── matcher.py
│   │   └── similarity.py
│   │
│   ├── arbitrage/                 # Arbitrage detection
│   │   ├── __init__.py
│   │   ├── detector.py
│   │   └── scanner.py
│   │
│   ├── execution/                 # Order execution
│   │   ├── __init__.py
│   │   ├── executor.py
│   │   └── order_manager.py
│   │
│   ├── risk/                      # Risk management
│   │   ├── __init__.py
│   │   ├── position_manager.py
│   │   └── circuit_breaker.py
│   │
│   ├── data/                      # Data layer
│   │   ├── __init__.py
│   │   ├── database.py
│   │   └── repositories.py
│   │
│   ├── models/                    # Data models
│   │   ├── __init__.py
│   │   ├── market.py
│   │   ├── position.py
│   │   └── opportunity.py
│   │
│   └── utils/                     # Utilities
│       ├── __init__.py
│       ├── logger.py
│       └── notifications.py
│
├── tests/                         # Test files
│   ├── __init__.py
│   ├── test_api/
│   ├── test_matching/
│   ├── test_arbitrage/
│   ├── test_execution/
│   └── fixtures/
│
├── scripts/                       # Utility scripts
│   ├── setup_database.py
│   ├── backfill_data.py
│   └── manual_trade.py
│
├── backups/                       # Database backups
│
├── logs/                          # Log files
│
├── main.py                        # Main entry point
├── config.py                      # Configuration
├── requirements.txt               # Dependencies
├── .env.example                   # Example environment file
├── .gitignore
└── README.md
```

## Initial Setup Script

### setup.py
```python
"""
Initial setup script for the arbitrage system
"""
import os
import sqlite3
from pathlib import Path

def create_directories():
    """Create necessary directories"""
    directories = ['logs', 'backups', 'data']
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    print("✓ Created directories")

def create_database():
    """Initialize database with schema"""
    db_path = 'arbitrage.db'

    if os.path.exists(db_path):
        response = input(f"Database {db_path} already exists. Overwrite? (y/n): ")
        if response.lower() != 'y':
            print("Keeping existing database")
            return
        os.remove(db_path)

    conn = sqlite3.connect(db_path)

    # Read and execute schema
    with open('scripts/schema.sql', 'r') as f:
        schema = f.read()
        conn.executescript(schema)

    conn.close()
    print("✓ Created database")

def create_env_file():
    """Create .env file from example"""
    if os.path.exists('.env'):
        print("✓ .env file already exists")
        return

    if os.path.exists('.env.example'):
        import shutil
        shutil.copy('.env.example', '.env')
        print("✓ Created .env file from example")
        print("⚠️  Please edit .env and add your API credentials")
    else:
        print("⚠️  .env.example not found")

def verify_dependencies():
    """Verify all dependencies are installed"""
    try:
        import requests
        import aiohttp
        import web3
        import pandas
        print("✓ All dependencies installed")
    except ImportError as e:
        print(f"✗ Missing dependency: {e.name}")
        print("Run: pip install -r requirements.txt")

def main():
    """Run setup"""
    print("Setting up Prediction Market Arbitrage System...\n")

    create_directories()
    create_database()
    create_env_file()
    verify_dependencies()

    print("\n✓ Setup complete!")
    print("\nNext steps:")
    print("1. Edit .env and add your API credentials")
    print("2. Run: python main.py --paper-trading")
    print("3. Monitor the output and verify it's working")
    print("4. When ready, disable paper trading in .env")

if __name__ == '__main__':
    main()
```

## Running the System

### Development Mode (Paper Trading)
```bash
# Ensure paper trading is enabled in .env
echo "PAPER_TRADING=true" >> .env

# Run the scanner
python main.py
```

### Production Mode
```bash
# Disable paper trading
echo "PAPER_TRADING=false" >> .env

# Run with logging
python main.py > logs/output.log 2>&1
```

### Background Process
```bash
# Using nohup
nohup python main.py &

# Using screen
screen -S arbitrage
python main.py
# Press Ctrl+A, then D to detach

# Reattach with: screen -r arbitrage
```

### Systemd Service (Linux)
```ini
[Unit]
Description=Prediction Market Arbitrage Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/prediction-market-arbitrage
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

## Monitoring & Maintenance

### Health Check Script
```python
# scripts/health_check.py
def check_system_health():
    """Check if system is healthy"""
    checks = {
        'database': check_database_connection(),
        'kalshi_api': check_kalshi_api(),
        'polymarket_api': check_polymarket_api(),
        'disk_space': check_disk_space(),
        'balance': check_account_balances()
    }

    all_healthy = all(checks.values())

    if not all_healthy:
        send_alert("System health check failed", checks)

    return checks
```

### Daily Report Script
```python
# scripts/daily_report.py
def generate_daily_report():
    """Generate and send daily report"""
    report = {
        'opportunities_found': count_opportunities_today(),
        'trades_executed': count_trades_today(),
        'total_profit': calculate_profit_today(),
        'win_rate': calculate_win_rate_today(),
        'open_positions': count_open_positions()
    }

    send_report(report)
```

## Testing Configuration

### Test Environment
```bash
# Create test database
cp arbitrage.db test_arbitrage.db

# Set test environment variables
export DATABASE_PATH=test_arbitrage.db
export PAPER_TRADING=true
export KALSHI_ENVIRONMENT=demo
```

### Running Tests
```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_arbitrage/test_detector.py

# Run with coverage
pytest --cov=src tests/

# Run with verbose output
pytest -v
```
