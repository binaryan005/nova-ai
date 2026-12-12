import json

import pandas as pd

import llm_analyzer
from marketing_agent.forecast import forecast_campaign_metrics

def test_local_llm_report_uses_validated_structured_output(monkeypatch):
    body={"choices":[{"message":{"content":json.dumps({"summary":"Clicks are available for the supplied campaigns.","observations":["One campaign has zero leads."],"recommendation_notes":["Check its tracking before applying the proposed bid change."]})}}]}
    class Response:
        def __enter__(self): return self
        def __exit__(self,*_): return False
        def read(self): return json.dumps(body).encode()
    monkeypatch.setattr(llm_analyzer.config,"LLM_PROVIDER","local")
    monkeypatch.setattr(llm_analyzer,"urlopen",lambda request,timeout: Response())
    report=llm_analyzer.generate_marketing_report({"totals":{"clicks":12},"campaigns":[],"recommendations":[]})
    assert report["source"]=="LLM-generated"
    assert report["summary"]=="Clicks are available for the supplied campaigns."

def test_llm_failure_uses_explicit_rule_fallback(monkeypatch):
    monkeypatch.setattr(llm_analyzer.config,"LLM_PROVIDER","local")
    monkeypatch.setattr(llm_analyzer,"urlopen",lambda *args,**kwargs: (_ for _ in ()).throw(TimeoutError()))
    report=llm_analyzer.generate_marketing_report({"totals":{"clicks":12,"platform_leads":2,"spend":100},"campaigns":[],"recommendations":[]})
    assert report["source"]=="Rule-generated fallback"
    assert "12 clicks" in report["summary"]

def test_forecast_requires_three_dates_and_projects_observed_trend():
    data=pd.DataFrame({"campaign_name":["A"]*3,"date":["2026-01-01","2026-01-02","2026-01-03"],"spend":[100,200,300],"clicks":[10,20,30],"leads":[1,2,3]})
    forecast=forecast_campaign_metrics(data,horizon=2)
    assert forecast.spend.tolist()==[400,500]
    assert forecast.clicks.tolist()==[40,50]
    assert forecast.leads.tolist()==[4,5]
    assert forecast.forecast_date.iloc[0]==pd.Timestamp("2026-01-04")
    assert forecast_campaign_metrics(data.iloc[:2]).empty
