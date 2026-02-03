# Data Storage

## Overview
The system requires persistent storage for market data, positions, trades, and historical records. Using SQLite for simplicity with option to migrate to PostgreSQL for production.

## Database Schema

### Markets Table
Stores market information from both platforms.

```sql
CREATE TABLE markets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,  -- 'kalshi' or 'polymarket'
    market_id TEXT NOT NULL,  -- ticker or condition_id
    title TEXT NOT NULL,
    close_time TIMESTAMP NOT NULL,
    status TEXT DEFAULT 'open',  -- 'open', 'closed', 'settled'
    category TEXT,
    volume REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(platform, market_id)
);

CREATE INDEX idx_markets_platform ON markets(platform);
CREATE INDEX idx_markets_status ON markets(status);
CREATE INDEX idx_markets_close_time ON markets(close_time);
```

### Market Prices Table
Stores historical price snapshots.

```sql
CREATE TABLE market_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    market_id TEXT NOT NULL,
    platform TEXT NOT NULL,
    timestamp TIMESTAMP NOT NULL,
    yes_bid REAL,
    yes_ask REAL,
    no_bid REAL,
    no_ask REAL,
    mid_price REAL,  -- (bid + ask) / 2
    spread REAL,     -- ask - bid
    volume_24h REAL,
    FOREIGN KEY (platform, market_id)
        REFERENCES markets(platform, market_id)
);

CREATE INDEX idx_prices_market ON market_prices(platform, market_id);
CREATE INDEX idx_prices_timestamp ON market_prices(timestamp);
```

### Market Mappings Table
Stores correlations between Kalshi and Polymarket markets.

```sql
CREATE TABLE market_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kalshi_ticker TEXT NOT NULL,
    polymarket_condition_id TEXT NOT NULL,
    confidence_score REAL,  -- 0.0 to 1.0
    polarity TEXT DEFAULT 'same',  -- 'same' or 'opposite'
    source TEXT DEFAULT 'manual',  -- 'manual', 'auto', 'learned'
    verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_verified TIMESTAMP,
    notes TEXT,
    UNIQUE(kalshi_ticker, polymarket_condition_id)
);

CREATE INDEX idx_mappings_kalshi ON market_mappings(kalshi_ticker);
CREATE INDEX idx_mappings_poly ON market_mappings(polymarket_condition_id);
```

### Arbitrage Opportunities Table
Logs detected arbitrage opportunities.

```sql
CREATE TABLE arbitrage_opportunities (
    id TEXT PRIMARY KEY,  -- UUID
    kalshi_ticker TEXT NOT NULL,
    polymarket_condition_id TEXT NOT NULL,
    strategy TEXT NOT NULL,  -- 'A' or 'B'

    -- Prices at detection
    kalshi_yes_price REAL,
    kalshi_no_price REAL,
    poly_yes_price REAL,
    poly_no_price REAL,

    -- Arbitrage metrics
    total_cost REAL NOT NULL,
    expected_profit REAL NOT NULL,
    expected_roi REAL NOT NULL,

    -- Execution
    executed BOOLEAN DEFAULT FALSE,
    execution_timestamp TIMESTAMP,

    -- Metadata
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,

    FOREIGN KEY (kalshi_ticker)
        REFERENCES markets(market_id),
    FOREIGN KEY (polymarket_condition_id)
        REFERENCES markets(market_id)
);

CREATE INDEX idx_arb_detected ON arbitrage_opportunities(detected_at);
CREATE INDEX idx_arb_executed ON arbitrage_opportunities(executed);
CREATE INDEX idx_arb_roi ON arbitrage_opportunities(expected_roi);
```

### Positions Table
Tracks open and closed positions.

```sql
CREATE TABLE positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,
    market_id TEXT NOT NULL,
    side TEXT NOT NULL,  -- 'yes' or 'no'

    -- Position details
    contracts INTEGER NOT NULL,
    entry_price REAL NOT NULL,
    current_price REAL,

    -- Financial
    cost_basis REAL NOT NULL,  -- contracts * entry_price
    current_value REAL,
    unrealized_pnl REAL,
    realized_pnl REAL,

    -- Status
    status TEXT DEFAULT 'open',  -- 'open', 'closed'

    -- Timestamps
    opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMP,

    -- Links to arbitrage trade
    arbitrage_trade_id TEXT,

    FOREIGN KEY (platform, market_id)
        REFERENCES markets(platform, market_id),
    FOREIGN KEY (arbitrage_trade_id)
        REFERENCES arbitrage_trades(id)
);

CREATE INDEX idx_positions_status ON positions(status);
CREATE INDEX idx_positions_platform ON positions(platform, market_id);
CREATE INDEX idx_positions_arb_trade ON positions(arbitrage_trade_id);
```

### Arbitrage Trades Table
Links both legs of an arbitrage trade.

```sql
CREATE TABLE arbitrage_trades (
    id TEXT PRIMARY KEY,  -- UUID
    opportunity_id TEXT NOT NULL,

    -- Positions
    kalshi_position_id INTEGER,
    polymarket_position_id INTEGER,

    -- Trade details
    contracts INTEGER NOT NULL,
    strategy TEXT NOT NULL,

    -- Financial
    total_cost REAL NOT NULL,
    expected_profit REAL NOT NULL,
    expected_roi REAL NOT NULL,
    actual_profit REAL,
    actual_roi REAL,

    -- Status
    status TEXT DEFAULT 'open',  -- 'open', 'partial', 'closed', 'failed'

    -- Timestamps
    opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMP,

    FOREIGN KEY (opportunity_id)
        REFERENCES arbitrage_opportunities(id),
    FOREIGN KEY (kalshi_position_id)
        REFERENCES positions(id),
    FOREIGN KEY (polymarket_position_id)
        REFERENCES positions(id)
);

CREATE INDEX idx_trades_status ON arbitrage_trades(status);
CREATE INDEX idx_trades_opened ON arbitrage_trades(opened_at);
```

### Orders Table
Tracks all orders placed.

```sql
CREATE TABLE orders (
    id TEXT PRIMARY KEY,  -- Platform order ID
    platform TEXT NOT NULL,
    market_id TEXT NOT NULL,

    -- Order details
    side TEXT NOT NULL,  -- 'yes' or 'no'
    action TEXT NOT NULL,  -- 'buy' or 'sell'
    order_type TEXT DEFAULT 'limit',  -- 'limit' or 'market'

    -- Quantities
    contracts_requested INTEGER NOT NULL,
    contracts_filled INTEGER DEFAULT 0,

    -- Prices
    limit_price REAL,
    average_fill_price REAL,

    -- Status
    status TEXT DEFAULT 'pending',  -- 'pending', 'filled', 'partial', 'canceled', 'rejected'

    -- Timestamps
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    filled_at TIMESTAMP,

    -- Links
    position_id INTEGER,

    FOREIGN KEY (platform, market_id)
        REFERENCES markets(platform, market_id),
    FOREIGN KEY (position_id)
        REFERENCES positions(id)
);

CREATE INDEX idx_orders_platform ON orders(platform);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_created ON orders(created_at);
```

### Execution Log Table
Detailed execution logs for debugging.

```sql
CREATE TABLE execution_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    level TEXT DEFAULT 'INFO',  -- 'DEBUG', 'INFO', 'WARNING', 'ERROR'
    event_type TEXT NOT NULL,
    message TEXT,

    -- Related entities
    opportunity_id TEXT,
    trade_id TEXT,
    position_id INTEGER,
    order_id TEXT,

    -- Additional data
    data JSON,

    FOREIGN KEY (opportunity_id)
        REFERENCES arbitrage_opportunities(id),
    FOREIGN KEY (trade_id)
        REFERENCES arbitrage_trades(id),
    FOREIGN KEY (position_id)
        REFERENCES positions(id)
);

CREATE INDEX idx_log_timestamp ON execution_log(timestamp);
CREATE INDEX idx_log_level ON execution_log(level);
CREATE INDEX idx_log_event ON execution_log(event_type);
```

## Database Access Layer

### Base Repository
```python
class BaseRepository:
    def __init__(self, db_path='arbitrage.db'):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

    def execute(self, query, params=()):
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        self.conn.commit()
        return cursor

    def fetchone(self, query, params=()):
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchone()

    def fetchall(self, query, params=()):
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchall()
```

### Market Repository
```python
class MarketRepository(BaseRepository):
    def save_market(self, platform, market):
        """Save or update market"""
        query = """
            INSERT INTO markets (platform, market_id, title, close_time, status, category, volume)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(platform, market_id) DO UPDATE SET
                title = excluded.title,
                close_time = excluded.close_time,
                status = excluded.status,
                volume = excluded.volume,
                updated_at = CURRENT_TIMESTAMP
        """
        self.execute(query, (
            platform, market.id, market.title, market.close_time,
            market.status, market.category, market.volume
        ))

    def get_market(self, platform, market_id):
        """Get market by ID"""
        query = "SELECT * FROM markets WHERE platform = ? AND market_id = ?"
        return self.fetchone(query, (platform, market_id))

    def get_open_markets(self, platform=None):
        """Get all open markets"""
        if platform:
            query = "SELECT * FROM markets WHERE status = 'open' AND platform = ?"
            return self.fetchall(query, (platform,))
        else:
            query = "SELECT * FROM markets WHERE status = 'open'"
            return self.fetchall(query)
```

### Position Repository
```python
class PositionRepository(BaseRepository):
    def create_position(self, platform, market_id, side, contracts, entry_price,
                       arbitrage_trade_id=None):
        """Create new position"""
        cost_basis = contracts * entry_price
        query = """
            INSERT INTO positions
            (platform, market_id, side, contracts, entry_price, cost_basis, arbitrage_trade_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        cursor = self.execute(query, (
            platform, market_id, side, contracts, entry_price, cost_basis, arbitrage_trade_id
        ))
        return cursor.lastrowid

    def get_open_positions(self):
        """Get all open positions"""
        query = "SELECT * FROM positions WHERE status = 'open'"
        return self.fetchall(query)

    def close_position(self, position_id, close_price, closed_at=None):
        """Close a position"""
        if not closed_at:
            closed_at = datetime.now()

        query = """
            UPDATE positions
            SET status = 'closed',
                current_price = ?,
                closed_at = ?,
                realized_pnl = (? - entry_price) * contracts
            WHERE id = ?
        """
        self.execute(query, (close_price, closed_at, close_price, position_id))
```

### Trade Repository
```python
class TradeRepository(BaseRepository):
    def create_trade(self, opportunity_id, contracts, strategy, total_cost,
                    expected_profit, expected_roi):
        """Create arbitrage trade record"""
        trade_id = str(uuid.uuid4())
        query = """
            INSERT INTO arbitrage_trades
            (id, opportunity_id, contracts, strategy, total_cost,
             expected_profit, expected_roi)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        self.execute(query, (
            trade_id, opportunity_id, contracts, strategy,
            total_cost, expected_profit, expected_roi
        ))
        return trade_id

    def link_positions(self, trade_id, kalshi_position_id, poly_position_id):
        """Link positions to trade"""
        query = """
            UPDATE arbitrage_trades
            SET kalshi_position_id = ?,
                polymarket_position_id = ?
            WHERE id = ?
        """
        self.execute(query, (kalshi_position_id, poly_position_id, trade_id))

    def close_trade(self, trade_id, actual_profit):
        """Close an arbitrage trade"""
        query = """
            UPDATE arbitrage_trades
            SET status = 'closed',
                closed_at = CURRENT_TIMESTAMP,
                actual_profit = ?,
                actual_roi = actual_profit / total_cost
            WHERE id = ?
        """
        self.execute(query, (actual_profit, trade_id))
```

## Data Backup

### Automated Backups
```python
def backup_database(db_path='arbitrage.db'):
    """Create database backup"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_path = f'backups/arbitrage_{timestamp}.db'

    # Create backups directory
    os.makedirs('backups', exist_ok=True)

    # Copy database
    shutil.copy2(db_path, backup_path)

    # Compress backup
    with gzip.open(f'{backup_path}.gz', 'wb') as f_out:
        with open(backup_path, 'rb') as f_in:
            shutil.copyfileobj(f_in, f_out)

    # Remove uncompressed backup
    os.remove(backup_path)

    print(f"Backup created: {backup_path}.gz")
```

### Scheduled Backups
```python
import schedule

def schedule_backups():
    """Schedule regular database backups"""
    # Daily backup at 2 AM
    schedule.every().day.at("02:00").do(backup_database)

    # Hourly backup during trading hours
    for hour in range(9, 18):  # 9 AM to 5 PM
        schedule.every().day.at(f"{hour:02d}:00").do(backup_database)
```

## Data Retention

### Cleanup Old Data
```python
def cleanup_old_data():
    """Remove old data to keep database size manageable"""
    conn = sqlite3.connect('arbitrage.db')

    # Keep price snapshots for 30 days
    conn.execute("""
        DELETE FROM market_prices
        WHERE timestamp < datetime('now', '-30 days')
    """)

    # Keep execution logs for 90 days
    conn.execute("""
        DELETE FROM execution_log
        WHERE timestamp < datetime('now', '-90 days')
    """)

    # Keep closed positions for 1 year
    conn.execute("""
        DELETE FROM positions
        WHERE status = 'closed'
        AND closed_at < datetime('now', '-1 year')
    """)

    conn.commit()
    conn.close()

    # Vacuum database to reclaim space
    conn = sqlite3.connect('arbitrage.db')
    conn.execute("VACUUM")
    conn.close()
```
