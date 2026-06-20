from datetime import date
from pathlib import Path

import pandas as pd

from config import run_output_dir
from scrapers.company_matcher import CompanyMatch
from scrapers.equities import EquityRecord
from scrapers.gazette import GazetteItem
from scrapers.news import NewsItem


def export_equities_csv(equities: list[EquityRecord], run_date: date) -> Path:
    output_dir = run_output_dir(run_date)
    rows = [
        {
            "date": run_date.isoformat(),
            "company": e.company,
            "isin": e.isin,
            "sector": e.sector,
            "volume": e.volume,
            "last_price": e.last_price,
            "change_pct": e.change_pct,
            "as_of_date": e.as_of_date,
        }
        for e in equities
    ]
    path = output_dir / "market_data.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def export_market_summary_csv(summary: list[dict], run_date: date) -> Path:
    output_dir = run_output_dir(run_date)
    rows = [{"date": run_date.isoformat(), **item} for item in summary]
    path = output_dir / "market_summary.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def export_news_csv(
    news_items: list[NewsItem],
    matches_by_title: dict[str, list[CompanyMatch]],
    impact_by_title: dict[str, str],
    run_date: date,
) -> Path:
    output_dir = run_output_dir(run_date)
    rows = []
    for item in news_items:
        matched = matches_by_title.get(item.title, [])
        rows.append(
            {
                "date": run_date.isoformat(),
                "source": item.source,
                "category": item.category,
                "title": item.title,
                "published_year": item.published_year,
                "impact_score": impact_by_title.get(item.title, "low"),
                "matched_companies": "; ".join(m.company for m in matched),
                "matched_isins": "; ".join(m.isin for m in matched),
                "pdf_url": item.pdf_url,
            }
        )
    path = output_dir / "nse_news.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def export_gazette_csv(
    gazette_items: list[GazetteItem],
    matches_by_title: dict[str, list[CompanyMatch]],
    impact_by_title: dict[str, str],
    run_date: date,
) -> Path:
    output_dir = run_output_dir(run_date)
    rows = []
    for item in gazette_items:
        matched = matches_by_title.get(item.title, [])
        rows.append(
            {
                "date": run_date.isoformat(),
                "source": item.source,
                "title": item.title,
                "issue_number": item.issue_number,
                "publication_date": item.publication_date.isoformat(),
                "is_special_issue": item.is_special_issue,
                "impact_score": impact_by_title.get(item.title, "low"),
                "matched_companies": "; ".join(m.company for m in matched),
                "matched_isins": "; ".join(m.isin for m in matched),
                "match_sources": "; ".join(sorted({m.match_source for m in matched})),
                "pdf_text_available": bool(item.text_excerpt),
                "document_url": item.document_url,
                "pdf_url": item.pdf_url,
            }
        )
    path = output_dir / "kenya_gazette.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path
