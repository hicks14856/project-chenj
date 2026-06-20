from datetime import date
from pathlib import Path

from fpdf import FPDF

from config import run_output_dir
from scrapers.company_matcher import CompanyMatch
from scrapers.equities import EquityRecord
from scrapers.gazette import GazetteItem
from scrapers.news import NewsItem


class DailyReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 14)
        self.cell(0, 10, "NSE Market & News Intelligence Report", ln=True, align="C")
        self.ln(2)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.cell(0, 10, f"Page {self.page_no()}", align="C")


def _safe_text(text: str) -> str:
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _section_title(pdf: DailyReportPDF, title: str) -> None:
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, _safe_text(title), ln=True)
    pdf.ln(1)


def _bullet_line(pdf: DailyReportPDF, text: str) -> None:
    pdf.set_font("Helvetica", "", 9)
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(pdf.epw, 5, _safe_text(f"- {text[:240]}"))


def export_daily_report_pdf(
    run_date: date,
    equities: list[EquityRecord],
    summary: list[dict],
    news_items: list[NewsItem],
    gazette_items: list[GazetteItem],
    news_matches: dict[str, list[CompanyMatch]],
    gazette_matches: dict[str, list[CompanyMatch]],
    news_impact: dict[str, str],
    gazette_impact: dict[str, str],
) -> Path:
    output_dir = run_output_dir(run_date)
    pdf = DailyReportPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, _safe_text(f"Report date: {run_date.isoformat()}"), ln=True)
    pdf.cell(0, 6, _safe_text(f"Listed companies captured: {len(equities)}"), ln=True)
    pdf.cell(0, 6, _safe_text(f"NSE news items: {len(news_items)}"), ln=True)
    pdf.cell(0, 6, _safe_text(f"Kenya Gazette issues (recent): {len(gazette_items)}"), ln=True)
    pdf.ln(4)

    _section_title(pdf, "Market Summary")
    for item in summary[:12]:
        _bullet_line(pdf, f"{item['metric']}: {item['value']} ({item['change']})")
    pdf.ln(3)

    _section_title(pdf, "Top Equities Snapshot")
    top_movers = sorted(equities, key=lambda e: abs(e.change_pct), reverse=True)[:15]
    for equity in top_movers:
        _bullet_line(
            pdf,
            f"{equity.company} | {equity.sector} | KES {equity.last_price:.2f} | {equity.change_pct:+.2f}%",
        )
    pdf.ln(3)

    _section_title(pdf, "High-Impact NSE News")
    high_news = [n for n in news_items if news_impact.get(n.title) == "high"][:20]
    if not high_news:
        _bullet_line(pdf, "No high-impact NSE news matched in this run.")
    for item in high_news:
        companies = ", ".join(m.company for m in news_matches.get(item.title, [])) or "Unmatched"
        _bullet_line(pdf, f"[{item.category}] {item.title} | Companies: {companies}")
    pdf.ln(3)

    _section_title(pdf, "Kenya Gazette (Recent Issues)")
    if not gazette_items:
        _bullet_line(pdf, "No recent gazette issues in the configured lookback window.")
    for item in gazette_items[:20]:
        companies = ", ".join(m.company for m in gazette_matches.get(item.title, [])) or "Unmatched"
        special = "Special Issue" if item.is_special_issue else "Regular"
        impact = gazette_impact.get(item.title, "low")
        _bullet_line(
            pdf,
            f"[{impact.upper()}] {item.title} ({special}, {item.publication_date}) | Companies: {companies}",
        )

    output_path = output_dir / "daily_report.pdf"
    pdf.output(str(output_path))
    return output_path
