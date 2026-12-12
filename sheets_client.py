"""Optional Google Sheets adapter. Import/use only when configured."""
from pathlib import Path
import config

def connection_status() -> str:
    if not config.SPREADSHEET_ID: return "Not configured (local dashboard remains available)"
    if not Path(config.GOOGLE_SERVICE_ACCOUNT_FILE).exists(): return "Spreadsheet ID configured; service account file unavailable"
    try:
        import gspread
        from google.oauth2.service_account import Credentials
        scopes=["https://www.googleapis.com/auth/spreadsheets"]
        creds=Credentials.from_service_account_file(config.GOOGLE_SERVICE_ACCOUNT_FILE,scopes=scopes)
        client=gspread.authorize(creds); client.open_by_key(config.SPREADSHEET_ID)
        return "Connected"
    except Exception as exc:
        return f"Unavailable: {exc}"

class SheetsClient:
    def __init__(self):
        if connection_status() != "Connected": raise RuntimeError(connection_status())
        import gspread
        from google.oauth2.service_account import Credentials
        self.client=gspread.authorize(Credentials.from_service_account_file(config.GOOGLE_SERVICE_ACCOUNT_FILE,scopes=["https://www.googleapis.com/auth/spreadsheets"]))
        self.sheet=self.client.open_by_key(config.SPREADSHEET_ID)
    def write_frame(self, title, frame):
        ws=self.sheet.worksheet(title) if title in [w.title for w in self.sheet.worksheets()] else self.sheet.add_worksheet(title,rows=1000,cols=max(1,len(frame.columns)))
        ws.clear(); ws.update([list(frame.columns)]+frame.fillna("").astype(str).values.tolist())
