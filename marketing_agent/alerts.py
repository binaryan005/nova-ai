import pandas as pd
from datetime import date

def generate_alerts(campaign_metrics: pd.DataFrame, report_date=None) -> list[dict]:
    alerts=[]
    for row in campaign_metrics.to_dict("records"):
        name=row.get("campaign_name","Unknown"); day=row.get("date",report_date)
        day=str(day.date() if hasattr(day,"date") else day or "Unknown date")
        parsed_day=pd.to_datetime(day,errors="coerce")
        if pd.isna(parsed_day) or parsed_day.date() >= date.today():
            continue
        clicks=row.get("clicks"); leads=row.get("leads"); spend=row.get("spend"); budget=row.get("daily_budget")
        if pd.notna(clicks) and clicks>0 and pd.notna(leads) and leads==0:
            alerts.append({"campaign_name":name,"date":day,"type":"clicks_zero_leads","metric":f"{clicks} clicks, 0 platform leads","threshold":"clicks > 0 and leads = 0","explanation":"The source campaign report records clicks but no platform-reported leads."})
        cpvl=row.get("cpvl")
        if pd.notna(cpvl) and cpvl>1200:
            alerts.append({"campaign_name":name,"date":day,"type":"cpvl_over_1200","metric":f"CPVL ₹{cpvl:,.2f}","threshold":"CPVL > ₹1,200","explanation":"Attributed campaign spend per CRM-valid lead exceeds ₹1,200."})
        if pd.notna(spend) and pd.notna(budget) and budget>0 and spend>1.2*budget:
            alerts.append({"campaign_name":name,"date":day,"type":"spend_over_budget","metric":f"Spend ₹{spend:,.2f} vs daily budget ₹{budget:,.2f}","threshold":"Spend > 120% of daily budget","explanation":"Reported spend is more than 120% of the uploaded daily budget."})
    return alerts
