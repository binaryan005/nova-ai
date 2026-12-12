from __future__ import annotations
import math
import pandas as pd

def percentage_change(previous, proposed):
    try:
        previous=float(previous); proposed=float(proposed)
    except (TypeError,ValueError): return None
    if not math.isfinite(previous) or previous == 0: return None
    return (proposed-previous)/abs(previous)*100

def approval_status(change_type: str, pct_change: float | None) -> str:
    if change_type.lower() in {"budget", "pause", "status"}: return "Pending"
    if pct_change is None: return "Pending"
    return "Auto-approved" if abs(pct_change) <= 5 else "Pending"

def generate_recommendations(campaigns: pd.DataFrame) -> list[dict]:
    result=[]
    source=campaigns.copy()
    if "campaign_name" in source and source.campaign_name.duplicated().any():
        if "date" in source: source=source.assign(_sort_date=pd.to_datetime(source.date,errors="coerce")).sort_values("_sort_date")
        source=source.drop_duplicates("campaign_name",keep="last")
    for row in source.to_dict("records"):
        strategy=row.get("bidding_strategy"); target=row.get("bid_target")
        spend=row.get("spend"); clicks=row.get("clicks"); leads=row.get("leads"); name=row.get("campaign_name", "Unknown")
        proposed=None; action="Review performance and retain current bid/target"; pct=None; change_type="bid"
        evidence=[]
        if pd.notna(spend): evidence.append(f"spend={spend}")
        if pd.notna(clicks): evidence.append(f"clicks={clicks}")
        if pd.notna(leads): evidence.append(f"platform leads={leads}")
        explanation="No source-supported bid adjustment rule was triggered; review uploaded metrics before changing settings."
        impact="Potentially improve efficiency after human review; impact cannot be estimated from this snapshot."
        if pd.notna(target) and pd.notna(clicks) and pd.notna(leads) and clicks > 0:
            if leads == 0:
                proposed=float(target)*0.92; pct=percentage_change(target,proposed); action="Propose an 8% bid/target reduction for human review"; explanation="Clicks are present but the uploaded platform lead count is zero."; impact="May reduce cost while conversion tracking is investigated; confirm tracking before applying."
            elif leads/clicks >= 0.05:
                proposed=float(target)*1.05; pct=percentage_change(target,proposed); action="Increase bid/target by 5% to test additional volume"; explanation=f"Observed platform conversion rate is {leads/clicks:.1%}."; impact="May increase eligible traffic; additional spend is possible."
        approval=approval_status("bid",pct)
        result.append({"campaign_name":name,"current_bidding_strategy":strategy if pd.notna(strategy) else "Not provided","current_bid_target":target if pd.notna(target) else None,"proposed_action":action,"proposed_bid_target":proposed,"percentage_change":pct,"numerical_evidence":"; ".join(evidence) or "No numeric metrics provided","explanation":explanation,"expected_impact":impact,"risk_level":"Medium" if pct is not None else "Low","approval_requirement":"Auto-approval eligible (≤5%)" if approval=="Auto-approved" else "Human approval required","approval_status":approval,"change_type":"bid","previous_value":target if pd.notna(target) else None,"proposed_value":proposed if proposed is not None else target,"reason":explanation})
    return result
