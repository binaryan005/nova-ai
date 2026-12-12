# Codebase audit

## Existing architecture

The repository is a small script pipeline. `main.py` fetches records, writes to Google Sheets, calls an LLM, then writes insights. `scheduler.py` reruns that pipeline daily. `config.py` reads environment variables, while `sheets_client.py` authenticates eagerly with a service account. `llm_analyzer.py` contains provider-specific calls and prompts.

## Findings and reusable components

- The project targets Python 3.13 in `pyproject.toml`; the installed environment now has Python 3.13.
- `config.py`'s environment loading pattern and the optional Google Sheets integration concept are reusable.
- The project has no actual campaign or CRM dataset, and no license file is present in the tracked checkout.
- `google_ads_client.py` fetches GitHub repository traffic and maps it to advertising metrics. This source and mapping are invalid for marketing analysis and are removed.
- `main.py`, the old scheduled pipeline, and the repository traffic prompt in `llm_analyzer.py` are replaced by the local dashboard workflow.
- `sheets_client.py` currently makes credentials mandatory at import/initialization; Sheets becomes an optional adapter.

## Dependency conflicts and gaps

The legacy requirements list Google/LLM services and `schedule`, but no dashboard, analysis, validation, database, or test dependencies. `pyproject.toml` additionally pins an unrelated Google Ads SDK. The new dependency set centers on Pandas, NumPy, Pydantic, SQLite (Python standard library), Streamlit, Plotly, and Pytest. Google and LLM SDKs are optional extras and imported lazily.

## Implementation plan

1. Replace the traffic source with CSV/XLSX and structured-PDF ingestion, using explicit column aliases and validation.
2. Add deterministic lead classification, campaign analytics, recommendation policy, alerts, and SQLite persistence.
3. Add an optional LLM explanation adapter and optional Sheets status without making either a launch requirement.
4. Build the seven-page Streamlit dashboard and downloadable reports/WhatsApp update.
5. Document the data contract, privacy boundaries, setup, and demo flow; add focused automated tests.
