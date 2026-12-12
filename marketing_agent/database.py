from __future__ import annotations
import json, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path

class Database:
    def __init__(self,path="nova_marketing.sqlite3"):
        self.path=str(path); self.initialize()
    def connect(self):
        con=sqlite3.connect(self.path); con.row_factory=sqlite3.Row; return con
    def initialize(self):
        with self.connect() as c:
            c.executescript('''CREATE TABLE IF NOT EXISTS changes (
                change_id TEXT PRIMARY KEY, campaign TEXT NOT NULL, proposed_change TEXT NOT NULL,
                previous_value TEXT, proposed_value TEXT, percentage_change REAL, reason TEXT,
                approval_status TEXT NOT NULL, timestamp TEXT NOT NULL, reviewer TEXT, comment TEXT, reviewed_at TEXT);
                CREATE TABLE IF NOT EXISTS alerts (
                alert_id INTEGER PRIMARY KEY AUTOINCREMENT, campaign TEXT NOT NULL, date TEXT NOT NULL,
                type TEXT NOT NULL, metric TEXT, threshold TEXT, explanation TEXT, created_at TEXT NOT NULL,
                UNIQUE(campaign,date,type));
                CREATE TABLE IF NOT EXISTS datasets (
                dataset_key TEXT PRIMARY KEY, records TEXT NOT NULL, updated_at TEXT NOT NULL);
            ''')
            columns={row[1] for row in c.execute("PRAGMA table_info(changes)")}
            if "reviewed_at" not in columns: c.execute("ALTER TABLE changes ADD COLUMN reviewed_at TEXT")
    def save_recommendations(self, recommendations):
        now=datetime.now(timezone.utc).isoformat(); created=[]
        with self.connect() as c:
            for r in recommendations:
                # Stable key keeps reruns from duplicating the same recommendation.
                key=f"{r['campaign_name']}|{r['proposed_action']}|{r.get('previous_value')}|{r.get('proposed_value')}|{r.get('reason')}"
                cid=str(uuid.uuid5(uuid.NAMESPACE_URL,key))
                c.execute("INSERT OR IGNORE INTO changes(change_id,campaign,proposed_change,previous_value,proposed_value,percentage_change,reason,approval_status,timestamp,reviewer,comment,reviewed_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(cid,r['campaign_name'],r['proposed_action'],_json(r.get('previous_value')),_json(r.get('proposed_value')),r.get('percentage_change'),r.get('reason'),r.get('approval_status','Pending'),now,None,None,None))
                created.append(cid)
        return created
    def change_log(self):
        with self.connect() as c: return [dict(x) for x in c.execute("SELECT * FROM changes ORDER BY timestamp DESC")]
    def review_change(self,change_id,approve,reviewer="",comment=""):
        status="Approved" if approve else "Rejected"
        with self.connect() as c:
            cur=c.execute("UPDATE changes SET approval_status=?,reviewer=?,comment=?,reviewed_at=? WHERE change_id=? AND approval_status='Pending'",(status,reviewer,comment,datetime.now(timezone.utc).isoformat(),change_id))
            return cur.rowcount==1
    def save_alerts(self,alerts):
        now=datetime.now(timezone.utc).isoformat(); n=0
        with self.connect() as c:
            for a in alerts:
                cur=c.execute("INSERT OR IGNORE INTO alerts(campaign,date,type,metric,threshold,explanation,created_at) VALUES(?,?,?,?,?,?,?)",(a['campaign_name'],a['date'],a['type'],a['metric'],a['threshold'],a['explanation'],now)); n+=cur.rowcount
        return n
    def get_alerts(self):
        with self.connect() as c: return [dict(x) for x in c.execute("SELECT * FROM alerts ORDER BY date DESC, alert_id DESC")]
    def store_frame(self,key,frame):
        data=frame.where(frame.notna(),None).to_json(orient="records",date_format="iso")
        with self.connect() as c: c.execute("INSERT OR REPLACE INTO datasets VALUES(?,?,?)",(key,data,datetime.now(timezone.utc).isoformat()))
    def load_frame(self,key):
        import pandas as pd
        with self.connect() as c: row=c.execute("SELECT records FROM datasets WHERE dataset_key=?",(key,)).fetchone()
        return pd.DataFrame(json.loads(row[0])) if row else pd.DataFrame()

def _json(value):
    return None if value is None else json.dumps(value,ensure_ascii=False)
