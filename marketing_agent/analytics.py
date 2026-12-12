import pandas as pd

def safe_divide(n, d):
    return None if pd.isna(n) or pd.isna(d) or d == 0 else float(n)/float(d)

def lead_attribution_available(leads: pd.DataFrame, campaigns: pd.DataFrame) -> bool:
    if "campaign_name" not in leads or "campaign_name" not in campaigns or leads.empty or campaigns.empty: return False
    known = {str(v).strip().casefold() for v in campaigns.campaign_name.dropna()}
    attributed = leads.campaign_name.dropna().astype(str).str.strip().str.casefold()
    return bool(len(attributed) and attributed.isin(known).any())

def campaign_metrics(campaigns: pd.DataFrame, classified_leads: pd.DataFrame | None = None):
    out=campaigns.copy()
    for col in ("impressions", "clicks", "spend", "leads", "daily_budget"):
        if col not in out: out[col]=pd.NA
    attr=classified_leads is not None and lead_attribution_available(classified_leads, out)
    grouped={}
    if attr:
        matched=classified_leads[classified_leads.campaign_name.notna()].copy()
        grouped=matched.groupby(matched.campaign_name.astype(str).str.strip().str.casefold())["classification"].value_counts().unstack(fill_value=0).to_dict("index")
    rows=[]
    for row in out.to_dict("records"):
        name=str(row.get("campaign_name", "")); key=name.strip().casefold(); counts=grouped.get(key,{}) if attr else {}
        valid=int(counts.get("Valid",0)); junk=int(counts.get("Junk",0)); dup=int(counts.get("Duplicate",0))
        imp=row.get("impressions"); clicks=row.get("clicks"); spend=row.get("spend"); leads=row.get("leads")
        rows.append({**row,"valid_leads":valid if attr else None,"junk_leads":junk if attr else None,"duplicate_leads":dup if attr else None,
         "ctr":safe_divide(clicks,imp)*100 if safe_divide(clicks,imp) is not None else None,
         "cpc":safe_divide(spend,clicks),"platform_cpl":safe_divide(spend,leads),
         "cpvl":safe_divide(spend,valid) if attr else None,
         "conversion_rate":safe_divide(leads,clicks)*100 if safe_divide(leads,clicks) is not None else None,
         "budget_utilization":safe_divide(spend,row.get("daily_budget"))*100 if safe_divide(spend,row.get("daily_budget")) is not None else None,
         "lead_attribution":"available" if attr else "unavailable"})
    return pd.DataFrame(rows)

def overall_metrics(campaigns: pd.DataFrame, classified_leads: pd.DataFrame | None = None):
    metrics={"impressions":None,"clicks":None,"spend":None,"platform_leads":None,"valid_leads":None,"junk_leads":None,"duplicate_leads":None,"ctr":None,"cpc":None,"platform_cpl":None,"cpvl":None,"conversion_rate":None,"lead_attribution":"unavailable"}
    for key in ("impressions","clicks","spend","leads"):
        if key in campaigns and campaigns[key].notna().any(): metrics["platform_leads" if key=="leads" else key]=float(campaigns[key].sum())
    metrics["ctr"]=safe_divide(metrics["clicks"],metrics["impressions"])
    if metrics["ctr"] is not None: metrics["ctr"]*=100
    metrics["cpc"]=safe_divide(metrics["spend"],metrics["clicks"])
    metrics["platform_cpl"]=safe_divide(metrics["spend"],metrics["platform_leads"])
    metrics["conversion_rate"]=safe_divide(metrics["platform_leads"],metrics["clicks"])
    if metrics["conversion_rate"] is not None: metrics["conversion_rate"]*=100
    if classified_leads is not None and not classified_leads.empty:
        counts=classified_leads.classification.value_counts()
        metrics.update(valid_leads=int(counts.get("Valid",0)),junk_leads=int(counts.get("Junk",0)),duplicate_leads=int(counts.get("Duplicate",0)))
        metrics["lead_attribution"]="available" if lead_attribution_available(classified_leads,campaigns) else "unavailable"
        # Report CPVL only when CRM rows are matched to uploaded campaigns.
        if metrics["lead_attribution"]=="available":
            metrics["cpvl"]=safe_divide(metrics["spend"],metrics["valid_leads"])
    return metrics
