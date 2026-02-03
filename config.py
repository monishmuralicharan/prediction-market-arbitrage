"""
Configuration management for the arbitrage system
"""
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()


class Config:
    """Application configuration"""

    # =============================================================================
    # KALSHI CONFIGURATION
    # =============================================================================
    KALSHI_API_KEY = os.getenv('KALSHI_API_KEY')
    KALSHI_API_SECRET = os.getenv('KALSHI_API_SECRET')
    KALSHI_ENVIRONMENT = os.getenv('KALSHI_ENVIRONMENT', 'demo')

    @property
    def KALSHI_BASE_URL(self):
        """Get Kalshi base URL"""
        # Note: Kalshi only has one API endpoint (no separate demo)
        return 'https://api.elections.kalshi.com/trade-api/v2'

    # =============================================================================
    # POLYMARKET CONFIGURATION
    # =============================================================================
    POLYMARKET_PRIVATE_KEY = os.getenv('POLYMARKET_PRIVATE_KEY')
    POLYMARKET_RPC_URL = os.getenv('POLYMARKET_RPC_URL', 'https://polygon-rpc.com')
    POLYMARKET_API_KEY = os.getenv('POLYMARKET_API_KEY')
    POLYMARKET_API_SECRET = os.getenv('POLYMARKET_API_SECRET')
    POLYMARKET_API_PASSPHRASE = os.getenv('POLYMARKET_API_PASSPHRASE')

    # Polymarket API endpoints
    POLYMARKET_CLOB_URL = 'https://clob.polymarket.com'
    POLYMARKET_GAMMA_URL = 'https://gamma-api.polymarket.com'

    # Smart contract addresses (Polygon mainnet)
    POLYMARKET_CTF_EXCHANGE = '0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E'
    POLYMARKET_USDC_ADDRESS = '0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174'
    POLYMARKET_CONDITIONAL_TOKENS = '0x4D97DCd97eC945f40cF65F87097ACe5EA0476045'

    # =============================================================================
    # TRADING CONFIGURATION
    # =============================================================================
    MAX_POSITION_PER_TRADE = float(os.getenv('MAX_POSITION_PER_TRADE', '100'))
    MAX_TOTAL_EXPOSURE = float(os.getenv('MAX_TOTAL_EXPOSURE', '1000'))
    MIN_ROI = float(os.getenv('MIN_ROI', '0.02'))
    PAPER_TRADING = os.getenv('PAPER_TRADING', 'true').lower() == 'true'

    # =============================================================================
    # RISK MANAGEMENT
    # =============================================================================
    MAX_SLIPPAGE = float(os.getenv('MAX_SLIPPAGE', '0.005'))
    EXECUTION_TIMEOUT = int(os.getenv('EXECUTION_TIMEOUT', '5'))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '2'))
    MAX_POSITIONS_PER_MARKET = int(os.getenv('MAX_POSITIONS_PER_MARKET', '3'))

    # =============================================================================
    # DATA & SCANNING
    # =============================================================================
    SCAN_INTERVAL = int(os.getenv('SCAN_INTERVAL', '5'))
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'arbitrage.db')

    # =============================================================================
    # LOGGING
    # =============================================================================
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'logs/arbitrage.log')

    # =============================================================================
    # NOTIFICATIONS
    # =============================================================================
    DISCORD_WEBHOOK_URL = os.getenv('DISCORD_WEBHOOK_URL')
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

    # Email settings
    EMAIL_SMTP_SERVER = os.getenv('EMAIL_SMTP_SERVER')
    EMAIL_SMTP_PORT = int(os.getenv('EMAIL_SMTP_PORT', '587'))
    EMAIL_USERNAME = os.getenv('EMAIL_USERNAME')
    EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')
    EMAIL_TO = os.getenv('EMAIL_TO')

    # =============================================================================
    # VALIDATION
    # =============================================================================
    @classmethod
    def validate(cls):
        """Validate required configuration"""
        errors = []

        # Check Kalshi credentials
        if not cls.KALSHI_API_KEY:
            errors.append("KALSHI_API_KEY is required")
        if not cls.KALSHI_API_SECRET:
            errors.append("KALSHI_API_SECRET is required")

        # Check Polymarket credentials (only if not paper trading)
        if not cls.PAPER_TRADING:
            if not cls.POLYMARKET_PRIVATE_KEY:
                errors.append("POLYMARKET_PRIVATE_KEY is required for live trading")

        if errors:
            raise ValueError("Configuration errors:\n" + "\n".join(f"  - {e}" for e in errors))

        return True

    @classmethod
    def display_config(cls):
        """Display current configuration (hiding secrets)"""
        print("=" * 60)
        print("ARBITRAGE SYSTEM CONFIGURATION")
        print("=" * 60)
        print(f"Kalshi Environment: {cls.KALSHI_ENVIRONMENT}")
        print(f"Paper Trading: {cls.PAPER_TRADING}")
        print(f"Max Position Per Trade: ${cls.MAX_POSITION_PER_TRADE}")
        print(f"Max Total Exposure: ${cls.MAX_TOTAL_EXPOSURE}")
        print(f"Min ROI: {cls.MIN_ROI:.2%}")
        print(f"Scan Interval: {cls.SCAN_INTERVAL}s")
        print(f"Log Level: {cls.LOG_LEVEL}")
        print("=" * 60)


# Create global config instance
config = Config()
