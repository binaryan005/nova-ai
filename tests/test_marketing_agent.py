import pandas as pd
import pytest
from io import BytesIO
from openpyxl import Workbook
import sys
from types import SimpleNamespace
from marketing_agent.leads import normalize_indian_phone, classify_leads
from marketing_agent.analytics import campaign_metrics, overall_metrics, lead_attribution_available
from marketing_agent.recommendations import percentage_change, approval_status
from marketing_agent.recommendations import generate_recommendations
from marketing_agent.alerts import generate_alerts
from marketing_agent.database import Database
from google_ads_client import read_upload
import llm_analyzer

def test_indian_phone_normalization():
    assert normalize_indian_phone("+91 98765-43210") == "9876543210"
    assert normalize_indian_phone("0091 (876) 543-2109") == "8765432109"

@pytest.mark.parametrize("phone,name,message",[
    ("1234567890","Ravi","MBA fees"),
    ("9876543210","Ravi","MBA fees"),
    ("98765","Ravi","MBA fees"),
    ("9876543211","Test","MBA fees"),
    ("9876543211","AAAA","MBA fees"),
    ("9876543211","Ravi","Need medical treatment"),
])
def test_junk_detection(phone,name,message):
    result=classify_leads(pd.DataFrame([{"phone":phone,"name":name,"message":message}]))
    assert result.loc[0,"classification"] == "Junk"

def test_duplicate_detection_excludes_junk():
    df=pd.DataFrame([{"phone":"9876543211","name":"Asha","message":"MBA fees"},{"phone":"9876543211","name":"Bala","message":"PGDM placement"},{"phone":"1111111111","name":"Test","message":"MBA fees"},{"phone":"1111111111","name":"Chetan","message":"MBA fees"}])
    assert classify_leads(df).classification.tolist()==["Valid","Duplicate","Junk","Junk"]

def test_valid_interest_classification():
    df=pd.DataFrame([{"phone":"9876543211","name":"Asha","message":"Please call me, I want to apply for MBA"},{"phone":"9876543212","name":"Bala","message":"What are the fees for PGDM?"},{"phone":"9876543213","name":"Chirag","message":"MBA"},{"phone":"9876543214","name":"Diya","message":""}])
    out=classify_leads(df)
    assert out.interest_level.tolist()==["HOT","WARM","COLD","COLD"]
    assert bool(out.manual_review.iloc[-1])

def test_cpvl_and_attribution_unavailable():
    campaigns=pd.DataFrame([{"campaign_name":"Search","spend":2400,"clicks":100,"impressions":1000,"leads":10}])
    leads=classify_leads(pd.DataFrame([{"campaign_name":None,"phone":"9876543211","name":"Asha","message":"MBA fees"}]))
    assert not lead_attribution_available(leads,campaigns)
    assert pd.isna(campaign_metrics(campaigns,leads).cpvl.iloc[0])
    assert overall_metrics(campaigns,leads)["cpvl"] is None

def test_bid_change_percentage_and_five_percent_boundary():
    assert percentage_change(100,105)==pytest.approx(5)
    assert approval_status("bid",5)=="Auto-approved"
    assert approval_status("bid",5.01)=="Pending"
    assert percentage_change(0,5) is None

def test_budget_and_pause_require_approval():
    assert approval_status("budget",2)=="Pending"
    assert approval_status("pause",0)=="Pending"

def test_recommendations_create_four_campaigns_and_pending_case():
    df=pd.DataFrame([{"campaign_name":f"Campaign {i}","bidding_strategy":"Target CPA","bid_target":100,"clicks":100,"leads":0 if i==3 else 10} for i in range(4)])
    result=generate_recommendations(df)
    assert len(result)==4
    assert result[3]["percentage_change"]==pytest.approx(-8)
    assert result[3]["approval_status"]=="Pending"

def test_future_or_today_alerts_are_not_generated():
    frame=pd.DataFrame([{"campaign_name":"A","date":pd.Timestamp.today().normalize(),"clicks":10,"leads":0,"spend":1500,"daily_budget":1000}])
    assert generate_alerts(frame)==[]

def test_alert_thresholds():
    rows=pd.DataFrame([{"campaign_name":"A","date":pd.Timestamp("2026-01-01"),"clicks":5,"leads":0,"spend":1300,"daily_budget":1000,"cpvl":1201}])
    alerts=generate_alerts(rows)
    assert {a["type"] for a in alerts}=={"clicks_zero_leads","cpvl_over_1200","spend_over_budget"}

def test_alert_deduplication(tmp_path):
    db=Database(tmp_path/"test.db")
    alert={"campaign_name":"A","date":"2026-01-01","type":"spend_over_budget","metric":"₹1300","threshold":"120%","explanation":"Over"}
    assert db.save_alerts([alert])==1
    assert db.save_alerts([alert])==0
    assert len(db.get_alerts())==1

def test_missing_llm_credentials_fallback(monkeypatch):
    monkeypatch.setattr(llm_analyzer.config,"LLM_PROVIDER","")
    assert llm_analyzer.explain_campaign({"campaign_name":"A"})["source"]=="Rule-generated"

def test_invalid_llm_json_rejected():
    with pytest.raises(Exception): llm_analyzer.validate_explanation("not json")

def test_sqlite_change_persistence_and_review(tmp_path):
    db=Database(tmp_path/"test.db")
    rec={"campaign_name":"A","proposed_action":"Reduce 8%","previous_value":100,"proposed_value":92,"percentage_change":-8,"reason":"evidence","approval_status":"Pending"}
    change_id=db.save_recommendations([rec])[0]
    assert db.save_recommendations([rec])==[change_id]
    db2=Database(tmp_path/"test.db")
    assert db2.change_log()[0]["campaign"]=="A"
    assert db2.review_change(change_id,True,"Reviewer","ok")
    assert db2.change_log()[0]["approval_status"]=="Approved"
    assert not db2.review_change(change_id,False,"Reviewer","no")

def test_ingestion_flags_missing_columns():
    with pytest.raises(ValueError,match="Missing required"):
        read_upload("x.csv",b"clicks,spend\n1,2\n","campaign")

def test_ingestion_reads_campaign_csv_and_converts_numbers():
    frame=read_upload("campaigns.csv",b'Campaign Name,Date,Clicks,Spend\nSearch,12/10/2026,1,"1,250"\n',"campaign")
    assert frame.loc[0,"campaign_name"]=="Search"
    assert frame.loc[0,"clicks"]==1
    assert frame.loc[0,"spend"]==1250

def test_ingestion_reads_xlsx():
    workbook=Workbook(); sheet=workbook.active
    sheet.append(["Campaign Name","Clicks","Spend"])
    sheet.append(["Search",42,900])
    data=BytesIO(); workbook.save(data)
    frame=read_upload("campaigns.xlsx",data.getvalue(),"campaign")
    assert frame.loc[0,"campaign_name"]=="Search"
    assert frame.loc[0,"clicks"]==42

def test_pdf_layout_extracts_campaign_and_performance_tables(monkeypatch):
    campaign_header="Date            Platform        Campaign                                Bid Strategy                            Target CPA       Max CPC        Daily Budget"
    campaign_row="16-Nov-2026     Google Ads      Google Search – Brand                   Manual CPC                                                          25           1,500"
    metric_header="Impressions    Clicks      Cost (₹)      Leads           Search Impr.     Impr. Share Lost    Impr. Share Lost    Frequency"
    metric_row="          599          69         1,488                8              60                  37                   3"
    class Page:
        def __init__(self,text): self.text=text
        def extract_text(self,extraction_mode="layout"): return self.text
    class Reader:
        def __init__(self,_): self.pages=[Page(campaign_header+"\n"+campaign_row),Page(metric_header+"\n"+metric_row)]
    monkeypatch.setitem(sys.modules,"pypdf",SimpleNamespace(PdfReader=Reader))
    frame=read_upload("campaign.pdf",b"%PDF-test","campaign")
    assert len(frame)==1
    assert frame.loc[0,"campaign_name"]=="Google Search – Brand"
    assert frame.loc[0,"date"]==pd.Timestamp("2026-11-16")
    assert frame.loc[0,"impressions"]==599
    assert frame.loc[0,"clicks"]==69
    assert frame.loc[0,"spend"]==1488
    assert frame.loc[0,"leads"]==8
    assert frame.loc[0,"daily_budget"]==1500

def test_pdf_scanned_page_error_names_page(monkeypatch):
    class Page:
        def extract_text(self,extraction_mode="layout"): return ""
    class Reader:
        pages=[Page(),Page()]
        def __init__(self,_): pass
    monkeypatch.setitem(sys.modules,"pypdf",SimpleNamespace(PdfReader=Reader))
    with pytest.raises(ValueError,match=r"pages with no selectable text.*1, 2"):
        read_upload("scanned.pdf",b"%PDF-test","campaign")
