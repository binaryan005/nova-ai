"""Display-only formatting shared by dashboard metrics and tables."""
from __future__ import annotations

import math
import numbers
import pandas as pd

COUNT_FIELDS={"impressions","clicks","leads","platform_leads","valid_leads","junk_leads","duplicate_leads","conversions","campaigns","rows","frequency"}
CURRENCY_FIELDS={"spend","cost","daily_budget","bid_target","current_bid_target","proposed_bid_target","previous_value","proposed_value","cpc","cpl","platform_cpl","cpvl"}
PERCENT_FIELDS={"ctr","conversion_rate","budget_utilization","percentage_change"}
DATE_FIELDS={"date","start_date","end_date","run_date","created_at","timestamp","reviewed_at"}
CRM_FIELDS={"valid_leads","junk_leads","duplicate_leads","cpvl"}
IDENTIFIER_FIELDS={"phone","mobile","contact_number","campaign_id","change_id"}

def format_value(value, field: str = "", *, table: bool = False, crm_missing: bool = False) -> str:
    """Format a scalar for display without modifying any source dataframe."""
    missing=(value is None or value is pd.NA or value is pd.NaT)
    if not missing and isinstance(value,str):
        missing=value.strip().casefold() in {"","none","nan","nat","null"}
    if not missing:
        try: missing=bool(pd.isna(value))
        except (TypeError,ValueError): missing=False
    name=str(field).strip().casefold()
    if missing:
        if table: return "—"
        if crm_missing and name in CRM_FIELDS: return "N/A – upload CRM file"
        return "N/A"

    if name in DATE_FIELDS or name.endswith("_date"):
        try:
            parsed=pd.to_datetime(value,errors="coerce")
            if not pd.isna(parsed):
                if name in {"timestamp","created_at","reviewed_at"} and (parsed.hour or parsed.minute):
                    return parsed.strftime("%d %b %Y, %H:%M")
                return parsed.strftime("%d %b %Y")
        except (TypeError,ValueError,OverflowError):
            pass

    if name in IDENTIFIER_FIELDS:
        try:
            numeric_id=float(value)
            return str(int(numeric_id)) if math.isfinite(numeric_id) and numeric_id.is_integer() else str(value)
        except (TypeError,ValueError,OverflowError):
            return str(value)

    try:
        numeric=float(value)
    except (TypeError,ValueError,OverflowError):
        return str(value)
    if not math.isfinite(numeric):
        if table: return "—"
        if crm_missing and name in CRM_FIELDS: return "N/A – upload CRM file"
        return "N/A"
    if name in COUNT_FIELDS and numeric.is_integer():
        return f"{int(numeric):,}"
    if name in CURRENCY_FIELDS:
        return "₹"+f"{numeric:,.2f}".rstrip("0").rstrip(".")
    if name in PERCENT_FIELDS:
        return f"{numeric:,.2f}".rstrip("0").rstrip(".")+"%"
    if isinstance(value,numbers.Integral) or numeric.is_integer():
        return f"{int(numeric):,}"
    return f"{numeric:,.2f}".rstrip("0").rstrip(".")

def format_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a formatted display copy; the input dataframe stays untouched."""
    display=frame.copy()
    for column in display.columns:
        display[column]=display[column].map(lambda value: format_value(value,column,table=True))
    return display
