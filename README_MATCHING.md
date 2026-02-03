# Market Matching Guide

The market correlation engine is now built! Here's how to use it.

## What Was Built

✅ **Similarity Calculator** (`src/matching/similarity.py`)
- Text similarity using word matching and sequence comparison
- Number extraction and matching (e.g., "50,000" matches "50k")
- Date extraction and normalization
- Entity-based matching

✅ **Market Matcher** (`src/matching/matcher.py`)
- Automatic market matching using similarity scores
- Manual mapping support for known equivalent markets
- Confidence levels (high, medium, low)
- Date compatibility checking

## How to Use

### 1. Test Market Matching

```bash
python test_matching.py
```

This will:
- Fetch markets from both platforms
- Try to find matches at different confidence levels
- Show potential arbitrage opportunities for matched markets

### 2. Explore Markets Interactively

```bash
python explore_markets.py
```

This lets you:
- Browse markets from both platforms
- Search for similar markets
- Compare two markets manually
- Add manual mappings when you find equivalent markets

### 3. Add Manual Mappings

When you find equivalent markets, you can add them manually:

```python
from src.matching.matcher import MarketMatcher

matcher = MarketMatcher()
matcher.add_manual_mapping(
    kalshi_ticker="KXMVESPORTS-2024-12-31",
    poly_condition_id="0x1234abcd...",
    notes="Same NFL game market"
)
```

Manual mappings are saved to `data/manual_mappings.json` and will be used automatically.

### 4. Use in Your Code

```python
from src.api.kalshi_client import KalshiClient
from src.api.polymarket_client import PolymarketClient
from src.matching.matcher import MarketMatcher

# Get markets
kalshi = KalshiClient()
poly = PolymarketClient()

kalshi_markets = kalshi.get_markets(limit=100)
poly_markets = poly.get_markets(limit=100)

# Find matches
matcher = MarketMatcher()
matches = matcher.find_all_matches(
    kalshi_markets,
    poly_markets,
    min_confidence='medium'  # 'high', 'medium', or 'low'
)

# Process matches
for match in matches:
    print(f"Match: {match.similarity_score:.1%} confidence")
    print(f"Kalshi: {match.kalshi_market.title}")
    print(f"Polymarket: {match.poly_market.question}")
    print(f"Kalshi YES: ${match.kalshi_market.best_yes_price:.3f}")
    print(f"Poly YES: ${match.poly_market.yes_price:.3f}")
```

## Why No Matches Were Found

The test found 0 matches because:

1. **Different Market Focus**: Kalshi focuses heavily on sports (especially parlays), while Polymarket focuses more on politics, crypto, and world events

2. **Market Naming**: Even when covering the same events, the platforms phrase questions very differently

3. **Timing**: Markets available at any given time may not overlap

## Tips for Finding Matches

1. **Look for Major Events**: Presidential elections, major sports championships, etc.

2. **Use Lower Thresholds**: Try `min_confidence='low'` (60% similarity) to find more potential matches

3. **Add Manual Mappings**: When you find equivalent markets, add them manually so the system remembers

4. **Fetch More Markets**: Increase the limit to scan more markets:
   ```python
   kalshi.get_markets(limit=500)
   poly.get_markets(limit=500)
   ```

5. **Filter by Category**: Look for markets in specific categories where both platforms have coverage

## Matching Algorithm

The similarity score is calculated as:
- **50%** Text similarity (word overlap + sequence matching)
- **30%** Number matching (prices, thresholds, etc.)
- **20%** Date matching (market close dates)

Confidence levels:
- **High** (≥85%): Very likely the same market
- **Medium** (≥70%): Probably the same market, review recommended
- **Low** (≥60%): Possibly related, manual review needed

## Next Steps

Once you have matched markets, you can:
1. Build the arbitrage detection engine (coming next)
2. Monitor price differences
3. Execute trades when profitable opportunities appear

## File Locations

- Manual mappings: `data/manual_mappings.json`
- Similarity calculator: `src/matching/similarity.py`
- Market matcher: `src/matching/matcher.py`
- Test script: `test_matching.py`
- Explorer: `explore_markets.py`
