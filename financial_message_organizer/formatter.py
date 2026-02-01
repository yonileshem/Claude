"""
Output formatting for organized messages.

Supports multiple output formats:
- Console (colored, human-readable)
- JSON
- CSV
- Markdown
"""

import json
import csv
import io
from datetime import datetime

from .models import FinancialMessage, OrganizedMessages, Category, Urgency
from .categorizer import get_trending_tickers, get_category_summary


# ANSI color codes
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    GRAY = "\033[90m"


URGENCY_COLORS = {
    Urgency.CRITICAL: Colors.RED,
    Urgency.HIGH: Colors.YELLOW,
    Urgency.MEDIUM: Colors.CYAN,
    Urgency.LOW: Colors.GRAY,
}

CATEGORY_COLORS = {
    Category.BREAKING: Colors.RED,
    Category.CRYPTO: Colors.MAGENTA,
    Category.STOCKS: Colors.BLUE,
    Category.EARNINGS: Colors.GREEN,
    Category.MACRO: Colors.YELLOW,
    Category.ANALYST: Colors.CYAN,
    Category.IPO: Colors.GREEN,
    Category.OPTIONS: Colors.MAGENTA,
    Category.INSIDER: Colors.YELLOW,
    Category.FOREX: Colors.BLUE,
    Category.COMMODITIES: Colors.YELLOW,
    Category.GENERAL: Colors.GRAY,
}


def format_message_console(message: FinancialMessage, show_details: bool = True, use_color: bool = True) -> str:
    """Format a single message for console output."""
    lines = []

    # Color setup
    urgency_color = URGENCY_COLORS.get(message.urgency, "") if use_color else ""
    category_color = CATEGORY_COLORS.get(message.category, "") if use_color else ""
    reset = Colors.RESET if use_color else ""
    bold = Colors.BOLD if use_color else ""

    # Header line with score and urgency
    urgency_badge = f"[{message.urgency.name}]"
    score_str = f"Score: {message.score}"
    header = f"{urgency_color}{bold}{urgency_badge}{reset} {score_str}"

    # Category and tickers
    category_str = f"{category_color}#{message.category.value}{reset}"
    ticker_str = " ".join(f"${t}" for t in message.tickers) if message.tickers else ""

    meta_line = f"  {category_str}"
    if ticker_str:
        meta_line += f"  {ticker_str}"
    if message.source:
        meta_line += f"  {Colors.GRAY if use_color else ''}via {message.source}{reset}"
    if message.timestamp:
        meta_line += f"  {Colors.GRAY if use_color else ''}{message.timestamp.strftime('%Y-%m-%d %H:%M')}{reset}"

    lines.append(header)
    lines.append(meta_line)

    # Content (truncated if too long)
    content = message.content
    if len(content) > 300:
        content = content[:297] + "..."
    lines.append(f"  {content}")

    if show_details and (message.percentages or message.prices):
        details = []
        if message.percentages:
            details.append(f"Moves: {', '.join(message.percentages[:3])}")
        if message.prices:
            details.append(f"Prices: {', '.join(message.prices[:3])}")
        lines.append(f"  {Colors.GRAY if use_color else ''}{' | '.join(details)}{reset}")

    lines.append("")  # Empty line separator

    return "\n".join(lines)


def format_console(organized: OrganizedMessages, use_color: bool = True) -> str:
    """Format organized messages for console output."""
    lines = []
    bold = Colors.BOLD if use_color else ""
    reset = Colors.RESET if use_color else ""
    cyan = Colors.CYAN if use_color else ""
    green = Colors.GREEN if use_color else ""

    # Header
    lines.append(f"{bold}{'='*60}{reset}")
    lines.append(f"{bold}FINANCIAL MESSAGE ORGANIZER - RESULTS{reset}")
    lines.append(f"{bold}{'='*60}{reset}")
    lines.append("")

    # Summary stats
    lines.append(f"{cyan}SUMMARY{reset}")
    lines.append(f"  Total messages processed: {organized.total_processed}")
    lines.append(f"  Duplicates removed: {organized.duplicates_removed}")
    lines.append(f"  Unique messages: {len(organized.all_messages)}")
    lines.append("")

    # Trending tickers
    trending = get_trending_tickers(organized, top_n=10)
    if trending:
        lines.append(f"{cyan}TRENDING TICKERS{reset}")
        for ticker, count, avg_score in trending[:10]:
            lines.append(f"  ${ticker}: {count} mentions, avg score: {avg_score}")
        lines.append("")

    # Category summary
    cat_summary = get_category_summary(organized)
    if cat_summary:
        lines.append(f"{cyan}CATEGORY BREAKDOWN{reset}")
        for cat_name, stats in sorted(cat_summary.items(), key=lambda x: x[1]['count'], reverse=True):
            lines.append(f"  {cat_name}: {stats['count']} messages, avg score: {stats['avg_score']}")
        lines.append("")

    # Top messages
    lines.append(f"{green}{bold}TOP {len(organized.top_messages)} MESSAGES{reset}")
    lines.append(f"{'-'*60}")
    lines.append("")

    for i, msg in enumerate(organized.top_messages, 1):
        lines.append(f"{bold}#{i}{reset}")
        lines.append(format_message_console(msg, show_details=True, use_color=use_color))

    return "\n".join(lines)


def format_json(organized: OrganizedMessages, indent: int = 2) -> str:
    """Format organized messages as JSON."""
    data = organized.to_dict()

    # Add trending tickers
    trending = get_trending_tickers(organized, top_n=20)
    data["trending_tickers"] = [
        {"ticker": t, "mentions": c, "avg_score": s}
        for t, c, s in trending
    ]

    # Add category summary
    data["category_summary"] = get_category_summary(organized)

    return json.dumps(data, indent=indent, default=str)


def format_csv(organized: OrganizedMessages) -> str:
    """Format messages as CSV."""
    output = io.StringIO()
    writer = csv.writer(output)

    # Header
    writer.writerow([
        "rank", "score", "urgency", "category", "tickers",
        "content", "source", "timestamp", "percentages", "prices"
    ])

    # All messages sorted by score
    sorted_messages = sorted(organized.all_messages, key=lambda m: m.score, reverse=True)

    for i, msg in enumerate(sorted_messages, 1):
        writer.writerow([
            i,
            msg.score,
            msg.urgency.name,
            msg.category.value,
            ",".join(msg.tickers),
            msg.content,
            msg.source,
            msg.timestamp.isoformat() if msg.timestamp else "",
            ",".join(msg.percentages),
            ",".join(msg.prices),
        ])

    return output.getvalue()


def format_markdown(organized: OrganizedMessages) -> str:
    """Format organized messages as Markdown."""
    lines = []

    # Header
    lines.append("# Financial Message Analysis Report")
    lines.append("")
    lines.append(f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")
    lines.append("")

    # Summary
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- **Total messages processed:** {organized.total_processed}")
    lines.append(f"- **Duplicates removed:** {organized.duplicates_removed}")
    lines.append(f"- **Unique messages:** {len(organized.all_messages)}")
    lines.append("")

    # Trending tickers
    trending = get_trending_tickers(organized, top_n=10)
    if trending:
        lines.append("## Trending Tickers")
        lines.append("")
        lines.append("| Ticker | Mentions | Avg Score |")
        lines.append("|--------|----------|-----------|")
        for ticker, count, avg_score in trending:
            lines.append(f"| ${ticker} | {count} | {avg_score} |")
        lines.append("")

    # Category breakdown
    cat_summary = get_category_summary(organized)
    if cat_summary:
        lines.append("## Category Breakdown")
        lines.append("")
        lines.append("| Category | Count | Avg Score | Max Score |")
        lines.append("|----------|-------|-----------|-----------|")
        for cat_name, stats in sorted(cat_summary.items(), key=lambda x: x[1]['count'], reverse=True):
            lines.append(f"| {cat_name} | {stats['count']} | {stats['avg_score']} | {stats['max_score']} |")
        lines.append("")

    # Top messages
    lines.append(f"## Top {len(organized.top_messages)} Messages")
    lines.append("")

    for i, msg in enumerate(organized.top_messages, 1):
        urgency_emoji = {
            Urgency.CRITICAL: "🔴",
            Urgency.HIGH: "🟠",
            Urgency.MEDIUM: "🟡",
            Urgency.LOW: "⚪",
        }.get(msg.urgency, "⚪")

        lines.append(f"### {i}. {urgency_emoji} Score: {msg.score} | {msg.category.value.upper()}")
        lines.append("")

        if msg.tickers:
            lines.append(f"**Tickers:** {', '.join(f'${t}' for t in msg.tickers)}")
        if msg.source:
            lines.append(f"**Source:** {msg.source}")
        if msg.timestamp:
            lines.append(f"**Time:** {msg.timestamp.strftime('%Y-%m-%d %H:%M')}")
        lines.append("")
        lines.append(f"> {msg.content}")
        lines.append("")

        if msg.percentages:
            lines.append(f"*Moves: {', '.join(msg.percentages[:5])}*")
        lines.append("")
        lines.append("---")
        lines.append("")

    return "\n".join(lines)


def format_output(organized: OrganizedMessages, format_type: str = "console", **kwargs) -> str:
    """
    Format organized messages in the specified format.

    Args:
        organized: OrganizedMessages object
        format_type: One of "console", "json", "csv", "markdown"
        **kwargs: Additional format-specific options

    Returns:
        Formatted string
    """
    formatters = {
        "console": lambda o: format_console(o, use_color=kwargs.get("use_color", True)),
        "json": lambda o: format_json(o, indent=kwargs.get("indent", 2)),
        "csv": format_csv,
        "markdown": format_markdown,
        "md": format_markdown,
    }

    formatter = formatters.get(format_type.lower())
    if not formatter:
        raise ValueError(f"Unknown format: {format_type}. Supported: {list(formatters.keys())}")

    return formatter(organized)
