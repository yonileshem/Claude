# Financial Message Organizer

A Python tool to process, analyze, categorize, and rank financial messages from Telegram channels and push notifications.

## Features

- **Multi-format input**: Supports JSON, CSV, TSV, and TXT files
- **Smart parsing**: Auto-detects file formats and column mappings
- **Entity extraction**: Automatically extracts stock tickers, prices, and percentage moves
- **Intelligent scoring**: Ranks messages by importance based on keywords, entities, and source reliability
- **Category classification**: Organizes messages into categories (stocks, crypto, earnings, macro, etc.)
- **Duplicate detection**: Identifies and removes similar/duplicate messages
- **Multiple output formats**: Console (colored), JSON, CSV, and Markdown
- **Filtering**: Filter by category, ticker, or minimum score

## Installation

No external dependencies required - uses Python 3.10+ standard library only.

```bash
git clone <repo-url>
cd financial-message-organizer
```

## Usage

### Basic Usage

```bash
# Process a single file
python main.py messages.json

# Process multiple files
python main.py telegram_export.json notifications.csv alerts.txt

# Use glob patterns
python main.py data/*.json
```

### Output Formats

```bash
# Console output (default, with colors)
python main.py messages.json

# JSON output
python main.py messages.json --format json

# CSV output
python main.py messages.json --format csv > output.csv

# Markdown report
python main.py messages.json --format markdown --output report.md
```

### Filtering

```bash
# Show only crypto messages
python main.py messages.json --category crypto

# Show only messages mentioning specific ticker
python main.py messages.json --ticker TSLA

# Show only high-scoring messages
python main.py messages.json --min-score 15
```

### Options

```
-f, --format       Output format: console, json, csv, markdown (default: console)
-o, --output       Write output to file instead of stdout
-t, --top          Number of top messages to highlight (default: 20)
--no-duplicates    Remove duplicate/similar messages
--no-color         Disable colored output (console only)
--category         Filter to specific category
--ticker           Filter to messages mentioning specific ticker
--min-score        Only show messages with score >= value
-v, --verbose      Show verbose processing information
```

## Input File Formats

### JSON

```json
{
  "messages": [
    {
      "content": "BREAKING: $TSLA surges 15% on earnings beat",
      "source": "Bloomberg",
      "timestamp": "2024-01-02T09:30:00Z"
    }
  ]
}
```

Also supports Telegram export format and arrays of message objects.

### CSV/TSV

```csv
timestamp,source,message
2024-01-02 09:30:00,Bloomberg,$TSLA surges 15% on earnings beat
```

Column names are auto-detected (content/message/text, timestamp/time/date, source/from/channel).

### TXT

```
source: Bloomberg
timestamp: 2024-01-02 09:30
message: BREAKING: $TSLA surges 15% on earnings beat

source: CNBC
timestamp: 2024-01-02 10:00
message: $AAPL upgraded to Buy at Goldman Sachs
```

Also supports simple one-message-per-line format.

## Scoring System

Messages are scored based on:

- **High-importance keywords** (3 points each): breaking, crash, surge, halt, earnings beat/miss, etc.
- **Medium-importance keywords** (1 point each): earnings, upgrade, downgrade, bullish, etc.
- **Tickers mentioned** (2 points each, max 10)
- **Prices mentioned** (1 point each, max 5)
- **Percentage moves** (2 points each, max 6, bonus for large moves)
- **Source reliability** (multiplier based on source reputation)

## Categories

- `stocks` - General stock market news
- `crypto` - Cryptocurrency news
- `earnings` - Earnings reports and guidance
- `macro` - Macroeconomic news (Fed, inflation, GDP)
- `analyst` - Analyst upgrades/downgrades
- `options` - Options flow and unusual activity
- `insider` - Insider trading activity
- `ipo` - IPOs and SPACs
- `forex` - Currency markets
- `commodities` - Commodities (gold, oil, etc.)
- `breaking` - Breaking/urgent news

## Examples

See the `examples/` directory for sample input files:
- `sample_messages.json` - JSON format example
- `sample_notifications.csv` - CSV format example
- `telegram_messages.txt` - TXT format example

## License

MIT License
