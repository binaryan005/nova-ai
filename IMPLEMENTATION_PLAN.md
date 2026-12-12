# Implementation plan

1. **Local data contract:** Normalize campaign and CRM uploads from CSV/XLSX; attempt table extraction from PDFs and report when no structured table exists. Preserve missing values and source rows; never manufacture records.
2. **Deterministic analytics:** Validate and classify every CRM row; compute metrics only where source data supports them, with campaign attribution explicitly marked unavailable otherwise.
3. **Governance:** Generate simulated recommendations from observed campaign rows; persist changes and approvals in SQLite; persist end-of-day alerts with a uniqueness key.
4. **Dashboard:** Provide overview, campaign, lead, recommendations, approvals, alerts, and report pages. Uploads and exports work without credentials.
5. **Optional integrations:** Load Sheets and LLM SDKs only when configured. LLM prose is supplemental and validated; deterministic decisions remain authoritative.
6. **Verification:** Exercise the business rules, persistence, edge cases, and missing-credential paths with Pytest; launch Streamlit with no uploaded data.

The supplied repository contains no campaign or CRM source files. The dashboard therefore starts empty and will only analyze files provided by its user.
