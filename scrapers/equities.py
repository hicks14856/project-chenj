import re
from dataclasses import dataclass
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from config import (
    NSE_DATASERVICES_AJAX,
    NSE_MARKET_STATS_URL,
    REQUEST_TIMEOUT,
    SECTORS,
    USER_AGENT,
)


@dataclass
class EquityRecord:
    company: str
    isin: str
    sector: str
    volume: int
    last_price: float
    change_pct: float
    as_of_date: str


def _session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def _fetch_ajax_nonce(session: requests.Session) -> str:
    response = session.get(NSE_MARKET_STATS_URL, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    match = re.search(r'"ajaxnonce":"([a-f0-9]+)"', response.text)
    if not match:
        raise RuntimeError("Could not find NSE dataservices AJAX nonce.")
    return match.group(1)


def _parse_equity_table(html: str, sector_name: str) -> tuple[list[EquityRecord], str]:
    soup = BeautifulSoup(html, "html.parser")
    as_of = ""
    date_el = soup.find("b", string=re.compile(r"Statistics as of", re.I))
    if date_el:
        as_of = date_el.get_text(strip=True).replace("Statistics as of", "").strip()

    records: list[EquityRecord] = []
    table = soup.find("table", class_="nsetable")
    if not table:
        return records, as_of

    for row in table.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) < 5:
            continue
        company = cells[0].get_text(strip=True)
        isin = cells[1].get_text(strip=True)
        volume_text = cells[2].get_text(strip=True).replace(",", "")
        price_text = cells[3].get_text(strip=True).replace(",", "")
        change_text = re.sub(r"[^\d.\-]", "", cells[4].get_text())
        if not company or not isin:
            continue
        records.append(
            EquityRecord(
                company=company,
                isin=isin,
                sector=sector_name,
                volume=int(float(volume_text or 0)),
                last_price=float(price_text or 0),
                change_pct=float(change_text or 0),
                as_of_date=as_of,
            )
        )
    return records, as_of


def fetch_all_equities() -> list[EquityRecord]:
    session = _session()
    nonce = _fetch_ajax_nonce(session)
    all_records: list[EquityRecord] = []
    as_of_date = ""

    for sector_code, sector_name in SECTORS.items():
        response = session.post(
            NSE_DATASERVICES_AJAX,
            data={
                "action": "display_prices",
                "security": nonce,
                "sector": sector_code,
            },
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        sector_records, as_of = _parse_equity_table(response.text, sector_name)
        if as_of:
            as_of_date = as_of
        all_records.extend(sector_records)

    if as_of_date:
        for record in all_records:
            record.as_of_date = as_of_date

    return all_records


def fetch_market_summary() -> list[dict]:
    session = _session()
    response = session.get(NSE_MARKET_STATS_URL, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    summary: list[dict] = []

    table = soup.select_one("table.summ_table") or soup.select_one("table.nse_table")
    if not table:
        return summary

    for row in table.select("tbody tr"):
        cells = row.find_all("td")
        if len(cells) < 2:
            continue
        name = cells[0].get_text(" ", strip=True)
        value = cells[1].get_text(" ", strip=True)
        change = cells[2].get_text(" ", strip=True) if len(cells) > 2 else ""
        change = re.sub(r"\s+", " ", change)
        if name:
            summary.append({"metric": name, "value": value, "change": change})

    return summary
