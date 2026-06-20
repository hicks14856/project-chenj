import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

import pdfplumber
import requests
from bs4 import BeautifulSoup
from dateutil import parser as date_parser

from config import (
    GAZETTE_LOOKBACK_DAYS,
    GAZETTE_MAX_PDF_DOWNLOADS,
    KENYA_LAW_BASE,
    KENYA_LAW_GAZETTES_URL,
    REQUEST_TIMEOUT,
    USER_AGENT,
)


@dataclass
class GazetteItem:
    title: str
    issue_number: str
    publication_date: date
    is_special_issue: bool
    document_url: str
    pdf_url: str
    source: str = "kenyalaw.org"
    text_excerpt: str = ""
    matched_in_body: bool = False
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def _parse_gazette_row(row) -> GazetteItem | None:
    title_cell = row.find("td", class_="cell-title")
    if not title_cell:
        return None
    link = title_cell.find("a", href=True)
    if not link:
        return None

    href = link["href"].strip()
    title = link.get_text(strip=True)
    document_url = f"{KENYA_LAW_BASE}{href}" if href.startswith("/") else href
    pdf_url = f"{document_url}/source.pdf" if not document_url.endswith(".pdf") else document_url

    cells = row.find_all("td")
    is_special = any("special issue" in c.get_text(strip=True).lower() for c in cells)

    issue_number = ""
    pub_date = None
    for cell in cells:
        text = cell.get_text(strip=True)
        if text.isdigit():
            issue_number = text
        if "cell-date" in (cell.get("class") or []):
            try:
                pub_date = date_parser.parse(text, dayfirst=False).date()
            except (ValueError, TypeError):
                pass

    if pub_date is None:
        match = re.search(r"/officialGazette/(\d{4}-\d{2}-\d{2})/", href)
        if match:
            pub_date = date.fromisoformat(match.group(1))

    if pub_date is None:
        return None

    return GazetteItem(
        title=title,
        issue_number=issue_number,
        publication_date=pub_date,
        is_special_issue=is_special,
        document_url=document_url,
        pdf_url=pdf_url,
    )


def fetch_gazette_index(year: int | None = None) -> list[GazetteItem]:
    year = year or datetime.now().year
    session = _session()
    response = session.get(f"{KENYA_LAW_GAZETTES_URL}/{year}", timeout=REQUEST_TIMEOUT)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    items: list[GazetteItem] = []
    for row in soup.select("tr"):
        item = _parse_gazette_row(row)
        if item:
            items.append(item)
    return items


def fetch_recent_gazettes(lookback_days: int = GAZETTE_LOOKBACK_DAYS) -> list[GazetteItem]:
    today = date.today()
    cutoff = today - timedelta(days=lookback_days)
    years = sorted({today.year, cutoff.year})
    items: list[GazetteItem] = []

    for year in years:
        items.extend(fetch_gazette_index(year))

    recent = [item for item in items if item.publication_date >= cutoff]
    recent.sort(key=lambda g: g.publication_date, reverse=True)
    return recent


def _extract_pdf_text(pdf_bytes: bytes, max_pages: int = 8) -> str:
    text_parts: list[str] = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages[:max_pages]:
            page_text = page.extract_text() or ""
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def enrich_gazettes_with_pdf_text(
    items: list[GazetteItem],
    archive_dir: Path,
    max_downloads: int = GAZETTE_MAX_PDF_DOWNLOADS,
) -> list[GazetteItem]:
    archive_dir.mkdir(parents=True, exist_ok=True)
    session = _session()

    for item in items[:max_downloads]:
        safe_name = re.sub(r"[^\w\-]+", "_", f"{item.publication_date}_{item.issue_number}")
        pdf_path = archive_dir / f"{safe_name}.pdf"

        if pdf_path.exists():
            pdf_bytes = pdf_path.read_bytes()
        else:
            response = session.get(item.pdf_url, timeout=REQUEST_TIMEOUT)
            if response.status_code != 200:
                continue
            pdf_bytes = response.content
            pdf_path.write_bytes(pdf_bytes)

        text = _extract_pdf_text(pdf_bytes)
        item.text_excerpt = text[:4000]
        item.matched_in_body = bool(text)
    return items
