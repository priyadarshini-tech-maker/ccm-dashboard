import json
import os
import sys
from datetime import date, timedelta

import gspread
from google.oauth2.service_account import Credentials
from gspread.exceptions import SpreadsheetNotFound, WorksheetNotFound

SHEETS_KEY_FILE = r"D:\secrets\ccm-sheets-key.json"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1es6fx93tDcFX6OJ6Xofj-ZHAqhc4WgajDKb3xb0D56g/edit"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
RESET = "--reset" in sys.argv
RAW = "UNFORMATTED_VALUE"

today = date.today()
today_iso = today.isoformat()


def to_date(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return date(1899, 12, 30) + timedelta(days=int(v))
    if isinstance(v, str):
        try:
            return date.fromisoformat(v.strip())
        except ValueError:
            return None
    return None


def cell(row, i):
    return row[i] if i < len(row) else ""


if os.environ.get("GOOGLE_SHEETS_KEY_JSON"):
    creds = Credentials.from_service_account_info(
        json.loads(os.environ["GOOGLE_SHEETS_KEY_JSON"]), scopes=SCOPES)
else:
    creds = Credentials.from_service_account_file(SHEETS_KEY_FILE, scopes=SCOPES)
client = gspread.authorize(creds)
try:
    sheet = client.open_by_url(SHEET_URL)
    dash_ws = sheet.worksheet("Dashboard")
    status_ws = sheet.worksheet("Status Dashboard")
    inv_ws = sheet.worksheet("Control Inventory")
    hist_ws = sheet.worksheet("History")
    issues_ws = sheet.worksheet("Issue Log")
    settings_ws = sheet.worksheet("Settings")
except SpreadsheetNotFound:
    print("ERROR: Cannot open the sheet. Check SHEET_URL and sharing with the robot.")
    raise SystemExit(1)
except WorksheetNotFound as e:
    print("ERROR: A tab is missing:", e)
    raise SystemExit(1)

# ---- 1) Read today's check results from the Status Dashboard tab ----
results = []
for r in status_ws.get_all_values(value_render_option=RAW)[1:]:
    cid = str(cell(r, 0)).strip()
    if cid:
        results.append((cid, str(cell(r, 3)).strip(), to_date(cell(r, 6))))
if not results:
    print("ERROR: No controls found on the Status Dashboard tab.")
    raise SystemExit(1)
if any(chk != today for _, _, chk in results):
    print("ERROR: The results are not from today.")
    print("Run this first:  python src\\check_github.py")
    raise SystemExit(1)

# ---- 2) Read priorities and the Red threshold ----
inv = inv_ws.get_all_values()
pcol = inv[0].index("Priority")
priority = {r[0]: r[pcol] for r in inv[1:] if r and r[0]}
try:
    red_days = int(settings_ws.get("B4")[0][0])
except (IndexError, ValueError):
    red_days = 7

# ---- 3) Optional: clear the sample data (first run only) ----
if RESET:
    hist_ws.batch_clear(["A2:D5000"])
    issues_ws.batch_clear(["A2:K200"])
    print("Cleared the sample data from History and Issue Log.")

# ---- 4) Open and close issues ----
issue_rows = issues_ws.get_all_values(value_render_option=RAW)
open_issues = {}
max_n = 0
last_row = 1
for idx, r in enumerate(issue_rows[1:], start=2):
    iid = str(cell(r, 0)).strip()
    if not iid:
        continue
    last_row = idx
    try:
        max_n = max(max_n, int(iid.split("-")[1]))
    except (IndexError, ValueError):
        pass
    if str(cell(r, 6)).strip() == "Open":
        open_issues[str(cell(r, 1)).strip()] = (idx, to_date(cell(r, 4)))

updates = []
opened, closed = [], []
days_failing = {}
next_row = last_row + 1
for cid, res, _ in results:
    if res == "Fail":
        if cid in open_issues:
            od = open_issues[cid][1]
            days_failing[cid] = (today - od).days if od else 0
        else:
            max_n += 1
            r = next_row
            next_row += 1
            row = [
                f"ISS-{max_n:03d}",
                cid,
                f"=INDEX('Control Inventory'!$B$2:$B$11,MATCH(B{r},'Control Inventory'!$A$2:$A$11,0))",
                f"=INDEX('Control Inventory'!$F$2:$F$11,MATCH(B{r},'Control Inventory'!$A$2:$A$11,0))",
                today_iso,
                "",
                "Open",
                f'=IF(E{r}="","",IF(F{r}<>"",F{r}-E{r},Settings!$B$3-E{r}))',
                f'=IFERROR(INDEX(Settings!$B$7:$B$9,MATCH(D{r},Settings!$A$7:$A$9,0)),"")',
                f'=IF(A{r}="","",IF(G{r}="Closed","Closed",IF(H{r}>=I{r},"ESCALATED","Within SLA")))',
                f"=INDEX('Control Inventory'!$G$2:$G$11,MATCH(B{r},'Control Inventory'!$A$2:$A$11,0))",
            ]
            updates.append({"range": f"A{r}:K{r}", "values": [row]})
            opened.append(cid)
            days_failing[cid] = 0
    elif cid in open_issues:
        r = open_issues[cid][0]
        updates.append({"range": f"F{r}:G{r}", "values": [[today_iso, "Closed"]]})
        closed.append(cid)

if updates:
    issues_ws.batch_update(updates, value_input_option="USER_ENTERED")
issues_ws.format("E2:F200", {"numberFormat": {"type": "DATE", "pattern": "yyyy-mm-dd"}})
issues_ws.format("H2:I200", {"numberFormat": {"type": "NUMBER", "pattern": "0"}})

# ---- 5) Add today's rows to History (re-running on the same day replaces them) ----
hist = hist_ws.get_all_values()
keep = [r[:4] for r in hist[1:] if str(cell(r, 0)).strip() and str(cell(r, 0)).strip() != today_iso]
new_rows = []
for cid, res, _ in results:
    if res == "Pass":
        st = "Green"
    elif priority.get(cid) == "Critical" or days_failing.get(cid, 0) >= red_days:
        st = "Red"
    else:
        st = "Yellow"
    new_rows.append([today_iso, cid, res, st])
all_rows = keep + new_rows
hist_ws.batch_clear(["A2:D5000"])
hist_ws.update(range_name=f"A2:D{len(all_rows) + 1}", values=all_rows, value_input_option="USER_ENTERED")
hist_ws.format("A2:A5000", {"numberFormat": {"type": "DATE", "pattern": "yyyy-mm-dd"}})

# ---- 6) Set the as-of date and the dashboard subtitle ----
settings_ws.update(range_name="B3", values=[[today_iso]], value_input_option="USER_ENTERED")
settings_ws.format("B3", {"numberFormat": {"type": "DATE", "pattern": "yyyy-mm-dd"}})
settings_ws.update(range_name="C3", values=[["Set by the script on every run."]])
dash_ws.update(
    range_name="B2",
    values=[['="GitHub repo: ccm-test-repo   |   As of "&TEXT(Settings!B3,"dd mmm yyyy")'
             '&"   |   10 controls mapped to NIST CSF, ISO 27001, CIS"']],
    value_input_option="USER_ENTERED",
)

print(f"Done for {today_iso}.")
print(f"  Issues opened: {len(opened)} {opened}")
print(f"  Issues closed: {len(closed)} {closed}")
print(f"  History rows added for today: {len(new_rows)}")
