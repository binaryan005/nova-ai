# Three-minute prototype demo

**0:00–0:30 · Launch and data integrity**
Run `streamlit run app.py`, show the dashboard and explain that no credentials or ad account are connected. Toggle **Use clearly labelled demo sample**; point out the persistent DEMO SAMPLE banner.

**0:30–1:10 · Performance**
Show spend, clicks, platform leads, CRM lead quality, CPL/CPVL availability, campaign table, and daily charts. Explain that real campaign/CRM data is missing until the provided files are uploaded.

**1:10–1:45 · Classification**
Open Lead Classification. Show the sample valid, junk, duplicate, interest, reason, and manual-review results. State that the sample is five illustrative rows, not the real 436 enquiries.

**1:45–2:25 · Recommendations and approval**
Show the four simulated campaign recommendations. The zero-lead campaign recommendation is pending human approval; approve or reject it, then show its status in SQLite-backed Change Log.

**2:25–3:00 · Alerts and update**
Show completed-day alerts and the deduplication status. Show the six-line WhatsApp-style update and its built-in Copy control; clarify that the app does not send messages.

For a data-backed demo, upload an authorized campaign CSV/XLSX and CRM CSV/XLSX. Redact personal data from any recording.
