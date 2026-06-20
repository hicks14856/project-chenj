import re
from dataclasses import dataclass
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from config import (
    NSE_MAIN_AJAX,
    NSE_NEWS_FEEDS,
    NEWS_LOOKBACK_YEARS,
    REQUEST_TIMEOUT,
    USER_AGENT,
)


@dataclass
class NewsItem:
    source: str
    category: str
    title: str
    pdf_url: str
    published_year: str
    scraped_at: str


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def _fetch_main_ajax_nonce(session: requests.Session) -> str:
    response = session.get(
        "https://www.nse.co.ke/listed-company-announcements/",
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    match = re.search(r'"ajaxnonce":"([a-f0-9]+)"', response.text)
    if not match:
        raise RuntimeError("Could not find NSE main site AJAX nonce.")
    return match.group(1)


def _parse_news_html(html: str, category: str, source: str) -> list[NewsItem]:
    soup = BeautifulSoup(html, "html.parser")
    scraped_at = datetime.now().isoformat(timespec="seconds")
    items: list[NewsItem] = []

    for box in soup.select(".nectar-fancy-box"):
        title_el = box.find("h3")
        link_el = box.find("a", class_="box-link")
        if not title_el or not link_el:
            continue
        title = title_el.get_text(strip=True)
        pdf_url = link_el.get("href", "").strip()
        if pdf_url and pdf_url.startswith("/"):
            pdf_url = f"https://www.nse.co.ke{pdf_url}"
        year_match = re.search(r"(20\d{2})", title)
        published_year = year_match.group(1) if year_match else ""
        items.append(
            NewsItem(
                source=source,
                category=category,
                title=title,
                pdf_url=pdf_url,
                published_year=published_year,
                scraped_at=scraped_at,
            )
        )
    return items


def _fetch_feed(
    session: requests.Session,
    nonce: str,
    feed_name: str,
    nse_id: int,
    year_tag: str,
    max_pages: int = 20,
) -> list[NewsItem]:
    items: list[NewsItem] = []
    for page in range(1, max_pages + 1):
        response = session.post(
            NSE_MAIN_AJAX,
            data={
                "action": "list_dwnlds",
                "security": nonce,
                "nse_id": str(nse_id),
                "page": str(page),
                "tags": year_tag,
                "limit": "100",
            },
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        page_items = _parse_news_html(response.text, feed_name, "nse.co.ke")
        if not page_items:
            break
        items.extend(page_items)
        if "nse_paginations" not in response.text:
            break
    return items


def fetch_nse_news() -> list[NewsItem]:
    session = _session()
    nonce = _fetch_main_ajax_nonce(session)
    current_year = datetime.now().year
    years = [str(y) for y in range(current_year - NEWS_LOOKBACK_YEARS + 1, current_year + 1)]

    all_items: list[NewsItem] = []
    for feed_name, nse_id in NSE_NEWS_FEEDS.items():
        for year in years:
            all_items.extend(_fetch_feed(session, nonce, feed_name, nse_id, year))

    deduped: dict[str, NewsItem] = {}
    for item in all_items:
        deduped[item.pdf_url or item.title] = item
    return list(deduped.values())
