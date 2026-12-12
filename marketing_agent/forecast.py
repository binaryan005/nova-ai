"""Transparent short-range projections from observed daily campaign metrics."""
from __future__ import annotations

import numpy as np
import pandas as pd

FORECAST_METRICS=("spend","clicks","leads")

def forecast_campaign_metrics(campaigns: pd.DataFrame, horizon: int = 7) -> pd.DataFrame:
    """Project daily spend/clicks/leads with least-squares linear trends.

    A metric is left missing unless it has at least three dated observations.
    This is a simple trend projection, not causal attribution or a promise.
    """
    if campaigns.empty or "date" not in campaigns or "campaign_name" not in campaigns:
        return pd.DataFrame()
    source=campaigns.copy()
    source["date"]=pd.to_datetime(source["date"],errors="coerce").dt.normalize()
    source=source.dropna(subset=["date","campaign_name"])
    if source.empty: return pd.DataFrame()
    for metric in FORECAST_METRICS:
        if metric not in source: source[metric]=np.nan
        source[metric]=pd.to_numeric(source[metric],errors="coerce")
    daily=source.groupby(["campaign_name","date"],as_index=False)[list(FORECAST_METRICS)].sum(min_count=1)
    daily=daily.sort_values(["campaign_name","date"])
    if daily.date.nunique()<3: return pd.DataFrame()
    output=[]
    for campaign,rows in daily.groupby("campaign_name",sort=False):
        origin=rows.date.min()
        x=(rows.date-origin).dt.days.to_numpy(dtype=float)
        future_dates=pd.date_range(rows.date.max()+pd.offsets.Day(1),periods=horizon,freq="D")
        future_x=np.array([(day-origin).days for day in future_dates],dtype=float)
        predictions={}
        for metric in FORECAST_METRICS:
            observed=rows[metric].notna().to_numpy()
            if int(observed.sum())<3:
                predictions[metric]=[None]*horizon
                continue
            slope,intercept=np.polyfit(x[observed],rows.loc[observed,metric].to_numpy(dtype=float),1)
            predictions[metric]=np.round(np.maximum(0,intercept+slope*future_x), 8).tolist()
        for i,day in enumerate(future_dates):
            output.append({"campaign_name":campaign,"forecast_date":day,**{metric:predictions[metric][i] for metric in FORECAST_METRICS}})
    return pd.DataFrame(output)
