# Nova Institute AI Marketing Automation Agent

A local-first Streamlit workspace for campaign reporting and CRM enquiry analysis. It reads only the files you upload. It does not contact advertising accounts, invent campaign or lead records, edit ads, or require API credentials to launch.

## Quick start

Requires Python 3.13 or newer.

```bash
cd ai_ads_analyser
python3.13 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
streamlit run app.py
```

## Dashboard pages

- **Overview** — KPIs, campaign snapshot, and daily spend.
- **Campaign Performance** — campaign metrics plus daily spend and valid-lead charts.
- **Lead Classification** — deterministic labels, reasons, interest, and manual-review flags.
- **AI Recommendations** — simulated campaign actions and approval requirements.
- **Approval & Change Log** — review pending actions and inspect persisted decisions.
- **Alerts & WhatsApp Update** — completed-day alerts and a copyable update; no message is sent.

## Demo mode

Turn on **Use clearly labelled demo sample** in the sidebar to preview the four campaign cards and a few illustrative CRM leads. The banner identifies all demo figures as synthetic. Turn it off and upload your own CSV/XLSX exports for source data. The demo records are defined in the app and are not saved as the uploaded CRM dataset.

## Limitations

- Demo mode uses synthetic sample data; it is not Nova Institute performance data.
- There is no live Google Ads, Meta Ads, or WhatsApp API connection. Recommendations are simulated and cannot change campaign settings.
- PDF extraction is best-effort and intended for selectable-text tables. Scanned PDFs are not OCR'd; the error identifies pages without selectable text.
- CRM valid-lead counts can be calculated without attribution, but campaign-level CPVL/valid leads are unavailable unless CRM rows include a campaign column matching campaign names.
- Currency is displayed with the ₹ symbol and assumes source spend is in INR; no conversion is applied.
- The compact local model provides language summaries, not statistical certainty. Quantitative projections use a simple linear trend and may be unreliable with short, seasonal, or changing campaign histories.

The app opens with an empty state until you select demo mode or upload source files. The source repository does not contain the actual CRM export, so it does not include the claimed 436 enquiries.

Run automated checks:

```bash
pytest
```

## Data and decisions

- Canonical input columns, aliases, and missing-data handling are in [DATA_DICTIONARY.md](DATA_DICTIONARY.md).
- Deterministic Indian phone checks and lead classification run locally. Unclear cases are marked for manual review.
- CPVL is shown only when uploaded CRM records can be attributed to campaign names. Otherwise it remains unavailable; campaign-attributed valid-lead counts are not inferred.
- Recommendations are simulated from observed values. Up to 5% bid/target changes can be auto-approved. Larger changes, budget changes, and pauses require a human. There is no integration that can execute a recommendation.
- Alerts are persisted once per campaign/date/type and are evaluated only for dates before the current local date (after the reporting day has ended).
- SQLite stores uploaded datasets, alerts, and change log data in `nova_marketing.sqlite3` by default. CRM data can contain personal information; keep the database local and protected. Do not commit it.
- CSV downloads work without Google credentials. Optional Sheets status is shown in the sidebar.

## Optional integrations

Copy `.env.example` to `.env`. A missing model server or invalid hosted LLM key uses deterministic text fallback; it never controls lead classification, metrics, or approval status. Google Sheets is optional: install `pip install -e '.[sheets]'`, then configure a service-account file and spreadsheet ID.

### Local small-model reports

The dashboard can call a local OpenAI-compatible llama.cpp server. The default example uses Qwen2.5 1.5B Instruct Q4_K_M (about 1.1 GB). On a Mac, install/build llama.cpp, then run:

```bash
llama-server -hf Qwen/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M --alias qwen2.5-1.5b-instruct --host 127.0.0.1 --port 8080
```

Set `LLM_PROVIDER=local`, `LOCAL_LLM_BASE_URL=http://127.0.0.1:8080/v1`, and `LOCAL_LLM_MODEL=qwen2.5-1.5b-instruct` in `.env`. The model receives campaign aggregates, deterministic recommendations, and trend projections only; it does not receive CRM names, phone numbers, or message text. If the server is unavailable, the app labels its report as rule-generated. Model text can explain recommendations but cannot change them.

## Project structure

```text
app.py                         Streamlit dashboard
google_ads_client.py           Local CSV/XLSX/structured PDF ingestion
marketing_agent/leads.py       Phone normalization and deterministic classification
marketing_agent/analytics.py   Metrics and attribution checks
marketing_agent/recommendations.py  Simulated actions and approval rules
marketing_agent/alerts.py      End-of-day alert rules
marketing_agent/database.py    SQLite persistence
llm_analyzer.py                Optional, validated natural-language explanations
sheets_client.py               Optional Google Sheets adapter
tests/                         Automated business-rule tests
```

## Audit, review, and demo

See [CODEBASE_AUDIT.md](CODEBASE_AUDIT.md), [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md), [AGENT_REVIEW.md](AGENT_REVIEW.md), and [DEMO_SCRIPT.md](DEMO_SCRIPT.md).

## Attribution and license

The tracked checkout had no license file. No new license is asserted here; add the original project license text if it exists outside this checkout. The GitHub traffic code has been removed because GitHub page views/clones are not advertising metrics.
