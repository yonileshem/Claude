"""
Input file parsers for various formats (txt, csv, tsv, json).
"""

import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Iterator
import hashlib

from .models import FinancialMessage


def generate_message_id(content: str, timestamp: str = "", source: str = "") -> str:
    """Generate a unique ID for a message."""
    unique_str = f"{content[:200]}{timestamp}{source}"
    return hashlib.md5(unique_str.encode()).hexdigest()[:12]


def parse_timestamp(timestamp_str: str) -> datetime | None:
    """Try to parse various timestamp formats."""
    if not timestamp_str:
        return None

    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y",
        "%m/%d/%Y %H:%M:%S",
        "%m/%d/%Y",
        "%d-%m-%Y %H:%M:%S",
        "%d %b %Y %H:%M:%S",
        "%d %b %Y",
        "%b %d, %Y %H:%M:%S",
        "%b %d, %Y",
    ]

    timestamp_str = timestamp_str.strip()

    for fmt in formats:
        try:
            return datetime.strptime(timestamp_str, fmt)
        except ValueError:
            continue

    # Try Unix timestamp
    try:
        ts = float(timestamp_str)
        if ts > 1e12:  # milliseconds
            ts = ts / 1000
        return datetime.fromtimestamp(ts)
    except (ValueError, OSError):
        pass

    return None


def parse_txt_file(file_path: Path) -> Iterator[FinancialMessage]:
    """
    Parse a text file with messages.

    Supports multiple formats:
    - One message per line
    - Messages separated by blank lines
    - Messages with optional metadata (timestamp, source) on preceding lines
    """
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()

    # Try to detect format
    lines = content.strip().split("\n")

    # Check if it looks like structured format with timestamps/sources
    # Pattern: lines starting with common prefixes
    timestamp_pattern = re.compile(
        r"^(timestamp|time|date|datetime|sent|received):\s*(.+)$", re.IGNORECASE
    )
    source_pattern = re.compile(
        r"^(source|from|channel|sender):\s*(.+)$", re.IGNORECASE
    )
    message_pattern = re.compile(
        r"^(message|content|text|body):\s*(.+)$", re.IGNORECASE
    )

    # Check if file has structured entries separated by blank lines
    if "\n\n" in content:
        blocks = content.split("\n\n")
        for i, block in enumerate(blocks):
            block = block.strip()
            if not block:
                continue

            timestamp_str = ""
            source = ""
            message_lines = []

            for line in block.split("\n"):
                ts_match = timestamp_pattern.match(line)
                src_match = source_pattern.match(line)
                msg_match = message_pattern.match(line)

                if ts_match:
                    timestamp_str = ts_match.group(2)
                elif src_match:
                    source = src_match.group(2)
                elif msg_match:
                    message_lines.append(msg_match.group(2))
                else:
                    message_lines.append(line)

            message_content = " ".join(message_lines).strip()
            if message_content:
                yield FinancialMessage(
                    id=generate_message_id(message_content, timestamp_str, source),
                    content=message_content,
                    source=source or file_path.stem,
                    timestamp=parse_timestamp(timestamp_str),
                    raw_timestamp=timestamp_str,
                )
    else:
        # Simple one-message-per-line format
        for i, line in enumerate(lines):
            line = line.strip()
            if line:
                yield FinancialMessage(
                    id=generate_message_id(line, str(i)),
                    content=line,
                    source=file_path.stem,
                )


def parse_csv_file(file_path: Path, delimiter: str = ",") -> Iterator[FinancialMessage]:
    """
    Parse a CSV/TSV file with messages.

    Tries to auto-detect column names for:
    - content/message/text/body
    - timestamp/time/date/datetime
    - source/from/channel/sender
    """
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        # Try to detect delimiter if not specified
        sample = f.read(4096)
        f.seek(0)

        # Auto-detect delimiter
        if delimiter == ",":
            if sample.count("\t") > sample.count(","):
                delimiter = "\t"
            elif sample.count(";") > sample.count(","):
                delimiter = ";"

        reader = csv.DictReader(f, delimiter=delimiter)

        # Map column names to our expected fields
        content_cols = ["content", "message", "text", "body", "msg", "notification"]
        timestamp_cols = ["timestamp", "time", "date", "datetime", "sent", "received", "created"]
        source_cols = ["source", "from", "channel", "sender", "origin", "app"]

        if reader.fieldnames is None:
            return

        # Find matching columns (case-insensitive)
        fieldnames_lower = {f.lower(): f for f in reader.fieldnames}

        content_col = None
        timestamp_col = None
        source_col = None

        for col in content_cols:
            if col in fieldnames_lower:
                content_col = fieldnames_lower[col]
                break

        for col in timestamp_cols:
            if col in fieldnames_lower:
                timestamp_col = fieldnames_lower[col]
                break

        for col in source_cols:
            if col in fieldnames_lower:
                source_col = fieldnames_lower[col]
                break

        # If no content column found, use the first column or largest column
        if not content_col:
            content_col = reader.fieldnames[0]

        for i, row in enumerate(reader):
            content = row.get(content_col, "").strip()
            if not content:
                continue

            timestamp_str = row.get(timestamp_col, "") if timestamp_col else ""
            source = row.get(source_col, "") if source_col else file_path.stem

            yield FinancialMessage(
                id=generate_message_id(content, timestamp_str, source),
                content=content,
                source=source or file_path.stem,
                timestamp=parse_timestamp(timestamp_str),
                raw_timestamp=timestamp_str,
            )


def parse_json_file(file_path: Path) -> Iterator[FinancialMessage]:
    """
    Parse a JSON file with messages.

    Supports:
    - Array of message objects
    - Array of strings
    - Object with a "messages" or "data" array
    - Telegram export format
    """
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        data = json.load(f)

    # Content field names to look for
    content_keys = ["content", "message", "text", "body", "msg", "notification"]
    timestamp_keys = ["timestamp", "time", "date", "datetime", "sent", "received", "created", "date_unixtime"]
    source_keys = ["source", "from", "channel", "sender", "origin", "app", "from_id", "chat"]

    def extract_message(obj: dict, index: int) -> FinancialMessage | None:
        """Extract a message from a JSON object."""
        content = None
        timestamp_str = ""
        source = ""

        # Handle Telegram export format
        if "from" in obj and isinstance(obj.get("text"), (str, list)):
            text = obj["text"]
            if isinstance(text, list):
                # Telegram can have mixed content (text + entities)
                text = "".join(
                    t if isinstance(t, str) else t.get("text", "")
                    for t in text
                )
            content = text
            source = obj.get("from", "") or obj.get("from_id", "")
            timestamp_str = str(obj.get("date", "") or obj.get("date_unixtime", ""))
        else:
            # Generic format
            for key in content_keys:
                if key in obj:
                    content = str(obj[key])
                    break

            for key in timestamp_keys:
                if key in obj:
                    timestamp_str = str(obj[key])
                    break

            for key in source_keys:
                if key in obj:
                    source = str(obj[key])
                    break

        if not content or not content.strip():
            return None

        return FinancialMessage(
            id=generate_message_id(content, timestamp_str, source),
            content=content.strip(),
            source=source or file_path.stem,
            timestamp=parse_timestamp(timestamp_str),
            raw_timestamp=timestamp_str,
        )

    messages = []

    # Handle different structures
    if isinstance(data, list):
        messages = data
    elif isinstance(data, dict):
        # Telegram export format
        if "messages" in data:
            messages = data["messages"]
        elif "data" in data:
            messages = data["data"]
        elif "items" in data:
            messages = data["items"]
        elif "notifications" in data:
            messages = data["notifications"]
        else:
            # Single message object
            messages = [data]

    for i, item in enumerate(messages):
        if isinstance(item, str):
            yield FinancialMessage(
                id=generate_message_id(item, str(i)),
                content=item,
                source=file_path.stem,
            )
        elif isinstance(item, dict):
            msg = extract_message(item, i)
            if msg:
                yield msg


def parse_file(file_path: str | Path) -> list[FinancialMessage]:
    """
    Parse a file and return list of messages.

    Auto-detects format based on file extension.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    suffix = file_path.suffix.lower()

    if suffix == ".json":
        return list(parse_json_file(file_path))
    elif suffix == ".csv":
        return list(parse_csv_file(file_path, delimiter=","))
    elif suffix in (".tsv", ".tab"):
        return list(parse_csv_file(file_path, delimiter="\t"))
    elif suffix == ".txt":
        return list(parse_txt_file(file_path))
    else:
        # Try to guess based on content
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            first_char = f.read(1)

        if first_char in "[{":
            return list(parse_json_file(file_path))
        else:
            return list(parse_txt_file(file_path))


def parse_multiple_files(file_paths: list[str | Path]) -> list[FinancialMessage]:
    """Parse multiple files and combine results."""
    all_messages = []
    for path in file_paths:
        try:
            messages = parse_file(path)
            all_messages.extend(messages)
        except Exception as e:
            print(f"Warning: Failed to parse {path}: {e}")
    return all_messages
