# Binance Futures Testnet Trading Bot

A Python CLI application that places **Market** and **Limit** orders on the **Binance Futures Testnet (USDT-M)** with structured logging, robust error handling, and an enhanced interactive mode.

---

## Prerequisites

- **Python 3.9+**
- A **Binance Futures Testnet** account with API credentials
  - Register at: <https://testnet.binancefuture.com/>
  - Sign in with your **GitHub** account
  - Navigate to **API Key** → **Generate HMAC_SHA256 Key**

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/Trading-Bot-Task.git
cd Trading-Bot-Task
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

```bash
cp .env.example .env
```

Open `.env` and replace the placeholder values with your testnet API key and secret:

```
BINANCE_TESTNET_API_KEY=your_actual_key
BINANCE_TESTNET_API_SECRET=your_actual_secret
```

---

## Usage

### Direct Mode — Place a Market Order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Direct Mode — Place a Limit Order

```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.5 --price 2500
```

### Direct Mode — With Confirmation Prompt

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01 --confirm
```

### Interactive Mode

```bash
python cli.py --interactive
```

Interactive mode provides:
- Step-by-step guided prompts with real-time validation
- Color-coded output for BUY (green) and SELL (red)
- Order confirmation before placement
- Option to place multiple orders in one session

### View Help

```bash
python cli.py --help
```

### CLI Arguments

| Argument        | Required | Description                                |
|----------------|----------|--------------------------------------------|
| `--symbol`     | Yes*     | Trading pair (e.g. `BTCUSDT`, `ETHUSDT`)   |
| `--side`       | Yes*     | `BUY` or `SELL`                            |
| `--type`       | Yes*     | `MARKET` or `LIMIT`                        |
| `--quantity`   | Yes*     | Order quantity (positive number)           |
| `--price`      | No       | Order price (required for `LIMIT` orders)  |
| `--confirm`    | No       | Ask for confirmation before placing        |
| `--interactive` / `-i` | No | Launch interactive guided mode        |

*\*Not required when using `--interactive` mode.*

---

## Running Tests

The project includes a comprehensive test suite covering validators, API client, order logic, and CLI argument parsing.

```bash
# Run all tests with verbose output
pytest tests/ -v

# Run a specific test file
pytest tests/test_validators.py -v

# Run with short summary
pytest tests/ --tb=short
```

### Test Coverage

| Module           | Tests | Coverage |
|-----------------|-------|----------|
| `validators.py` | 30    | ~100%    |
| `client.py`     | 16    | ~90%     |
| `orders.py`     | 10    | ~90%     |
| `cli.py`        | 12    | ~80%     |

---

## Project Structure

```
Trading-Bot-Task/
├── bot/
│   ├── __init__.py            # Package initialisation
│   ├── client.py              # Binance API client (HMAC signing, HTTP, errors)
│   ├── orders.py              # Order placement logic & rich-formatted output
│   ├── validators.py          # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py      # Dual-handler logging (console + rotating file)
├── tests/
│   ├── __init__.py
│   ├── test_validators.py     # Validation edge cases & error messages
│   ├── test_client.py         # API signing & mocked HTTP tests
│   ├── test_orders.py         # Order param building & response parsing
│   └── test_cli.py            # CLI argument parsing & integration tests
├── cli.py                     # CLI entry point (argparse + interactive mode)
├── logs/                      # Auto-created log directory
│   └── trading_bot.log        # Detailed log file (DEBUG level)
├── .env.example               # API credential template
├── .gitignore                 # Ignore .env, __pycache__, etc.
├── requirements.txt           # Python dependencies
├── Requirement.md             # Original task specification
└── README.md                  # This file
```

---

## Logging

All API requests, responses, and errors are logged to `logs/trading_bot.log` at **DEBUG** level. The console shows **INFO** level messages for quick feedback.

Log files are automatically rotated at 5 MB with 3 backup files retained.

---

## Assumptions

1. **Testnet only** – This bot targets `https://testnet.binancefuture.com`. Do not use with real funds.
2. **USDT-M Futures** – Only USDT-margined futures endpoints (`/fapi/v1/`) are used.
3. **Direct REST calls** – Uses the `requests` library directly (not `python-binance`) for transparency.
4. **Time-in-force** – LIMIT orders default to `GTC` (Good Till Cancelled).
5. **No persistent state** – The bot is stateless; each run places a single order (or multiple in interactive mode).

---

## License

See [LICENSE](./LICENSE) for details.