"""
Command-line interface for the Financial Message Organizer.
"""

import argparse
import sys
from pathlib import Path

from .parsers import parse_file, parse_multiple_files
from .analyzer import analyze_messages
from .categorizer import organize_messages
from .formatter import format_output


def main():
    parser = argparse.ArgumentParser(
        description="Organize, analyze, and rank financial messages from various sources.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s messages.json
  %(prog)s telegram_export.json notifications.csv --format json
  %(prog)s *.txt --top 50 --output results.md --format markdown
  %(prog)s data/*.json --no-duplicates --format csv > output.csv
        """
    )

    parser.add_argument(
        "files",
        nargs="+",
        help="Input files to process (supports .json, .csv, .tsv, .txt)"
    )

    parser.add_argument(
        "-f", "--format",
        choices=["console", "json", "csv", "markdown", "md"],
        default="console",
        help="Output format (default: console)"
    )

    parser.add_argument(
        "-o", "--output",
        type=str,
        help="Output file (default: stdout)"
    )

    parser.add_argument(
        "-t", "--top",
        type=int,
        default=20,
        help="Number of top messages to highlight (default: 20)"
    )

    parser.add_argument(
        "--no-duplicates",
        action="store_true",
        help="Remove duplicate/similar messages"
    )

    parser.add_argument(
        "--include-duplicates",
        action="store_true",
        help="Include duplicate messages in output"
    )

    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output (console format only)"
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Show verbose processing information"
    )

    parser.add_argument(
        "--category",
        type=str,
        help="Filter to specific category (e.g., crypto, stocks, earnings)"
    )

    parser.add_argument(
        "--ticker",
        type=str,
        help="Filter to messages mentioning specific ticker (e.g., AAPL, TSLA)"
    )

    parser.add_argument(
        "--min-score",
        type=float,
        help="Only show messages with score >= this value"
    )

    args = parser.parse_args()

    # Expand glob patterns and validate files
    input_files = []
    for pattern in args.files:
        path = Path(pattern)
        if path.exists():
            input_files.append(path)
        else:
            # Try glob expansion
            matches = list(Path(".").glob(pattern))
            if matches:
                input_files.extend(matches)
            else:
                print(f"Warning: No files found matching '{pattern}'", file=sys.stderr)

    if not input_files:
        print("Error: No input files found", file=sys.stderr)
        sys.exit(1)

    if args.verbose:
        print(f"Processing {len(input_files)} file(s)...", file=sys.stderr)

    # Parse all files
    try:
        messages = parse_multiple_files(input_files)
    except Exception as e:
        print(f"Error parsing files: {e}", file=sys.stderr)
        sys.exit(1)

    if not messages:
        print("No messages found in input files", file=sys.stderr)
        sys.exit(1)

    if args.verbose:
        print(f"Parsed {len(messages)} messages", file=sys.stderr)

    # Analyze messages
    remove_duplicates = args.no_duplicates or not args.include_duplicates
    messages = analyze_messages(messages, remove_duplicates=remove_duplicates)

    if args.verbose:
        unique_count = sum(1 for m in messages if not m.is_duplicate)
        print(f"After analysis: {unique_count} unique messages", file=sys.stderr)

    # Organize messages
    organized = organize_messages(
        messages,
        top_n=args.top,
        include_duplicates=args.include_duplicates,
    )

    # Apply filters
    if args.category:
        from .models import Category
        try:
            target_category = Category(args.category.lower())
            if target_category in organized.by_category:
                filtered_messages = organized.by_category[target_category]
                organized.all_messages = filtered_messages
                organized.top_messages = sorted(filtered_messages, key=lambda m: m.score, reverse=True)[:args.top]
            else:
                print(f"No messages found in category: {args.category}", file=sys.stderr)
                sys.exit(1)
        except ValueError:
            print(f"Unknown category: {args.category}", file=sys.stderr)
            print(f"Available: {', '.join(c.value for c in Category)}", file=sys.stderr)
            sys.exit(1)

    if args.ticker:
        ticker = args.ticker.upper().lstrip("$")
        if ticker in organized.by_ticker:
            filtered_messages = organized.by_ticker[ticker]
            organized.all_messages = filtered_messages
            organized.top_messages = sorted(filtered_messages, key=lambda m: m.score, reverse=True)[:args.top]
        else:
            print(f"No messages found for ticker: ${ticker}", file=sys.stderr)
            available_tickers = list(organized.by_ticker.keys())[:20]
            if available_tickers:
                print(f"Available tickers: {', '.join('$' + t for t in available_tickers)}", file=sys.stderr)
            sys.exit(1)

    if args.min_score is not None:
        organized.all_messages = [m for m in organized.all_messages if m.score >= args.min_score]
        organized.top_messages = [m for m in organized.top_messages if m.score >= args.min_score]

    # Format output
    try:
        output = format_output(
            organized,
            format_type=args.format,
            use_color=not args.no_color,
        )
    except Exception as e:
        print(f"Error formatting output: {e}", file=sys.stderr)
        sys.exit(1)

    # Write output
    if args.output:
        output_path = Path(args.output)
        output_path.write_text(output, encoding="utf-8")
        if args.verbose:
            print(f"Output written to: {output_path}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
