"""
Unit tests for cli.py module.

Tests argument parsing, validation flow, and error
handling. Uses mocks to avoid real API calls.
"""

import sys
from unittest.mock import MagicMock, patch

import pytest

from cli import build_parser, main


# ──────────────────────────────────────────────────────────────
# Argument parser
# ──────────────────────────────────────────────────────────────


class TestBuildParser:
    """Tests for the CLI argument parser."""

    def test_market_order_args(self):
        parser = build_parser()
        args = parser.parse_args([
            "--symbol", "BTCUSDT",
            "--side", "BUY",
            "--type", "MARKET",
            "--quantity", "0.01",
        ])
        assert args.symbol == "BTCUSDT"
        assert args.side == "BUY"
        assert args.order_type == "MARKET"
        assert args.quantity == 0.01
        assert args.price is None

    def test_limit_order_args(self):
        parser = build_parser()
        args = parser.parse_args([
            "--symbol", "ETHUSDT",
            "--side", "SELL",
            "--type", "LIMIT",
            "--quantity", "0.5",
            "--price", "2500",
        ])
        assert args.symbol == "ETHUSDT"
        assert args.side == "SELL"
        assert args.order_type == "LIMIT"
        assert args.quantity == 0.5
        assert args.price == 2500.0

    def test_interactive_flag(self):
        parser = build_parser()
        args = parser.parse_args(["--interactive"])
        assert args.interactive is True

    def test_short_interactive_flag(self):
        parser = build_parser()
        args = parser.parse_args(["-i"])
        assert args.interactive is True

    def test_confirm_flag(self):
        parser = build_parser()
        args = parser.parse_args([
            "--symbol", "BTCUSDT",
            "--side", "BUY",
            "--type", "MARKET",
            "--quantity", "0.01",
            "--confirm",
        ])
        assert args.confirm is True

    def test_invalid_side_exits(self):
        parser = build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args([
                "--symbol", "BTCUSDT",
                "--side", "HOLD",
                "--type", "MARKET",
                "--quantity", "0.01",
            ])

    def test_invalid_type_exits(self):
        parser = build_parser()
        with pytest.raises(SystemExit):
            parser.parse_args([
                "--symbol", "BTCUSDT",
                "--side", "BUY",
                "--type", "STOP",
                "--quantity", "0.01",
            ])

    def test_help_text(self, capsys):
        parser = build_parser()
        with pytest.raises(SystemExit) as exc_info:
            parser.parse_args(["--help"])
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "Binance Futures Testnet" in captured.out
        assert "--symbol" in captured.out


# ──────────────────────────────────────────────────────────────
# main() — integration-like tests (all external calls mocked)
# ──────────────────────────────────────────────────────────────


class TestMain:
    """Tests for the main() entry point."""

    @patch("cli.load_dotenv")
    @patch("cli.setup_logging")
    @patch("cli.place_order")
    @patch("cli.BinanceClient")
    @patch.dict("os.environ", {
        "BINANCE_TESTNET_API_KEY": "test_key",
        "BINANCE_TESTNET_API_SECRET": "test_secret",
    })
    def test_successful_market_order(self, mock_client_cls, mock_place, mock_log, mock_dotenv):
        """Main should parse args, validate, and call place_order."""
        mock_log.return_value = MagicMock()
        mock_client_cls.return_value = MagicMock()

        with patch("sys.argv", [
            "cli.py",
            "--symbol", "BTCUSDT",
            "--side", "BUY",
            "--type", "MARKET",
            "--quantity", "0.01",
        ]):
            main()

        mock_place.assert_called_once()
        call_kwargs = mock_place.call_args[1]
        assert call_kwargs["symbol"] == "BTCUSDT"
        assert call_kwargs["side"] == "BUY"
        assert call_kwargs["order_type"] == "MARKET"

    @patch("cli.load_dotenv")
    @patch("cli.setup_logging")
    @patch.dict("os.environ", {}, clear=True)
    def test_missing_credentials_exits(self, mock_log, mock_dotenv):
        """Should exit with code 1 when API keys are not set."""
        mock_log.return_value = MagicMock()

        with patch("sys.argv", [
            "cli.py",
            "--symbol", "BTCUSDT",
            "--side", "BUY",
            "--type", "MARKET",
            "--quantity", "0.01",
        ]):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 1

    @patch("cli.load_dotenv")
    @patch("cli.setup_logging")
    def test_missing_required_args_exits(self, mock_log, mock_dotenv):
        """Should exit when required args are missing in direct mode."""
        mock_log.return_value = MagicMock()

        with patch("sys.argv", ["cli.py", "--symbol", "BTCUSDT"]):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 1

    @patch("cli.load_dotenv")
    @patch("cli.setup_logging")
    def test_validation_error_exits(self, mock_log, mock_dotenv):
        """Should exit with code 1 on validation failure."""
        mock_log.return_value = MagicMock()

        with patch("sys.argv", [
            "cli.py",
            "--symbol", "",
            "--side", "BUY",
            "--type", "MARKET",
            "--quantity", "0.01",
        ]):
            with pytest.raises(SystemExit) as exc_info:
                main()
            assert exc_info.value.code == 1
