import argparse
from datetime import date

from pipelines.market_news_intel import run_market_news_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pipeline 2: NSE market data, news, and Kenya Gazette intelligence."
    )
    parser.add_argument(
        "--gazette-days",
        type=int,
        default=14,
        help="How many days back to include Kenya Gazette issues (default: 14).",
    )
    parser.add_argument(
        "--no-gazette-pdf",
        action="store_true",
        help="Skip downloading and parsing gazette PDF text (metadata only).",
    )
    parser.add_argument(
        "--date",
        type=str,
        default="",
        help="Report date label (YYYY-MM-DD). Defaults to today.",
    )
    args = parser.parse_args()

    run_date = date.fromisoformat(args.date) if args.date else date.today()
    run_market_news_pipeline(
        run_date=run_date,
        gazette_lookback_days=args.gazette_days,
        extract_gazette_pdf_text=not args.no_gazette_pdf,
    )


if __name__ == "__main__":
    main()
