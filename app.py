"""Nova Institute local-first marketing automation dashboard."""
from __future__ import annotations
from datetime import date, timedelta
import json
import pandas as pd
import plotly.express as px
import streamlit as st

from google_ads_client import read_upload
from marketing_agent.analytics import campaign_metrics, overall_metrics, lead_attribution_available
from marketing_agent.leads import classify_leads
from marketing_agent.recommendations import generate_recommendations
from marketing_agent.alerts import generate_alerts
from marketing_agent.database import Database
from marketing_agent.presentation import format_value, format_frame
from marketing_agent.forecast import forecast_campaign_metrics
from sheets_client import connection_status
import config

st.set_page_config(page_title="Nova Institute | Marketing Intelligence",page_icon="N",layout="wide")
st.markdown("""<style>
.stApp{background:#f5f7f6;color:#18231f}.block-container{padding-top:1.6rem;max-width:1500px}
[data-testid="stMetric"]{background:white;border:1px solid #e0e7e3;border-radius:12px;padding:16px}
[data-testid="stMetricValue"]{font-size:1.5rem!important;white-space:normal!important;overflow-wrap:anywhere;line-height:1.25}
[data-testid="stMetricValue"] div{white-space:normal!important}
[data-testid="stSidebar"]{background:#172b22!important;color:#f2f7f4!important;border-right:1px solid #263f33}
[data-testid="stSidebar"] :is(h1,h2,h3,p,label,span){color:#f2f7f4!important}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *{color:#f2f7f4!important}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{background:#263f33;border-color:#708c7b}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] *{color:#f2f7f4!important}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button{background:#edf4ef;color:#172b22!important}
[data-testid="stSidebar"] input{color:#172b22}
[data-testid="stSidebar"] [data-testid="stToggle"] label{color:#f2f7f4!important}
[data-testid="stToolbar"],[data-testid="stToolbar"] *,[data-testid="stStatusWidget"],[data-testid="stStatusWidget"] *,[data-testid="stDeployButton"],[data-testid="stDeployButton"] *{color:#20352a!important;opacity:1!important}
h1,h2,h3{color:#163d2c} div[data-testid="stAlert"]{border-radius:10px}
</style>""",unsafe_allow_html=True)

db=Database(config.DATABASE_PATH)
st.title("Nova Institute · Marketing Intelligence")
st.caption("Local-first analysis · Source data only · No advertising account changes")
with st.sidebar:
    st.header("Workspace")
    page=st.radio("Navigate",["Overview","Campaign Performance","Lead Classification","AI Recommendations","Approval & Change Log","Alerts & WhatsApp Update"])
    st.divider()
    st.caption("Integrations")
    st.write("Google Sheets:",connection_status())
    llm_status=(f"Local model mode · {config.LOCAL_LLM_MODEL}" if config.LLM_PROVIDER in {"local","llama_cpp","llama.cpp"} else "Configured" if config.llm_credentials_available() else "Rule-based fallback")
    st.write("LLM:",llm_status)
    st.caption(f"Database: {config.DATABASE_PATH}")
    st.divider()
    st.subheader("Upload source files")
    campaign_file=st.file_uploader("Campaign report",type=["csv","xlsx","pdf"],key="campaign-upload")
    crm_file=st.file_uploader("CRM enquiries",type=["csv","xlsx","pdf"],key="crm-upload")
    sample_mode=st.toggle("Use clearly labelled demo sample",value=False,help="Uses a few synthetic example rows for interface demonstrations only. These are not Nova Institute results and are never added to the CRM database.")
    if campaign_file:
        try:
            frame=read_upload(campaign_file.name,campaign_file.getvalue(),"campaign")
            if frame.duplicated().any(): st.warning(f"{int(frame.duplicated().sum())} exact duplicate campaign rows detected; retained as supplied.")
            db.store_frame("campaigns",frame)
            st.success(f"Loaded {len(frame)} campaign rows")
        except Exception as exc: st.error(str(exc))
    if crm_file:
        try:
            frame=read_upload(crm_file.name,crm_file.getvalue(),"crm")
            db.store_frame("crm",frame)
            st.success(f"Loaded {len(frame)} CRM rows")
        except Exception as exc: st.error(str(exc))

campaigns=db.load_frame("campaigns")
crm=db.load_frame("crm")
if sample_mode:
    demo_day=date.today()-timedelta(days=1)
    campaigns=pd.DataFrame([
        {"campaign_name":"Google Search – Brand","date":demo_day,"impressions":4200,"clicks":310,"spend":8400.0,"leads":24,"daily_budget":10000.0,"bidding_strategy":"Maximize Conversions","bid_target":350.0},
        {"campaign_name":"Google Search – MBA Admissions","date":demo_day,"impressions":6800,"clicks":275,"spend":13750.0,"leads":18,"daily_budget":12000.0,"bidding_strategy":"Target CPA","bid_target":700.0},
        {"campaign_name":"Google Performance Max","date":demo_day,"impressions":12500,"clicks":190,"spend":9600.0,"leads":0,"daily_budget":7500.0,"bidding_strategy":"Maximize Conversions","bid_target":600.0},
        {"campaign_name":"Meta Lead Form","date":demo_day,"impressions":9500,"clicks":440,"spend":8800.0,"leads":31,"daily_budget":9000.0,"bidding_strategy":"Lowest Cost","bid_target":280.0},
    ])
    crm=pd.DataFrame([
        {"name":"Sample Asha","phone":"9876500001","message":"Please call me, I want to apply for MBA","campaign_name":"Google Search – Brand","date":demo_day},
        {"name":"Sample Bharat","phone":"9876500002","message":"What are the PGDM fees and placements?","campaign_name":"Google Search – MBA Admissions","date":demo_day},
        {"name":"Sample Chitra","phone":"9876500003","message":"MBA","campaign_name":"Google Search – Brand","date":demo_day},
        {"name":"Test Lead","phone":"1111111111","message":"MBA enquiry","campaign_name":"Meta Lead Form","date":demo_day},
        {"name":"Sample Duplicate","phone":"9876500001","message":"MBA application","campaign_name":"Google Search – Brand","date":demo_day},
    ])
    st.warning("DEMO SAMPLE MODE — all displayed campaign and lead rows are synthetic examples, not Nova Institute performance data.")
classified=classify_leads(crm) if not crm.empty else pd.DataFrame()
metrics_df=campaign_metrics(campaigns,classified if not classified.empty else None) if not campaigns.empty else pd.DataFrame()
totals=overall_metrics(campaigns,classified if not classified.empty else None) if not campaigns.empty else {}
recs=generate_recommendations(campaigns) if not campaigns.empty else []
if sample_mode:
    for recommendation in recs:
        recommendation["reason"]="[DEMO SAMPLE] "+recommendation["reason"]
if recs: db.save_recommendations(recs)

def no_data(message="Upload campaign and/or CRM files to populate this page."):
    st.info(message)
def dataframe(frame, **kwargs):
    if frame is None or frame.empty: no_data(); return
    st.dataframe(format_frame(frame),hide_index=True,width="stretch",**kwargs)

def _plain_value(value):
    if value is None or value is pd.NA or value is pd.NaT: return None
    try:
        if pd.isna(value): return None
    except (TypeError,ValueError): pass
    if hasattr(value,"item"):
        try: value=value.item()
        except (ValueError,AttributeError): pass
    if isinstance(value,(pd.Timestamp,)): return value.isoformat()
    if isinstance(value,date): return value.isoformat()
    return value

def _model_snapshot():
    campaign_fields=["campaign_name","impressions","clicks","spend","leads","valid_leads","junk_leads","duplicate_leads","ctr","platform_cpl","cpvl"]
    recent=metrics_df.copy()
    if "date" in recent:
        recent["_date_order"]=pd.to_datetime(recent.date,errors="coerce")
        recent=recent.sort_values("_date_order").drop_duplicates("campaign_name",keep="last")
    campaign_rows=[]
    if not recent.empty:
        for row in recent.to_dict("records"):
            campaign_rows.append({field:_plain_value(row.get(field)) for field in campaign_fields if field in recent.columns})
    forecast=forecast_campaign_metrics(campaigns)
    forecast_rows=[]
    if not forecast.empty:
        for name,group in forecast.groupby("campaign_name"):
            forecast_rows.append({"campaign_name":name,"next_7_day_spend":_plain_value(group.spend.sum(min_count=1)),"next_7_day_clicks":_plain_value(group.clicks.sum(min_count=1)),"next_7_day_platform_leads":_plain_value(group.leads.sum(min_count=1))})
    return {"totals":{key:_plain_value(totals.get(key)) for key in ["impressions","clicks","spend","platform_leads","valid_leads","junk_leads","duplicate_leads","platform_cpl","cpvl","lead_attribution"]},
            "campaigns":campaign_rows,
            "trend_projection_next_7_days":forecast_rows,
            "recommendations":[{key:_plain_value(item.get(key)) for key in ["campaign_name","proposed_action","percentage_change","approval_requirement","explanation"]} for item in recs],
            "alerts":[{key:_plain_value(item.get(key)) for key in ["campaign","date","type","metric","threshold"]} for item in db.get_alerts()[:6]]}

def show_model_report(key: str):
    if st.button("Generate model-assisted report",key=key,disabled=campaigns.empty):
        from llm_analyzer import generate_marketing_report
        with st.spinner("Generating a data-grounded report…"):
            st.session_state["marketing_model_report"]=generate_marketing_report(_model_snapshot())
    report=st.session_state.get("marketing_model_report")
    if report:
        st.caption(f"Narrative source: {report['source']}. Deterministic rules still control classifications and campaign actions.")
        st.write(report["summary"])
        if report["observations"]:
            st.markdown("**Observations**")
            for item in report["observations"]: st.write(f"• {item}")
        if report["recommendation_notes"]:
            st.markdown("**Recommendation explanations**")
            for item in report["recommendation_notes"]: st.write(f"• {item}")

if page=="Overview":
    st.subheader("Performance overview")
    if not campaigns.empty:
        crm_missing=classified.empty
        top=st.columns(4)
        top[0].metric("Impressions",format_value(totals.get("impressions"),"impressions"))
        top[1].metric("Clicks",format_value(totals.get("clicks"),"clicks"))
        top[2].metric("Spend",format_value(totals.get("spend"),"spend"))
        top[3].metric("Total platform leads",format_value(totals.get("platform_leads"),"platform_leads"))
        lower=st.columns(3)
        lower[0].metric("Valid leads",format_value(totals.get("valid_leads"),"valid_leads",crm_missing=crm_missing))
        junk=format_value(totals.get("junk_leads"),"junk_leads",crm_missing=crm_missing)
        duplicate=format_value(totals.get("duplicate_leads"),"duplicate_leads",crm_missing=crm_missing)
        junk_duplicate="N/A – upload CRM file" if junk==duplicate=="N/A – upload CRM file" else f"{junk} / {duplicate}"
        lower[1].metric("Junk / duplicate",junk_duplicate)
        cpl=format_value(totals.get("platform_cpl"),"platform_cpl")
        cpvl=format_value(totals.get("cpvl"),"cpvl",crm_missing=(crm_missing or totals.get("lead_attribution")!="available"))
        lower[2].metric("CPL / CPVL",f"{cpl} / {cpvl}")
        st.caption(f"CRM-to-campaign attribution: {totals.get('lead_attribution','unavailable')}. Platform leads and CRM-valid leads are separate measurements.")
        st.subheader("Campaign snapshot"); dataframe(metrics_df)
        if "date" in campaigns and "spend" in campaigns:
            daily=campaigns.dropna(subset=["date"]).groupby("date",as_index=False).spend.sum()
            if not daily.empty: st.plotly_chart(px.bar(daily,x="date",y="spend",title="Daily spend",labels={"spend":"Spend (source currency)","date":"Date"}),width="stretch")
    else: no_data()
    st.subheader("Model-assisted report")
    st.caption("Uses campaign aggregates only; CRM names, phone numbers, and message text are not sent to the model. With no model server/key, a labelled rule-generated report is used.")
    show_model_report("overview-model-report")
    st.subheader("Integration status"); st.write("Google Sheets:",connection_status()); st.write("LLM:",llm_status)

elif page=="Campaign Performance":
    st.subheader("Campaign performance")
    if campaigns.empty: no_data()
    else:
        dataframe(metrics_df)
        if "date" in campaigns and campaigns.date.notna().any():
            daily=campaigns.dropna(subset=["date"]).groupby("date",as_index=False).agg(spend=("spend","sum"))
            if not daily.empty: st.plotly_chart(px.line(daily,x="date",y="spend",markers=True,title="Daily spend"),width="stretch")
        if "date" in classified and not classified.empty:
            temp=classified.copy(); temp["date"]=pd.to_datetime(temp.date,errors="coerce").dt.date
            daily=temp[temp.classification=="Valid"].groupby("date",as_index=False).size()
            if not daily.empty: st.plotly_chart(px.bar(daily,x="date",y="size",title="Daily valid CRM leads",labels={"size":"Valid leads"}),width="stretch")
        else: st.caption("Daily valid-lead chart unavailable: CRM date column is missing or empty.")
        st.subheader("Seven-day trend projection")
        st.caption("Linear trend from observed daily campaign data; at least three distinct dates are required. These are indicative projections, not guaranteed outcomes.")
        projections=forecast_campaign_metrics(campaigns)
        if projections.empty: st.info("Upload at least three dated campaign observations to calculate a trend projection.")
        else: dataframe(projections)

elif page=="Lead Classification":
    st.subheader("CRM lead classification")
    if classified.empty: no_data("Upload a CRM enquiry CSV/XLSX to classify its actual rows.")
    else:
        counts=classified.classification.value_counts(); cols=st.columns(3)
        for col,label,field in zip(cols,["Valid","Junk","Duplicate"],["valid_leads","junk_leads","duplicate_leads"]):
            col.metric(label,format_value(int(counts.get(label,0)),field))
        st.caption(f"Rows classified: {len(classified)} · No records were generated.")
        interests=classified[classified.classification=="Valid"].interest_level.value_counts()
        st.write("Valid lead interest")
        dataframe(interests.rename_axis("interest_level").reset_index(name="leads"))
        dataframe(classified)

elif page=="AI Recommendations":
    st.subheader("Simulated campaign recommendations")
    st.caption("Recommendations use deterministic rules and uploaded campaign values. No advertising platform is connected; ad copy and creative are never changed.")
    if not recs: no_data("Upload campaign data to create source-grounded recommendations.")
    else: dataframe(pd.DataFrame(recs))
    st.caption("A configured LLM can add a natural-language summary and explanations. Its text never changes the rule-generated actions or approval status.")
    show_model_report("recommendations-model-report")

elif page=="Approval & Change Log":
    st.subheader("Approval & change log")
    rows=db.change_log()
    if not rows: no_data("Recommendations will appear here after campaign data is uploaded.")
    else:
        dataframe(pd.DataFrame(rows))
        pending=[x for x in rows if x["approval_status"]=="Pending"]
        if pending:
            options={f"{x['campaign']} · {x['proposed_change']} · {x['change_id'][:8]}":x for x in pending}
            chosen=st.selectbox("Pending change",list(options))
            reviewer=st.text_input("Reviewer")
            comment=st.text_input("Approval/rejection comment")
            c1,c2=st.columns(2)
            if c1.button("Approve",type="primary"):
                if db.review_change(options[chosen]["change_id"],True,reviewer,comment): st.success("Approved"); st.rerun()
                else: st.warning("This item is no longer pending.")
            if c2.button("Reject"):
                if db.review_change(options[chosen]["change_id"],False,reviewer,comment): st.success("Rejected"); st.rerun()
                else: st.warning("This item is no longer pending.")

elif page=="Alerts & WhatsApp Update":
    st.subheader("End-of-day alerts")
    if metrics_df.empty: no_data()
    else:
        if "date" in metrics_df:
            dates=pd.to_datetime(metrics_df.date,errors="coerce").dt.date
            completed=metrics_df[dates.notna() & (dates < date.today())].copy()
            found=generate_alerts(completed)
            if sample_mode:
                for alert in found:
                    alert["campaign_name"]="[DEMO SAMPLE] "+alert["campaign_name"]
                    alert["explanation"]="DEMO SAMPLE — "+alert["explanation"]
            added=db.save_alerts(found)
            st.caption(f"Checked completed reporting dates only · {added} new alert(s) persisted")
        else: st.caption("Alerts require a campaign report date; no end-of-day alerts generated.")
        alerts=db.get_alerts(); dataframe(pd.DataFrame(alerts)) if alerts else st.success("No persisted alerts.")
    st.subheader("WhatsApp-style update")
    if campaigns.empty:
        no_data("Upload campaign/CRM data to create a report. The update will not invent missing figures.")
    else:
        pending=[r for r in db.change_log() if r["approval_status"]=="Pending"]
        observations=[]
        for r in recs:
            if "zero" in r["explanation"].lower(): observations.append(f"{r['campaign_name']}: clicks recorded with zero platform leads.")
        lines=["Nova Institute marketing update"]
        perf=(f"Impr. {totals['impressions']:,.0f}" if totals.get("impressions") is not None else "impressions unavailable")
        perf+=f" · clicks {totals['clicks']:,.0f}" if totals.get("clicks") is not None else " · clicks unavailable"
        lines.append(f"Campaigns: {format_value(len(campaigns),'campaigns')} · {perf} · spend {format_value(totals.get('spend'),'spend')}")
        lines.append(f"Valid CRM leads: {format_value(totals.get('valid_leads'),'valid_leads',crm_missing=classified.empty)}")
        lines.append(f"CPVL: {format_value(totals.get('cpvl'),'cpvl',crm_missing=(classified.empty or totals.get('lead_attribution')!='available'))}")
        alerts=db.get_alerts()
        alert_summary=f"{alerts[0]['campaign']}: {alerts[0]['metric']}" if alerts else (observations[0] if observations else "none flagged in supplied metrics")
        lines.append("Alerts: "+alert_summary)
        lines.append(f"Actions requiring approval: {len(pending)}." if pending else "Actions requiring approval: none.")
        update="\n".join(["Nova Institute · "+lines[1],f"Leads: {format_value(totals.get('platform_leads'),'platform_leads')} platform · {format_value(totals.get('valid_leads'),'valid_leads',crm_missing=classified.empty)} valid CRM",*lines[3:]])
        st.code(update,language=None)  # Streamlit's code block includes a Copy button.
        st.caption("Copy this update into WhatsApp yourself; no message is sent.")
        st.subheader("Model-assisted report")
        show_model_report("whatsapp-model-report")
        st.download_button("Download campaign report CSV",metrics_df.to_csv(index=False).encode(),"nova_campaign_report.csv","text/csv")
        if not classified.empty: st.download_button("Download classified CRM CSV",classified.to_csv(index=False).encode(),"nova_classified_crm.csv","text/csv")
