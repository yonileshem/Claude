"""
Message analysis and scoring system.

Analyzes financial messages to:
- Extract tickers, prices, percentages
- Calculate importance score
- Determine urgency level
- Detect duplicates
"""

import re
from difflib import SequenceMatcher
from collections import defaultdict

from .models import FinancialMessage, Urgency


# Common stock ticker patterns (US markets primarily)
TICKER_PATTERN = re.compile(r"\$([A-Z]{1,5})\b|\b([A-Z]{2,5})\b(?=\s+(?:stock|shares|price|up|down|surge|drop|jump|fall|rise|crash|rally|earnings))")

# Price patterns
PRICE_PATTERN = re.compile(r"\$[\d,]+(?:\.\d{1,2})?|\b\d+(?:,\d{3})*(?:\.\d{1,2})?\s*(?:USD|EUR|GBP|JPY|dollars?)\b", re.IGNORECASE)

# Percentage patterns
PERCENTAGE_PATTERN = re.compile(r"[+-]?\d+(?:\.\d+)?%|\b(?:up|down|rise|fall|gain|loss|jump|drop|surge|crash)\s+\d+(?:\.\d+)?%?", re.IGNORECASE)

# High-importance keywords (breaking news, major events)
HIGH_IMPORTANCE_KEYWORDS = [
    # Breaking/urgent
    "breaking", "urgent", "alert", "just in", "flash",
    # Major moves
    "crash", "surge", "soar", "plunge", "spike", "tank", "moon", "collapse",
    "all-time high", "all time high", "ath", "all-time low", "52-week high", "52-week low",
    "halt", "halted", "trading halt", "circuit breaker",
    # Earnings
    "beats", "misses", "beat estimates", "miss estimates", "earnings surprise",
    "guidance raise", "guidance cut", "profit warning",
    # M&A and corporate actions
    "acquisition", "merger", "buyout", "takeover", "ipo", "spac",
    "bankruptcy", "chapter 11", "liquidation", "delisting",
    "stock split", "reverse split", "dividend",
    # Analyst actions
    "upgrade", "downgrade", "price target", "initiated", "reiterate",
    # Regulatory/legal
    "sec", "investigation", "lawsuit", "settlement", "fda approval", "fda reject",
    # Insider activity
    "insider buy", "insider sell", "ceo buy", "cfo buy",
    # Macro events
    "fed", "fomc", "rate hike", "rate cut", "inflation", "cpi", "jobs report",
    "gdp", "recession", "default",
]

# Medium-importance keywords
MEDIUM_IMPORTANCE_KEYWORDS = [
    "earnings", "revenue", "profit", "loss", "eps", "guidance",
    "forecast", "outlook", "analyst", "rating", "target",
    "buy", "sell", "hold", "outperform", "underperform",
    "bullish", "bearish", "momentum", "breakout", "breakdown",
    "support", "resistance", "volume", "unusual",
    "short interest", "short squeeze", "gamma squeeze",
    "options", "calls", "puts", "expiry", "opex",
    "dividend", "yield", "buyback", "repurchase",
]

# Crypto-specific keywords
CRYPTO_KEYWORDS = [
    "bitcoin", "btc", "ethereum", "eth", "crypto", "blockchain",
    "defi", "nft", "altcoin", "binance", "coinbase",
    "whale", "hodl", "moon", "dump", "pump",
]

# Source reliability scores (can be customized)
SOURCE_SCORES = {
    "bloomberg": 1.3,
    "reuters": 1.3,
    "wsj": 1.2,
    "cnbc": 1.1,
    "marketwatch": 1.1,
    "seeking alpha": 1.0,
    "benzinga": 1.0,
    "yahoo finance": 1.0,
    "finviz": 1.0,
    "unusual whales": 1.1,
    "stocktwits": 0.8,
    "reddit": 0.7,
    "twitter": 0.7,
    "telegram": 0.8,
}


def extract_tickers(text: str) -> list[str]:
    """Extract stock tickers from text."""
    matches = TICKER_PATTERN.findall(text)
    tickers = set()

    for match in matches:
        ticker = match[0] or match[1]
        if ticker:
            # Filter out common words that look like tickers
            common_words = {
                "I", "A", "AI", "AM", "PM", "AN", "AS", "AT", "BE", "BY", "DO",
                "GO", "HE", "IF", "IN", "IS", "IT", "ME", "MY", "NO", "OF",
                "OK", "ON", "OR", "SO", "TO", "UP", "US", "WE", "CEO", "CFO",
                "COO", "IPO", "ETF", "SEC", "FDA", "GDP", "CPI", "EPS", "PE",
                "THE", "AND", "FOR", "ARE", "BUT", "NOT", "YOU", "ALL", "CAN",
                "HER", "WAS", "ONE", "OUR", "OUT", "HAS", "HIS", "HOW", "ITS",
                "MAY", "NEW", "NOW", "OLD", "SEE", "WAY", "WHO", "BOY", "DID",
                "GET", "HIM", "LET", "PUT", "SAY", "SHE", "TOO", "USE", "USD",
                "EUR", "GBP", "JPY", "ETH", "BTC", "NFT",
            }
            if ticker not in common_words:
                tickers.add(ticker)

    # Also look for $TICKER format which is more reliable
    dollar_tickers = re.findall(r"\$([A-Z]{1,5})\b", text)
    tickers.update(dollar_tickers)

    return sorted(tickers)


def extract_prices(text: str) -> list[str]:
    """Extract price mentions from text."""
    return PRICE_PATTERN.findall(text)


def extract_percentages(text: str) -> list[str]:
    """Extract percentage mentions from text."""
    return PERCENTAGE_PATTERN.findall(text)


def extract_keywords(text: str) -> list[str]:
    """Extract important financial keywords from text."""
    text_lower = text.lower()
    found_keywords = []

    all_keywords = HIGH_IMPORTANCE_KEYWORDS + MEDIUM_IMPORTANCE_KEYWORDS + CRYPTO_KEYWORDS

    for keyword in all_keywords:
        if keyword in text_lower:
            found_keywords.append(keyword)

    return found_keywords


def calculate_score(message: FinancialMessage) -> float:
    """
    Calculate importance score for a message.

    Score is based on:
    - Presence of high/medium importance keywords
    - Number of tickers mentioned
    - Presence of specific prices/percentages
    - Source reliability
    - Recency (if timestamp available)
    """
    score = 0.0
    text_lower = message.content.lower()

    # High importance keywords (3 points each)
    for keyword in HIGH_IMPORTANCE_KEYWORDS:
        if keyword in text_lower:
            score += 3.0

    # Medium importance keywords (1 point each)
    for keyword in MEDIUM_IMPORTANCE_KEYWORDS:
        if keyword in text_lower:
            score += 1.0

    # Crypto keywords (1 point each)
    for keyword in CRYPTO_KEYWORDS:
        if keyword in text_lower:
            score += 1.0

    # Tickers mentioned (2 points each, max 10)
    ticker_score = min(len(message.tickers) * 2, 10)
    score += ticker_score

    # Specific prices mentioned (1 point each, max 5)
    price_score = min(len(message.prices) * 1, 5)
    score += price_score

    # Percentages mentioned (2 points each, max 6)
    percentage_score = min(len(message.percentages) * 2, 6)
    score += percentage_score

    # Large percentage moves get bonus
    for pct in message.percentages:
        # Extract number from percentage string
        num_match = re.search(r"(\d+(?:\.\d+)?)", pct)
        if num_match:
            try:
                pct_value = float(num_match.group(1))
                if pct_value >= 10:
                    score += 5  # Big move bonus
                elif pct_value >= 5:
                    score += 2
            except ValueError:
                pass

    # Source reliability multiplier
    source_lower = message.source.lower()
    multiplier = 1.0
    for source_name, source_score in SOURCE_SCORES.items():
        if source_name in source_lower:
            multiplier = max(multiplier, source_score)
            break

    score *= multiplier

    # Length penalty for very short messages (might be low quality)
    if len(message.content) < 50:
        score *= 0.7
    elif len(message.content) < 100:
        score *= 0.9

    # Length penalty for extremely long messages (might be spam/noise)
    if len(message.content) > 1000:
        score *= 0.8

    return round(score, 2)


def determine_urgency(message: FinancialMessage) -> Urgency:
    """Determine the urgency level of a message."""
    text_lower = message.content.lower()

    # Critical: Breaking news, major moves, halts
    critical_patterns = [
        "breaking", "urgent", "just in", "flash",
        "halt", "halted", "circuit breaker",
        "crash", "collapse", "bankruptcy", "default",
        "all-time", "52-week",
    ]
    for pattern in critical_patterns:
        if pattern in text_lower:
            return Urgency.CRITICAL

    # Check for large percentage moves
    for pct in message.percentages:
        num_match = re.search(r"(\d+(?:\.\d+)?)", pct)
        if num_match:
            try:
                pct_value = float(num_match.group(1))
                if pct_value >= 15:
                    return Urgency.CRITICAL
                elif pct_value >= 8:
                    return Urgency.HIGH
            except ValueError:
                pass

    # High: Significant events
    high_patterns = [
        "surge", "plunge", "spike", "soar",
        "beats", "misses", "acquisition", "merger",
        "upgrade", "downgrade", "fda", "sec",
        "insider buy", "insider sell",
    ]
    for pattern in high_patterns:
        if pattern in text_lower:
            return Urgency.HIGH

    # Medium: Notable updates
    if message.score >= 15:
        return Urgency.HIGH
    elif message.score >= 8:
        return Urgency.MEDIUM

    return Urgency.LOW


def is_similar(text1: str, text2: str, threshold: float = 0.85) -> bool:
    """Check if two texts are similar (potential duplicates)."""
    # Quick length check
    len1, len2 = len(text1), len(text2)
    if min(len1, len2) / max(len1, len2) < 0.5:
        return False

    # Use SequenceMatcher for similarity
    ratio = SequenceMatcher(None, text1.lower(), text2.lower()).ratio()
    return ratio >= threshold


def detect_duplicates(messages: list[FinancialMessage], threshold: float = 0.85) -> list[FinancialMessage]:
    """
    Detect and mark duplicate messages.

    Returns list with duplicates marked (is_duplicate=True).
    """
    if not messages:
        return messages

    # Sort by timestamp if available, otherwise by score
    sorted_messages = sorted(
        messages,
        key=lambda m: (m.timestamp or m.score, -m.score),
        reverse=True
    )

    # Track seen content for duplicate detection
    seen_content: list[tuple[str, str]] = []  # (id, content)

    for msg in sorted_messages:
        content = msg.content

        # Check against previously seen messages
        for seen_id, seen_text in seen_content:
            if is_similar(content, seen_text, threshold):
                msg.is_duplicate = True
                msg.duplicate_of = seen_id
                break

        if not msg.is_duplicate:
            seen_content.append((msg.id, content))

    return sorted_messages


def analyze_message(message: FinancialMessage) -> FinancialMessage:
    """
    Analyze a single message and populate analysis fields.
    """
    # Extract entities
    message.tickers = extract_tickers(message.content)
    message.prices = extract_prices(message.content)
    message.percentages = extract_percentages(message.content)
    message.keywords = extract_keywords(message.content)

    # Calculate score
    message.score = calculate_score(message)

    # Determine urgency
    message.urgency = determine_urgency(message)

    return message


def analyze_messages(messages: list[FinancialMessage], remove_duplicates: bool = True) -> list[FinancialMessage]:
    """
    Analyze all messages.

    Args:
        messages: List of messages to analyze
        remove_duplicates: Whether to detect and filter duplicates

    Returns:
        Analyzed messages (optionally with duplicates removed)
    """
    # Analyze each message
    for msg in messages:
        analyze_message(msg)

    # Detect duplicates
    if remove_duplicates:
        messages = detect_duplicates(messages)

    return messages
