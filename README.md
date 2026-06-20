# Project CHENJ

**C**apital markets **H**arvesting & **E**vent **N**etwork for **J**urisdiction intelligence — an automated data pipeline that collects Nairobi Securities Exchange (NSE) market data, corporate announcements, and Kenya Gazette legal notices, then cross-references them against listed companies to produce structured CSV exports and a daily PDF intelligence report.

---

## Table of Contents

- [Overview](#overview)
- [Architecture & Workflows](#architecture--workflows)
- [Pipeline Stages (Detailed)](#pipeline-stages-detailed)
- [Output Wireframe](#output-wireframe)
- [Download the Project](#download-the-project)
- [Installation](#installation)
- [Running the Pipeline](#running-the-pipeline)
- [Command-Line Options](#command-line-options)
- [Output Files](#output-files)
- [Project Structure](#project-structure)
- [Data Sources](#data-sources)
- [Company Matching & Impact Scoring](#company-matching--impact-scoring)
- [Dependencies](#dependencies)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Overview

Project CHENJ is a Python-based scraping and intelligence pipeline focused on the Kenyan capital markets. On each run it:

1. **Scrapes live NSE equity prices** across all listed sectors (Agricultural, Banking, Energy, etc.)
2. **Captures market summary metrics** (indices, turnover, market cap)
3. **Harvests NSE news feeds** — listed company announcements, press releases, and corporate actions
4. **Indexes recent Kenya Gazette issues** from Kenya Law and optionally downloads/parses PDF text
5. **Matches company names** found in news titles and gazette bodies against the NSE equity registry
6. **Scores impact** (high / medium / low) using keyword heuristics
7. **Exports** four CSV files plus a consolidated PDF daily report

All outputs are written to a dated folder: `data/YYYY-MM-DD/`.

---

## Architecture & Workflows

### High-Level Pipeline

![Pipeline workflow](docs/images/pipeline-workflow.png)

### Scraper Data Flow

![Data flow diagram](docs/images/data-flow-diagram.png)

### Mermaid Diagram (GitHub-rendered)

```mermaid
flowchart LR
    subgraph Sources
        NSE[NSE.co.ke]
        KL[KenyaLaw.org]
    end

    subgraph Scrapers
        EQ[equities.py]
        NS[news.py]
        GZ[gazette.py]
    end

    subgraph Intelligence
        CM[company_matcher.py]
        IS[Impact Scorer]
    end

    subgraph Exporters
        CSV[csv_exporter.py]
        PDF[pdf_report.py]
    end

    NSE --> EQ
    NSE --> NS
    KL --> GZ

    EQ --> CM
    NS --> CM
    GZ --> CM
    CM --> IS

    IS --> CSV
    IS --> PDF

    CSV --> OUT[(data/YYYY-MM-DD/)]
    PDF --> OUT
```

---

## Pipeline Stages (Detailed)

### Stage 1 — NSE Equities (`scrapers/equities.py`)

| Step | Action |
|------|--------|
| 1 | Load the NSE Market Statistics page and extract the AJAX security nonce |
| 2 | POST to `admin-ajax.php` with `action=display_prices` for each sector code |
| 3 | Parse HTML tables (`nsetable`) for company name, ISIN, volume, last price, % change |
| 4 | Return a list of `EquityRecord` objects across all 14 sectors |

**Sectors covered:** Agricultural, Automobiles, Banking, Commercial, Construction, Energy, Insurance, Investment, Investment Services, Manufacturing, Telecommunication, Real Estate, ETF.

### Stage 2 — Market Summary (`scrapers/equities.py`)

| Step | Action |
|------|--------|
| 1 | Fetch the NSE market statistics landing page |
| 2 | Parse the summary table (`summ_table` / `nse_table`) |
| 3 | Extract metric name, value, and day-over-day change |

### Stage 3 — NSE News (`scrapers/news.py`)

| Step | Action |
|------|--------|
| 1 | Extract AJAX nonce from the Listed Company Announcements page |
| 2 | Paginate through three feeds: listed announcements, press releases, corporate actions |
| 3 | Fetch items per calendar year (default: current year + 1 year lookback) |
| 4 | Parse `.nectar-fancy-box` elements for title and PDF link |
| 5 | Deduplicate by PDF URL |

### Stage 4 — Kenya Gazette (`scrapers/gazette.py`)

| Step | Action |
|------|--------|
| 1 | Scrape the gazette index for the current and prior year (if lookback crosses year boundary) |
| 2 | Filter to issues within the lookback window (default: 14 days) |
| 3 | Optionally download up to 10 PDFs and extract text (first 8 pages, max 4 000 chars stored) |
| 4 | Archive downloaded PDFs alongside CSV outputs |

### Stage 5 — Company Matching (`scrapers/company_matcher.py`)

For each news title and gazette text excerpt:

- Build **aliases** from each listed company (full name, stripped suffixes like "Plc/Ltd", first two words, primary token)
- Search normalized text for alias matches (minimum 5 characters)
- Return matched company, ISIN, sector, and match source (`title` or `gazette_body`)

### Stage 6 — Impact Scoring (`scrapers/company_matcher.py`)

| Level | NSE Keywords (examples) | Gazette Keywords (examples) |
|-------|-------------------------|----------------------------|
| **High** | audited results, profit warning, suspension, dividend, takeover, delisting | winding up, liquidation, receiver, insolvency, revocation |
| **Medium** | unaudited results, trading statement, board change, appointment | legal notice, regulation, subsidiary legislation |
| **Low** | Everything else | Everything else |

### Stage 7 — Export (`exporters/`)

- **CSV:** Four flat files via pandas (see [Output Files](#output-files))
- **PDF:** Multi-section daily report via fpdf2 (see [Output Wireframe](#output-wireframe))

---

## Output Wireframe

The PDF report and on-disk folder layout follow this structure:

![Output wireframe](docs/images/output-wireframe.png)

| PDF Section | Content |
|-------------|---------|
| Header | Report title, date, record counts |
| Market Summary | Up to 12 index / turnover metrics |
| Top Equities Snapshot | Top 15 movers by absolute % change |
| High-Impact NSE News | Up to 20 high-impact announcements with matched companies |
| Kenya Gazette | Up to 20 recent issues with impact level and company matches |

---

## Download the Project

### Option A — GitHub ZIP (recommended for non-developers)

1. Open the repository: **https://github.com/hicks14856/project-chenj**
2. Click the green **Code** button
3. Select **Download ZIP**
4. Extract the archive to a folder of your choice (e.g. `C:\Projects\project-chenj`)

> GitHub always serves the latest `main` branch as a ZIP. No Git installation required.

### Option B — Git clone

```bash
git clone https://github.com/hicks14856/project-chenj.git
cd project-chenj
```

---

## Installation

### Prerequisites

- **Python 3.10+** (3.11 or 3.12 recommended)
- Internet access (pipeline fetches live data from NSE and Kenya Law)

### Setup

```bash
# Navigate to the project folder
cd project-chenj

# Create a virtual environment (recommended)
python -m venv venv

# Activate — Windows PowerShell
.\venv\Scripts\Activate.ps1

# Activate — Windows CMD
venv\Scripts\activate.bat

# Activate — macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## Running the Pipeline

### Standard run (today's date, full gazette PDF parsing)

```bash
python run_pipeline.py
```

### Expected console output

```
Output folder: data/2026-06-20
Fetching NSE equities...
  -> 67 companies
Fetching market summary...
  -> 8 metrics
Fetching NSE news feeds...
  -> 44 announcements
Fetching Kenya Gazette issues...
  -> 3 recent gazettes
Downloading and parsing recent gazette PDFs...
Exporting CSV files...
Exporting PDF report...
Pipeline complete.
  output_dir: data\2026-06-20
  market_data_csv: data\2026-06-20\market_data.csv
  market_summary_csv: data\2026-06-20\market_summary.csv
  nse_news_csv: data\2026-06-20\nse_news.csv
  kenya_gazette_csv: data\2026-06-20\kenya_gazette.csv
  daily_report_pdf: data\2026-06-20\daily_report.pdf
  equity_count: 67
  news_count: 44
  gazette_count: 3
```

A typical run takes **1–3 minutes** depending on network speed and gazette PDF downloads.

---

## Command-Line Options

| Flag | Default | Description |
|------|---------|-------------|
| `--date YYYY-MM-DD` | Today | Label used for output folder and CSV `date` column |
| `--gazette-days N` | `14` | How many days back to include Kenya Gazette issues |
| `--no-gazette-pdf` | off | Skip PDF download/parsing; gazette metadata only |

### Examples

```bash
# Run for a specific date label
python run_pipeline.py --date 2026-06-15

# Extend gazette lookback to 30 days
python run_pipeline.py --gazette-days 30

# Fast run — gazette titles only, no PDF text extraction
python run_pipeline.py --no-gazette-pdf
```

---

## Output Files

All files are written to **`data/<run-date>/`**.

### `market_data.csv`

One row per listed NSE equity.

| Column | Description |
|--------|-------------|
| `date` | Pipeline run date |
| `company` | Full company name as listed on NSE |
| `isin` | International Securities Identification Number |
| `sector` | NSE sector classification |
| `volume` | Shares traded |
| `last_price` | Last traded price (KES) |
| `change_pct` | Day-over-day percentage change |
| `as_of_date` | NSE statistics as-of timestamp |

### `market_summary.csv`

Aggregate market metrics (NSE 20 Share Index, turnover, etc.).

| Column | Description |
|--------|-------------|
| `date` | Pipeline run date |
| `metric` | Metric name |
| `value` | Current value |
| `change` | Day-over-day change |

### `nse_news.csv`

NSE announcements with company matching and impact scores.

| Column | Description |
|--------|-------------|
| `date` | Pipeline run date |
| `source` | Always `nse.co.ke` |
| `category` | Feed name (announcements, press releases, corporate actions) |
| `title` | Announcement title |
| `published_year` | Year extracted from title (if present) |
| `impact_score` | `high`, `medium`, or `low` |
| `matched_companies` | Semicolon-separated matched company names |
| `matched_isins` | Semicolon-separated ISINs |
| `pdf_url` | Link to source PDF on NSE |

### `kenya_gazette.csv`

Recent Kenya Gazette issues with optional PDF text analysis.

| Column | Description |
|--------|-------------|
| `date` | Pipeline run date |
| `source` | Always `kenyalaw.org` |
| `title` | Gazette issue title |
| `issue_number` | Official issue number |
| `publication_date` | Date the gazette was published |
| `is_special_issue` | `True` / `False` |
| `impact_score` | `high`, `medium`, or `low` |
| `matched_companies` | Companies found in gazette text |
| `matched_isins` | Corresponding ISINs |
| `match_sources` | Where match occurred (`gazette_body`) |
| `pdf_text_available` | Whether PDF text was successfully extracted |
| `document_url` | Kenya Law HTML document page |
| `pdf_url` | Direct PDF source URL |

### `daily_report.pdf`

Human-readable summary report combining market snapshot, top movers, high-impact news, and recent gazette items. Open with any PDF reader.

### Archived gazette PDFs

When PDF extraction is enabled, downloaded gazettes are saved in the same output folder as `{publication_date}_{issue_number}.pdf`.

---

## Project Structure

```
project-chenj/
├── run_pipeline.py          # CLI entry point
├── config.py                # URLs, sectors, timeouts, constants
├── requirements.txt         # Python dependencies
├── README.md                # This file
├── docs/
│   └── images/              # Workflow diagrams and wireframes
├── pipelines/
│   └── market_news_intel.py # Orchestrates the full pipeline
├── scrapers/
│   ├── equities.py          # NSE prices & market summary
│   ├── news.py              # NSE announcement feeds
│   ├── gazette.py           # Kenya Law gazette index & PDF parsing
│   └── company_matcher.py   # Name matching & impact scoring
├── exporters/
│   ├── csv_exporter.py      # Pandas CSV writers
│   └── pdf_report.py        # fpdf2 daily report
└── data/                    # Generated on each run (gitignored)
    └── YYYY-MM-DD/
        ├── market_data.csv
        ├── market_summary.csv
        ├── nse_news.csv
        ├── kenya_gazette.csv
        ├── daily_report.pdf
        └── *.pdf              # Archived gazette PDFs
```

---

## Data Sources

| Source | URL | Data Retrieved |
|--------|-----|----------------|
| NSE Market Statistics | https://www.nse.co.ke/dataservices/market-statistics/ | Equity prices, market summary |
| NSE AJAX API | `wp-admin/admin-ajax.php` | Sector prices, news feeds |
| Kenya Law Gazettes | https://new.kenyalaw.org/gazettes | Official gazette index & PDFs |

> This project reads publicly available data. Respect each site's terms of use and avoid excessive request frequency.

---

## Company Matching & Impact Scoring

**Matching** uses normalized substring search against generated company aliases. A company listed as *"Safaricom Plc Ord 0.05"* might match on `safaricom plc ord 0.05`, `safaricom`, etc.

**Impact scoring** is keyword-based — not ML. It flags potentially material events (e.g. "profit warning" → high) so analysts can prioritize review. Tune keywords in `scrapers/company_matcher.py`.

---

## Dependencies

| Package | Purpose |
|---------|---------|
| `requests` | HTTP client for NSE and Kenya Law |
| `beautifulsoup4` | HTML parsing |
| `pandas` | CSV export |
| `fpdf2` | PDF report generation |
| `pdfplumber` | Gazette PDF text extraction |
| `python-dateutil` | Date parsing for gazette rows |

---

## Troubleshooting

| Issue | Likely Cause | Fix |
|-------|--------------|-----|
| `Could not find NSE dataservices AJAX nonce` | NSE page structure changed | Check `scrapers/equities.py` nonce regex |
| `Could not find NSE main site AJAX nonce` | NSE announcements page changed | Check `scrapers/news.py` |
| Empty equities list | Network block or NSE downtime | Retry; verify https://www.nse.co.ke is reachable |
| Gazette PDF download fails | Issue not yet published as PDF | Use `--no-gazette-pdf` or increase `--gazette-days` |
| `ModuleNotFoundError` | Dependencies not installed | Run `pip install -r requirements.txt` |
| Permission error on Windows | OneDrive sync locking files | Run outside synced folder or pause sync |

---

## License

This project is provided as-is for research and educational use. Verify compliance with NSE and Kenya Law terms of service before production deployment.

---

**Project CHENJ** — Built for Kenyan capital markets intelligence.
