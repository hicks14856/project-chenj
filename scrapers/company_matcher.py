import re
from dataclasses import dataclass

from scrapers.equities import EquityRecord


@dataclass
class CompanyMatch:
    company: str
    isin: str
    sector: str
    match_source: str


HIGH_IMPACT_KEYWORDS = [
    "audited results",
    "profit warning",
    "suspension",
    "dividend",
    "rights issue",
    "bonus",
    "agm",
    "winding up",
    "liquidation",
    "takeover",
    "delisting",
]

MEDIUM_IMPACT_KEYWORDS = [
    "unaudited results",
    "trading statement",
    "financial results",
    "financial statement",
    "board change",
    "appointment",
    "resignation",
    "legal notice",
    "regulation",
    "subsidiary legislation",
]

GAZETTE_HIGH_IMPACT_KEYWORDS = [
    "winding up",
    "liquidation",
    "receiver",
    "insolvency",
    "revocation",
    "deregistration",
    "appointment",
    "legal notice",
]


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _company_aliases(record: EquityRecord) -> list[str]:
    aliases: list[str] = []
    full = _normalize(record.company)
    aliases.append(full)

    base = re.sub(
        r"\b(plc|ltd|limited|ord\.?|ordinary|inc|group|holdings?)\b.*",
        "",
        full,
        flags=re.I,
    ).strip()
    if base and base not in aliases:
        aliases.append(base)

    words = [w for w in re.split(r"[\s\-]+", base) if len(w) > 2]
    if len(words) >= 2:
        aliases.append(" ".join(words[:2]))
    if len(words) >= 1 and words[0] not in {"kenya", "east", "african", "total"}:
        aliases.append(words[0])

    return sorted({a for a in aliases if len(a) >= 5}, key=len, reverse=True)


def build_company_registry(equities: list[EquityRecord]) -> dict[str, EquityRecord]:
    return {record.isin: record for record in equities}


def match_companies_in_text(
    text: str,
    equities: list[EquityRecord],
    match_source: str = "title",
) -> list[CompanyMatch]:
    normalized_text = _normalize(text)
    matches: list[CompanyMatch] = []
    seen: set[str] = set()

    for record in equities:
        for alias in _company_aliases(record):
            if alias in normalized_text and record.isin not in seen:
                seen.add(record.isin)
                matches.append(
                    CompanyMatch(
                        company=record.company,
                        isin=record.isin,
                        sector=record.sector,
                        match_source=match_source,
                    )
                )
                break
    return matches


def score_impact(text: str, source_type: str = "nse") -> str:
    normalized = _normalize(text)
    keywords = HIGH_IMPACT_KEYWORDS + (
        GAZETTE_HIGH_IMPACT_KEYWORDS if source_type == "gazette" else []
    )
    if any(keyword in normalized for keyword in keywords):
        return "high"
    if any(keyword in normalized for keyword in MEDIUM_IMPACT_KEYWORDS):
        return "medium"
    return "low"
