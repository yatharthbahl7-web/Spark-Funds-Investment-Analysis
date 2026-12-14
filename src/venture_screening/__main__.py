"""Command-line entry point for the market screen."""

import argparse
from pathlib import Path

from .pipeline import DEFAULT_MARKETS, ScreenConfig, run_screen
from .reporting import write_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Screen historical funding by round type, market, and sector.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/demo"), help="directory containing the three source tables")
    parser.add_argument("--output-dir", type=Path, default=Path("output/demo"), help="directory for the CSVs, audit, and dashboard")
    parser.add_argument("--min-round-usd", type=float, default=5_000_000)
    parser.add_argument("--max-round-usd", type=float, default=15_000_000)
    parser.add_argument("--markets", default=",".join(DEFAULT_MARKETS), help="comma-separated ISO alpha-3 country codes")
    parser.add_argument("--market-pool-size", default=9, type=int, help="number of globally ranked markets to consider")
    parser.add_argument("--market-limit", default=3, type=int, help="maximum number of shortlisted markets")
    args = parser.parse_args()

    try:
        config = ScreenConfig(
            min_round_usd=args.min_round_usd,
            max_round_usd=args.max_round_usd,
            markets=tuple(code.strip().upper() for code in args.markets.split(",")),
            market_pool_size=args.market_pool_size,
            market_limit=args.market_limit,
        )
        result = run_screen(args.data_dir, config)
        write_report(result, args.output_dir)
    except (OSError, ValueError) as error:
        parser.exit(2, f"venture-screen: {error}\n")

    markets = ", ".join(result.market_summary["country_code"]) or "none"
    print(f"Selected funding type: {result.selected_funding_type}")
    print(f"Shortlisted markets: {markets}")
    print(f"Eligible rounds: {result.quality['eligible_rounds']:,}")
    print(f"Reports saved to {args.output_dir}")


if __name__ == "__main__":
    main()
