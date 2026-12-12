"""Local user-supplied campaign and CRM file ingestion.

The historical filename is retained for compatibility, but no Google Ads or
GitHub API is contacted and no records are synthesized.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
import re
import pandas as pd

CAMPAIGN_ALIASES = {
    "campaign_id": ["campaign id", "id"], "date": ["date", "day", "report date"],
    "campaign_name": ["campaign", "campaign name"], "platform": ["channel", "network", "platform"],
    "impressions": ["impressions", "impr"], "clicks": ["clicks", "link clicks"],
    "spend": ["spend", "cost", "amount spent", "cost (₹)", "amount spent (inr)"],
    "leads": ["leads", "conversions", "enquiries", "inquiries"],
    "daily_budget": ["daily budget", "budget"],
    "bidding_strategy": ["bid strategy", "bidding strategy", "strategy"],
    "bid_target": ["bid", "target", "target cpa", "max cpc", "bid target"],
    "status": ["status", "campaign status"],
}
CRM_ALIASES = {
    "name": ["name", "full name", "student name", "lead name"],
    "phone": ["phone", "mobile", "contact number", "phone number", "mobile number"],
    "message": ["enquiry", "inquiry", "query", "comments", "message", "course interest"],
    "date": ["date", "created at", "enquiry date", "timestamp"],
    "campaign_name": ["campaign", "utm campaign", "campaign name"],
}
_DATE_ROW = re.compile(r"^\s*(\d{1,2}-[A-Za-z]{3}-\d{4})\b")
_NUMBER = re.compile(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?")

def _norm_header(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).strip().lower()).strip()

def canonicalize(frame: pd.DataFrame, aliases: dict[str, list[str]]) -> pd.DataFrame:
    reverse = {_norm_header(alias): key for key, names in aliases.items() for alias in [key, *names]}
    renamed = {}
    for col in frame.columns:
        name = _norm_header(col)
        if name in reverse and reverse[name] not in renamed.values():
            renamed[col] = reverse[name]
    out = frame.rename(columns=renamed).copy()
    if "date" in out:
        out["date"] = pd.to_datetime(out["date"], errors="coerce", dayfirst=True)
    for col in set(aliases) & set(out.columns) - {"date", "campaign_name", "campaign_id", "platform", "bidding_strategy", "status", "name", "phone", "message"}:
        out[col] = pd.to_numeric(out[col].astype(str).str.replace(",", "", regex=False).str.replace("₹", "", regex=False).str.replace("$", "", regex=False).str.strip(), errors="coerce")
    return out

def _header_positions(line: str, labels: list[str], page_number: int, table_name: str) -> list[int]:
    positions=[line.casefold().find(label.casefold()) for label in labels]
    if any(pos < 0 for pos in positions):
        missing=[label for label,pos in zip(labels,positions) if pos < 0]
        raise ValueError(f"Page {page_number}: {table_name} table header is missing {', '.join(missing)}.")
    if positions != sorted(positions):
        raise ValueError(f"Page {page_number}: {table_name} table columns are not in the expected order.")
    return positions

def _layout_cells(line: str, starts: list[int]) -> list[str]:
    return [line[start:starts[i+1] if i+1 < len(starts) else None].strip() for i,start in enumerate(starts)]

def _number_or_missing(value: str):
    cleaned=value.replace(",", "").replace("₹", "").replace("$", "").strip()
    if not cleaned or cleaned in {"-", "—", "–"}: return None
    try: return float(cleaned)
    except ValueError: return None

def _read_campaign_pdf(content: bytes) -> pd.DataFrame:
    """Read the two aligned Google Sheets print tables in the Nova campaign PDF.

    pypdf's default text mode collapses the column geometry. Layout mode keeps
    the original column positions, allowing values (including empty cells) to
    be read against each page's own header boundaries.
    """
    from pypdf import PdfReader
    reader=PdfReader(BytesIO(content))
    campaign_rows=[]; metric_rows=[]; campaign_pages=[]; metric_pages=[]; blank_pages=[]; issues=[]
    campaign_labels=["Date","Platform","Campaign","Bid Strategy","Target CPA","Max CPC","Daily Budget"]
    metric_labels=["Impressions","Clicks","Cost (₹)","Leads","Search Impr."]
    for page_number,page in enumerate(reader.pages,1):
        try:
            text=page.extract_text(extraction_mode="layout") or ""
        except Exception as exc:
            issues.append(f"page {page_number}: text extraction failed ({exc})")
            continue
        if not text.strip():
            blank_pages.append(page_number)
            continue
        lines=text.splitlines()
        campaign_header=next((line for line in lines if all(label.casefold() in line.casefold() for label in campaign_labels)),None)
        metric_header=next((line for line in lines if all(label.casefold() in line.casefold() for label in metric_labels)),None)
        if campaign_header:
            campaign_pages.append(page_number)
            try: starts=_header_positions(campaign_header,campaign_labels,page_number,"Campaign")
            except ValueError as exc:
                issues.append(str(exc)); starts=[]
            if starts:
                for line in lines:
                    if not _DATE_ROW.match(line): continue
                    cells=_layout_cells(line,starts)
                    if len(cells) != len(campaign_labels) or not cells[2]:
                        issues.append(f"page {page_number}: could not read a campaign row: {line.strip()[:100]}")
                        continue
                    target=_number_or_missing(cells[4])
                    max_cpc=_number_or_missing(cells[5])
                    strategy=cells[3]
                    bid_target=max_cpc if "cpc" in strategy.casefold() else target
                    campaign_rows.append({"date":cells[0],"platform":cells[1],"campaign_name":cells[2],"bidding_strategy":strategy,"bid_target":bid_target,"daily_budget":_number_or_missing(cells[6]),"_page":page_number})
        if metric_header:
            metric_pages.append(page_number)
            try: starts=_header_positions(metric_header,metric_labels,page_number,"Performance")
            except ValueError as exc:
                issues.append(str(exc)); starts=[]
            if starts:
                for line in lines:
                    # Performance rows carry several numeric cells and have no
                    # date column; header and title lines are excluded by count.
                    if len(_NUMBER.findall(line)) < 3: continue
                    cells=_layout_cells(line,starts)
                    metric_rows.append({"impressions":_number_or_missing(cells[0]),"clicks":_number_or_missing(cells[1]),"spend":_number_or_missing(cells[2]),"leads":_number_or_missing(cells[3]),"_page":page_number})
    if not campaign_rows or not metric_rows:
        pages=", ".join(map(str,blank_pages)) or "none"
        found_campaign=", ".join(map(str,campaign_pages)) or "none"
        found_metrics=", ".join(map(str,metric_pages)) or "none"
        detail="; ".join(issues) or "no matching table rows were found"
        raise ValueError(f"PDF extraction incomplete: campaign table pages {found_campaign}; performance table pages {found_metrics}; pages with no selectable text (possibly scanned or blank): {pages}. {detail}")
    if issues:
        raise ValueError(f"PDF extraction incomplete on page(s): {'; '.join(issues)}. No partial rows were imported.")
    if len(campaign_rows) != len(metric_rows):
        campaign_counts={p:sum(row["_page"]==p for row in campaign_rows) for p in campaign_pages}
        metric_counts={p:sum(row["_page"]==p for row in metric_rows) for p in metric_pages}
        raise ValueError(f"PDF tables could not be aligned: campaign table on pages {campaign_pages} yielded {len(campaign_rows)} rows ({campaign_counts}); performance table on pages {metric_pages} yielded {len(metric_rows)} rows ({metric_counts}); pages with no selectable text: {blank_pages or 'none'}. Check these pages; unmatched metrics were left out.")
    records=[]
    for campaign,metrics in zip(campaign_rows,metric_rows):
        records.append({**{k:v for k,v in campaign.items() if k != "_page"},**{k:v for k,v in metrics.items() if k != "_page"}})
    result=pd.DataFrame(records)
    result.attrs["pdf_pages"]={"campaign":campaign_pages,"performance":metric_pages,"blank":blank_pages,"issues":issues}
    return result

def read_upload(filename: str, content: bytes, kind: str) -> pd.DataFrame:
    suffix = Path(filename).suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(BytesIO(content))
    elif suffix == ".xlsx":
        frame = pd.read_excel(BytesIO(content))
    elif suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ValueError("PDF text extraction requires pypdf; upload CSV/XLSX or install the PDF dependency.") from exc
        frame = _read_campaign_pdf(content)
    else:
        raise ValueError("Supported formats are CSV, XLSX, and structured-table PDF.")
    aliases = CAMPAIGN_ALIASES if kind == "campaign" else CRM_ALIASES
    out = canonicalize(frame, aliases)
    required = ["campaign_name"] if kind == "campaign" else []
    missing = [c for c in required if c not in out]
    if missing:
        raise ValueError(f"Missing required column(s): {', '.join(missing)}. Found: {', '.join(map(str, frame.columns))}")
    if kind == "crm":
        # Retain raw source columns while exposing canonical fields.
        for col in ("name", "phone", "message", "campaign_name"):
            if col not in out: out[col] = pd.NA
    return out

class GoogleAdsDataFetcher:
    """Legacy interface now reads local campaign files only."""
    def __init__(self, filename: str | None = None, content: bytes | None = None):
        self.filename, self.content = filename, content
    def get_campaign_performance(self):
        if self.filename is None or self.content is None:
            return []
        return read_upload(self.filename, self.content, "campaign").to_dict("records")
