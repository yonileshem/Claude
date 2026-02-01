"""
Message categorization logic.

Categorizes financial messages into predefined categories
based on content analysis.
"""

import re
from collections import defaultdict

from .models import FinancialMessage, Category, OrganizedMessages


# Category detection patterns
CATEGORY_PATTERNS: dict[Category, list[str]] = {
    Category.CRYPTO: [
        "bitcoin", "btc", "ethereum", "eth", "crypto", "blockchain",
        "defi", "nft", "altcoin", "binance", "coinbase", "kraken",
        "solana", "sol", "cardano", "ada", "dogecoin", "doge",
        "ripple", "xrp", "litecoin", "ltc", "polkadot", "dot",
        "avalanche", "avax", "polygon", "matic", "chainlink", "link",
        "uniswap", "aave", "compound", "stablecoin", "usdt", "usdc",
        "whale", "hodl", "satoshi", "web3", "metaverse",
    ],
    Category.FOREX: [
        "forex", "fx", "currency", "eur/usd", "gbp/usd", "usd/jpy",
        "aud/usd", "usd/cad", "nzd/usd", "usd/chf",
        "euro", "pound", "yen", "yuan", "renminbi", "cny",
        "dollar index", "dxy", "central bank", "exchange rate",
    ],
    Category.COMMODITIES: [
        "gold", "silver", "platinum", "palladium",
        "crude oil", "wti", "brent", "natural gas",
        "copper", "aluminum", "zinc", "nickel",
        "wheat", "corn", "soybeans", "coffee", "sugar",
        "commodity", "commodities", "futures",
    ],
    Category.EARNINGS: [
        "earnings", "eps", "revenue", "profit", "loss",
        "quarterly results", "q1", "q2", "q3", "q4",
        "fiscal year", "fy", "beat estimates", "miss estimates",
        "guidance", "outlook", "forecast", "earnings call",
        "earnings report", "financial results",
    ],
    Category.IPO: [
        "ipo", "initial public offering", "going public",
        "direct listing", "spac", "special purpose acquisition",
        "ipo price", "ipo date", "public debut",
    ],
    Category.MACRO: [
        "fed", "federal reserve", "fomc", "powell",
        "interest rate", "rate hike", "rate cut",
        "inflation", "cpi", "ppi", "pce",
        "gdp", "unemployment", "jobs report", "nonfarm payroll",
        "recession", "economic", "economy",
        "treasury", "yield curve", "bond",
        "stimulus", "fiscal policy", "monetary policy",
    ],
    Category.ANALYST: [
        "upgrade", "downgrade", "initiated", "reiterate",
        "price target", "pt", "analyst", "rating",
        "buy rating", "sell rating", "hold rating",
        "outperform", "underperform", "neutral",
        "overweight", "underweight", "equal weight",
        "morgan stanley", "goldman sachs", "jp morgan",
        "bank of america", "citi", "barclays", "ubs",
        "deutsche bank", "credit suisse", "jefferies",
    ],
    Category.INSIDER: [
        "insider", "insider buy", "insider sell",
        "ceo buy", "cfo buy", "director buy",
        "form 4", "sec filing", "insider trading",
        "executive purchase", "executive sale",
    ],
    Category.OPTIONS: [
        "options", "calls", "puts", "strike",
        "expiry", "expiration", "opex",
        "gamma", "delta", "theta", "vega",
        "implied volatility", "iv", "options flow",
        "unusual options", "sweep", "block trade",
    ],
    Category.BREAKING: [
        "breaking", "just in", "flash", "urgent",
        "developing", "alert",
    ],
    Category.STOCKS: [
        "stock", "shares", "equity", "equities",
        "nasdaq", "nyse", "dow", "s&p", "spy",
        "russell", "market cap", "valuation",
    ],
}

# Tickers commonly associated with categories
TICKER_CATEGORIES: dict[str, Category] = {
    # Crypto
    "BTC": Category.CRYPTO,
    "ETH": Category.CRYPTO,
    "SOL": Category.CRYPTO,
    "ADA": Category.CRYPTO,
    "DOGE": Category.CRYPTO,
    "XRP": Category.CRYPTO,
    "DOT": Category.CRYPTO,
    "AVAX": Category.CRYPTO,
    "MATIC": Category.CRYPTO,
    "LINK": Category.CRYPTO,
    # Indices/ETFs
    "SPY": Category.STOCKS,
    "QQQ": Category.STOCKS,
    "DIA": Category.STOCKS,
    "IWM": Category.STOCKS,
    "VIX": Category.STOCKS,
    # Commodities
    "GLD": Category.COMMODITIES,
    "SLV": Category.COMMODITIES,
    "USO": Category.COMMODITIES,
    "UNG": Category.COMMODITIES,
}


def categorize_message(message: FinancialMessage) -> Category:
    """
    Determine the primary category for a message.

    Uses a scoring system to handle messages that match multiple categories.
    """
    text_lower = message.content.lower()
    category_scores: dict[Category, float] = defaultdict(float)

    # Score based on keyword matches
    for category, patterns in CATEGORY_PATTERNS.items():
        for pattern in patterns:
            if pattern in text_lower:
                # Breaking news gets higher weight
                if category == Category.BREAKING:
                    category_scores[category] += 5
                else:
                    category_scores[category] += 1

    # Score based on tickers
    for ticker in message.tickers:
        if ticker in TICKER_CATEGORIES:
            category_scores[TICKER_CATEGORIES[ticker]] += 3

    # If breaking news detected but other categories too, use the other category
    # but mark urgency (handled elsewhere)
    if category_scores[Category.BREAKING] > 0 and len(category_scores) > 1:
        breaking_score = category_scores.pop(Category.BREAKING)
        # Add bonus to other categories for being breaking
        for cat in category_scores:
            category_scores[cat] += breaking_score * 0.5

    # Find highest scoring category
    if category_scores:
        best_category = max(category_scores, key=category_scores.get)
        return best_category

    # Default to stocks if tickers present, otherwise general
    if message.tickers:
        return Category.STOCKS

    return Category.GENERAL


def organize_messages(
    messages: list[FinancialMessage],
    top_n: int = 20,
    include_duplicates: bool = False,
) -> OrganizedMessages:
    """
    Organize messages into categories and select top messages.

    Args:
        messages: List of analyzed messages
        top_n: Number of top messages to highlight
        include_duplicates: Whether to include duplicate messages

    Returns:
        OrganizedMessages object with categorized and ranked messages
    """
    result = OrganizedMessages()
    result.total_processed = len(messages)

    # Filter duplicates if requested
    if not include_duplicates:
        unique_messages = [m for m in messages if not m.is_duplicate]
        result.duplicates_removed = len(messages) - len(unique_messages)
        messages = unique_messages

    # Categorize each message
    for message in messages:
        message.category = categorize_message(message)

    # Store all messages
    result.all_messages = messages

    # Group by category
    for message in messages:
        if message.category not in result.by_category:
            result.by_category[message.category] = []
        result.by_category[message.category].append(message)

    # Sort each category by score
    for category in result.by_category:
        result.by_category[category].sort(key=lambda m: m.score, reverse=True)

    # Group by ticker
    for message in messages:
        for ticker in message.tickers:
            if ticker not in result.by_ticker:
                result.by_ticker[ticker] = []
            result.by_ticker[ticker].append(message)

    # Sort ticker groups by score
    for ticker in result.by_ticker:
        result.by_ticker[ticker].sort(key=lambda m: m.score, reverse=True)

    # Select top messages overall
    sorted_messages = sorted(messages, key=lambda m: m.score, reverse=True)
    result.top_messages = sorted_messages[:top_n]

    return result


def get_trending_tickers(organized: OrganizedMessages, top_n: int = 10) -> list[tuple[str, int, float]]:
    """
    Get trending tickers based on mention count and average score.

    Returns:
        List of (ticker, mention_count, avg_score) tuples
    """
    ticker_stats = []

    for ticker, messages in organized.by_ticker.items():
        count = len(messages)
        avg_score = sum(m.score for m in messages) / count if count > 0 else 0
        ticker_stats.append((ticker, count, round(avg_score, 2)))

    # Sort by count * avg_score (combined importance)
    ticker_stats.sort(key=lambda x: x[1] * x[2], reverse=True)

    return ticker_stats[:top_n]


def get_category_summary(organized: OrganizedMessages) -> dict[str, dict]:
    """
    Get summary statistics for each category.
    """
    summary = {}

    for category, messages in organized.by_category.items():
        if not messages:
            continue

        scores = [m.score for m in messages]
        summary[category.value] = {
            "count": len(messages),
            "avg_score": round(sum(scores) / len(scores), 2),
            "max_score": max(scores),
            "top_message": messages[0].content[:100] + "..." if len(messages[0].content) > 100 else messages[0].content,
        }

    return summary
