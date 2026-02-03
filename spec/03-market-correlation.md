# Market Correlation Engine

## Overview
The Market Correlation Engine matches equivalent markets across Kalshi and Polymarket platforms. This is crucial for identifying arbitrage opportunities.

## Challenge
Markets on different platforms may have:
- Different wording
- Different outcome formats
- Different categories
- Different time windows

**Example**:
- **Kalshi**: "Will Bitcoin be above $50,000 on Dec 31?"
- **Polymarket**: "BTC to close above 50k on December 31st?"

These are the same market but need to be matched algorithmically.

## Matching Strategies

### 1. Manual Mapping (Phase 1)
Create curated list of known equivalent markets.

```python
MANUAL_MAPPINGS = {
    "KALSHI-TICKER-123": "polymarket-condition-id-abc",
    # Sports
    "SUPERBOWL-2024-KC": "chiefs-win-superbowl-2024",
    # Elections
    "PRES-2024-TRUMP": "trump-wins-2024-president",
}
```

**Pros**: 100% accurate, no false positives
**Cons**: Requires manual maintenance, limited coverage

### 2. Text Similarity Matching (Phase 2)
Use NLP to find similar market descriptions.

**Approach**:
1. Extract key entities (dates, names, numbers)
2. Normalize text (lowercase, remove punctuation)
3. Calculate similarity score
4. Manual review of matches above threshold

**Algorithms**:
- **Cosine Similarity** with TF-IDF vectors
- **Levenshtein Distance** for string matching
- **Semantic Similarity** using embeddings

```python
def calculate_similarity(text1: str, text2: str) -> float:
    """Calculate similarity between two market descriptions"""
    # Normalize
    t1 = normalize_text(text1)
    t2 = normalize_text(text2)

    # Extract entities
    entities1 = extract_entities(t1)
    entities2 = extract_entities(t2)

    # Check entity overlap
    entity_score = calculate_entity_overlap(entities1, entities2)

    # Text similarity
    text_score = cosine_similarity(t1, t2)

    # Combined score
    return 0.6 * entity_score + 0.4 * text_score
```

### 3. Entity-Based Matching
Extract and match key entities:
- **Dates**: "Dec 31" = "December 31st" = "2024-12-31"
- **Numbers**: "$50,000" = "50k" = "50000"
- **Names**: "Biden" = "Joe Biden" = "President Biden"
- **Events**: "Super Bowl" = "Superbowl" = "SB"

```python
@dataclass
class MarketEntities:
    dates: List[datetime]
    numbers: List[float]
    names: List[str]
    events: List[str]
    categories: List[str]
```

### 4. Outcome Matching
Ensure outcomes are compatible:
- **Binary markets**: Yes/No must be equivalent
- **Direction check**: Ensure same outcome direction
  - "Will X > Y?" vs "Will X < Y?" are opposites
  - "Trump wins" vs "Trump loses" are opposites

```python
def outcomes_compatible(kalshi_market, poly_market) -> bool:
    """Check if market outcomes are compatible"""
    # Both must be binary
    if not (is_binary(kalshi_market) and is_binary(poly_market)):
        return False

    # Check outcome polarity (positive vs negative)
    k_polarity = get_outcome_polarity(kalshi_market.title)
    p_polarity = get_outcome_polarity(poly_market.question)

    return k_polarity == p_polarity
```

## Matching Pipeline

### Step 1: Category Filtering
Pre-filter by category to reduce search space.

```python
CATEGORY_MAPPINGS = {
    # Kalshi category -> Polymarket tags
    "politics": ["politics", "elections"],
    "sports": ["sports"],
    "economics": ["crypto", "finance", "economics"],
    "weather": ["weather"],
}
```

### Step 2: Temporal Filtering
Markets must have similar expiration dates.

```python
def dates_compatible(date1: datetime, date2: datetime) -> bool:
    """Check if market dates are close enough"""
    delta = abs((date1 - date2).total_seconds())
    # Allow 24 hour difference
    return delta < 86400
```

### Step 3: Similarity Calculation
Calculate similarity score for each potential match.

```python
def find_matches(kalshi_market: KalshiMarket,
                 poly_markets: List[PolymarketMarket]) -> List[Match]:
    """Find potential matches for a Kalshi market"""
    matches = []

    for poly_market in poly_markets:
        # Category filter
        if not categories_match(kalshi_market, poly_market):
            continue

        # Date filter
        if not dates_compatible(kalshi_market.close_time,
                                poly_market.end_date):
            continue

        # Calculate similarity
        score = calculate_similarity(kalshi_market.title,
                                     poly_market.question)

        if score > 0.7:  # Threshold
            matches.append(Match(
                kalshi_market=kalshi_market,
                poly_market=poly_market,
                score=score
            ))

    return sorted(matches, key=lambda m: m.score, reverse=True)
```

### Step 4: Manual Review & Confirmation
High-scoring matches flagged for manual review.

```python
def review_match(match: Match) -> MatchStatus:
    """Present match to user for confirmation"""
    print(f"Kalshi: {match.kalshi_market.title}")
    print(f"Polymarket: {match.poly_market.question}")
    print(f"Score: {match.score}")

    response = input("Confirm match? (y/n/opposite): ")

    if response == 'y':
        save_mapping(match, polarity='same')
        return MatchStatus.CONFIRMED
    elif response == 'opposite':
        save_mapping(match, polarity='opposite')
        return MatchStatus.OPPOSITE
    else:
        return MatchStatus.REJECTED
```

## Implementation

### Market Matcher Class
```python
class MarketMatcher:
    def __init__(self, manual_mappings: Dict[str, str]):
        self.manual_mappings = manual_mappings
        self.learned_mappings = load_learned_mappings()

    def find_match(self, kalshi_market: KalshiMarket) -> Optional[PolymarketMarket]:
        """Find matching Polymarket market for a Kalshi market"""
        # Check manual mappings first
        if kalshi_market.ticker in self.manual_mappings:
            return get_polymarket(self.manual_mappings[kalshi_market.ticker])

        # Check learned mappings
        if kalshi_market.ticker in self.learned_mappings:
            return get_polymarket(self.learned_mappings[kalshi_market.ticker])

        # Automatic matching
        candidates = self.get_candidate_matches(kalshi_market)
        if candidates and candidates[0].score > 0.85:
            return candidates[0].poly_market

        return None

    def get_all_matched_pairs(self) -> List[Tuple[KalshiMarket, PolymarketMarket]]:
        """Get all matched market pairs"""
        pairs = []
        kalshi_markets = get_all_kalshi_markets()

        for k_market in kalshi_markets:
            p_market = self.find_match(k_market)
            if p_market:
                pairs.append((k_market, p_market))

        return pairs
```

## Data Storage

### Mappings Database
```sql
CREATE TABLE market_mappings (
    id INTEGER PRIMARY KEY,
    kalshi_ticker TEXT NOT NULL,
    polymarket_condition_id TEXT NOT NULL,
    polarity TEXT DEFAULT 'same',  -- 'same' or 'opposite'
    confidence_score REAL,
    source TEXT,  -- 'manual', 'learned', 'auto'
    created_at TIMESTAMP,
    last_verified TIMESTAMP,
    UNIQUE(kalshi_ticker, polymarket_condition_id)
);
```

### Rejection Cache
Store rejected matches to avoid re-suggesting.

```sql
CREATE TABLE rejected_matches (
    kalshi_ticker TEXT,
    polymarket_condition_id TEXT,
    rejected_at TIMESTAMP,
    PRIMARY KEY (kalshi_ticker, polymarket_condition_id)
);
```

## Validation Rules

### Must Match
- Binary outcomes (Yes/No)
- Similar expiration dates (within 24h)
- Same event/subject
- Compatible outcome direction

### Should Match
- Same category
- Similar volume/liquidity
- Similar price ranges

## Testing Strategy

### Test Cases
1. **Exact Match**: Identical wording
2. **Paraphrase**: Same meaning, different words
3. **Opposite Polarity**: "Win" vs "Lose"
4. **Date Variations**: Different date formats
5. **False Positives**: Similar but different events

### Validation
- Manual review of top 100 matches
- Track false positive rate
- Monitor arbitrage P&L (validates match quality)

## Continuous Improvement

### Feedback Loop
1. Track which matches led to successful arbitrage
2. Penalize matches that led to losses
3. Adjust similarity thresholds
4. Update entity extraction rules

### Metrics
- **Precision**: % of suggested matches that are correct
- **Recall**: % of actual matches found
- **Coverage**: % of markets with matches
- **False Positive Rate**: % of incorrect matches
