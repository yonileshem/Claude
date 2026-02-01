#!/usr/bin/env python3
"""
Financial Message Organizer

A tool to process, analyze, categorize, and rank financial messages
from Telegram and push notifications.

Usage:
    python main.py <input_files> [options]

Examples:
    python main.py messages.json
    python main.py telegram_export.json --format json --top 30
    python main.py data/*.txt --format markdown --output report.md
"""

from financial_message_organizer.cli import main

if __name__ == "__main__":
    main()
