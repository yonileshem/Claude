"""
Data models for financial messages.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum


class Category(Enum):
    """Categories for financial messages."""
    STOCKS = "stocks"
    CRYPTO = "crypto"
    FOREX = "forex"
    COMMODITIES = "commodities"
    EARNINGS = "earnings"
    IPO = "ipo"
    MACRO = "macro"  # macroeconomic news
    ANALYST = "analyst"  # analyst ratings/upgrades/downgrades
    INSIDER = "insider"  # insider trading
    OPTIONS = "options"
    BREAKING = "breaking"  # breaking news
    GENERAL = "general"


class Urgency(Enum):
    """Urgency level of the message."""
    CRITICAL = 4  # Breaking news, major moves
    HIGH = 3      # Significant events
    MEDIUM = 2    # Notable updates
    LOW = 1       # General information


@dataclass
class FinancialMessage:
    """Represents a single financial message."""
    id: str
    content: str
    source: str = ""
    timestamp: Optional[datetime] = None
    raw_timestamp: str = ""

    # Analysis results (populated after processing)
    category: Category = Category.GENERAL
    urgency: Urgency = Urgency.LOW
    score: float = 0.0

    # Extracted entities
    tickers: list[str] = field(default_factory=list)
    prices: list[str] = field(default_factory=list)
    percentages: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)

    # Metadata
    is_duplicate: bool = False
    duplicate_of: Optional[str] = None

    def __post_init__(self):
        if not self.id:
            self.id = str(hash(self.content[:100] + str(self.timestamp)))

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "content": self.content,
            "source": self.source,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "category": self.category.value,
            "urgency": self.urgency.name,
            "score": self.score,
            "tickers": self.tickers,
            "prices": self.prices,
            "percentages": self.percentages,
            "keywords": self.keywords,
            "is_duplicate": self.is_duplicate,
        }


@dataclass
class OrganizedMessages:
    """Container for organized and processed messages."""
    all_messages: list[FinancialMessage] = field(default_factory=list)
    top_messages: list[FinancialMessage] = field(default_factory=list)
    by_category: dict[Category, list[FinancialMessage]] = field(default_factory=dict)
    by_ticker: dict[str, list[FinancialMessage]] = field(default_factory=dict)
    duplicates_removed: int = 0
    total_processed: int = 0

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "summary": {
                "total_processed": self.total_processed,
                "duplicates_removed": self.duplicates_removed,
                "unique_messages": len(self.all_messages),
                "top_messages_count": len(self.top_messages),
            },
            "top_messages": [m.to_dict() for m in self.top_messages],
            "by_category": {
                cat.value: [m.to_dict() for m in msgs]
                for cat, msgs in self.by_category.items()
            },
            "by_ticker": {
                ticker: [m.to_dict() for m in msgs]
                for ticker, msgs in self.by_ticker.items()
            },
        }
