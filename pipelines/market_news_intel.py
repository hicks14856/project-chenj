from datetime import date

from config import run_output_dir
from exporters.csv_exporter import (
    export_equities_csv,
    export_gazette_csv,
    export_market_summary_csv,
    export_news_csv,
)
from exporters.pdf_report import export_daily_report_pdf
from scrapers.company_matcher import match_companies_in_text, score_impact
from scrapers.equities import fetch_all_equities, fetch_market_summary
from scrapers.gazette import enrich_gazettes_with_pdf_text, fetch_recent_gazettes
from scrapers.news import fetch_nse_news


def run_market_news_pipeline(
    run_date: date | None = None,
    gazette_lookback_days: int | None = None,
    extract_gazette_pdf_text: bool = True,
) -> dict:
    run_date = run_date or date.today()
    output_dir = run_output_dir(run_date)
    print(f"Output folder: {output_dir}")

    print("Fetching NSE equities...")
    equities = fetch_all_equities()
    print(f"  -> {len(equities)} companies")

    print("Fetching market summary...")
    summary = fetch_market_summary()
    print(f"  -> {len(summary)} metrics")

    print("Fetching NSE news feeds...")
    news_items = fetch_nse_news()
    print(f"  -> {len(news_items)} announcements")

    print("Fetching Kenya Gazette issues...")
    gazette_items = fetch_recent_gazettes(
        lookback_days=gazette_lookback_days or 14,
    )
    print(f"  -> {len(gazette_items)} recent gazettes")

    if extract_gazette_pdf_text and gazette_items:
        print("Downloading and parsing recent gazette PDFs...")
        gazette_items = enrich_gazettes_with_pdf_text(
            gazette_items,
            archive_dir=output_dir,
        )

    news_matches: dict[str, list] = {}
    news_impact: dict[str, str] = {}
    for item in news_items:
        news_matches[item.title] = match_companies_in_text(item.title, equities, "title")
        news_impact[item.title] = score_impact(item.title, source_type="nse")

    gazette_matches: dict[str, list] = {}
    gazette_impact: dict[str, str] = {}
    for item in gazette_items:
        body_matches: list = []
        if item.text_excerpt:
            body_matches = match_companies_in_text(item.text_excerpt, equities, "gazette_body")

        gazette_matches[item.title] = body_matches

        impact_text = item.text_excerpt[:2000] if item.text_excerpt else item.title
        gazette_impact[item.title] = score_impact(impact_text, source_type="gazette")

    print("Exporting CSV files...")
    market_csv = export_equities_csv(equities, run_date)
    summary_csv = export_market_summary_csv(summary, run_date)
    news_csv = export_news_csv(news_items, news_matches, news_impact, run_date)
    gazette_csv = export_gazette_csv(gazette_items, gazette_matches, gazette_impact, run_date)

    print("Exporting PDF report...")
    report_pdf = export_daily_report_pdf(
        run_date=run_date,
        equities=equities,
        summary=summary,
        news_items=news_items,
        gazette_items=gazette_items,
        news_matches=news_matches,
        gazette_matches=gazette_matches,
        news_impact=news_impact,
        gazette_impact=gazette_impact,
    )

    outputs = {
        "output_dir": str(output_dir),
        "market_data_csv": str(market_csv),
        "market_summary_csv": str(summary_csv),
        "nse_news_csv": str(news_csv),
        "kenya_gazette_csv": str(gazette_csv),
        "daily_report_pdf": str(report_pdf),
        "equity_count": len(equities),
        "news_count": len(news_items),
        "gazette_count": len(gazette_items),
    }
    print("Pipeline complete.")
    for key, value in outputs.items():
        print(f"  {key}: {value}")
    return outputs
