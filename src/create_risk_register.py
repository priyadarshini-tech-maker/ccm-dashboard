import sys

import gspread
from google.oauth2.service_account import Credentials
from gspread.exceptions import SpreadsheetNotFound, WorksheetNotFound

KEY_FILE = r"D:\secrets\ccm-sheets-key.json"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1es6fx93tDcFX6OJ6Xofj-ZHAqhc4WgajDKb3xb0D56g/edit"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
TAB = "Risk Register"
RESET = "--reset" in sys.argv

creds = Credentials.from_service_account_file(KEY_FILE, scopes=SCOPES)
client = gspread.authorize(creds)
try:
    sheet = client.open_by_url(SHEET_URL)
    settings = sheet.worksheet("Settings")
except SpreadsheetNotFound:
    print("ERROR: Cannot open the sheet. Check sharing with the robot.")
    raise SystemExit(1)
except WorksheetNotFound as e:
    print("ERROR: A tab is missing:", e)
    raise SystemExit(1)

if TAB in [w.title for w in sheet.worksheets()]:
    if not RESET:
        print("The 'Risk Register' tab already exists, so nothing was changed. Your edits are safe.")
        print("To rebuild it from scratch (this deletes your edits), run again with --reset")
        raise SystemExit(0)
    sheet.del_worksheet(sheet.worksheet(TAB))

HEADER = ["Control_ID", "Control_Name", "Priority", "Current_Result", "Days_Failing",
          "Likelihood_1to5", "Impact_1to5", "Risk_Score", "Risk_Rating", "Treatment",
          "Risk_Owner", "Treatment_Plan", "Approved_By", "Exception_Expiry", "Treatment_Status"]

# control: (likelihood, impact, treatment, plan, approved_by, expiry)
INPUT = {
    "CCM-001": (2, 5, "Fix", "Keep two-factor authentication on; recovery codes stored offline.", "", ""),
    "CCM-002": (4, 5, "Fix", "Add a branch ruleset on main that blocks direct pushes.", "", ""),
    "CCM-003": (4, 4, "Fix", "Require 1 approving review in the ruleset.", "", ""),
    "CCM-004": (2, 5, "Fix", "Keep secret scanning enabled.", "", ""),
    "CCM-005": (2, 4, "Fix", "Keep push protection enabled.", "", ""),
    "CCM-006": (3, 4, "Fix", "Enable Dependabot alerts in repository settings.", "", ""),
    "CCM-007": (3, 4, "Fix", "Clears when CCM-006 is enabled and open alerts are fixed.", "", ""),
    "CCM-008": (2, 3, "Fix", "Keep workflow permissions on read-only.", "", ""),
    "CCM-009": (3, 2, "Fix", "Keep SECURITY.md in the repository.", "", ""),
    "CCM-010": (3, 2, "Accept",
                "EXAMPLE exception for demonstration: single-maintainer test repo, the owner reviews all changes.",
                "Repo owner", "2027-03-15"),
}

INV = "'Control Inventory'!"
STA = "'Status Dashboard'!"
rows = [HEADER]
for i, cid in enumerate(INPUT):
    r = i + 2
    lik, imp, treat, plan, appr, exp = INPUT[cid]
    rows.append([
        cid,
        f"""=INDEX({INV}$B$2:$B$11,MATCH($A{r},{INV}$A$2:$A$11,0))""",
        f"""=INDEX({INV}$F$2:$F$11,MATCH($A{r},{INV}$A$2:$A$11,0))""",
        f"""=INDEX({STA}$D$2:$D$11,MATCH($A{r},{STA}$A$2:$A$11,0))""",
        f"""=INDEX({STA}$E$2:$E$11,MATCH($A{r},{STA}$A$2:$A$11,0))""",
        lik, imp,
        f"""=IF($D{r}="Fail",$F{r}*$G{r},0)""",
        f"""=IF($D{r}<>"Fail","None",IF($H{r}>=Settings!$B$19,"High",IF($H{r}>=Settings!$B$18,"Medium","Low")))""",
        treat,
        f"""=INDEX({INV}$G$2:$G$11,MATCH($A{r},{INV}$A$2:$A$11,0))""",
        plan, appr, exp,
        f"""=IF($D{r}<>"Fail","Passing",IF($J{r}="Accept",IF($N{r}="","Accepted: expiry missing",IF($N{r}<Settings!$B$3,"Acceptance expired","Accepted")),IF($J{r}="","No treatment chosen","Open: "&$J{r})))""",
    ])

# Rating thresholds live in the Settings tab
settings.update(range_name="A17:B19", values=[
    ["Risk score thresholds", ""],
    ["Medium risk from score", 8],
    ["High risk from score", 15]], value_input_option="USER_ENTERED")

ws = sheet.add_worksheet(title=TAB, rows=60, cols=20)
ws.update(range_name="A1:O11", values=rows, value_input_option="USER_ENTERED")
ws.update(range_name="Q1:R6", values=[
    ["Summary", ""],
    ["High risks open", '=COUNTIF($I$2:$I$11,"High")'],
    ["Medium risks open", '=COUNTIF($I$2:$I$11,"Medium")'],
    ["Low risks open", '=COUNTIF($I$2:$I$11,"Low")'],
    ["Accepted risks", '=COUNTIF($O$2:$O$11,"Accepted")'],
    ["Expired or incomplete acceptances",
     '=COUNTIF($O$2:$O$11,"Acceptance expired")+COUNTIF($O$2:$O$11,"Accepted: expiry missing")']],
    value_input_option="USER_ENTERED")
ws.update(range_name="A13:A15", values=[
    ["Risk score = Likelihood x Impact (each 1 to 5). Blue cells are inputs you edit."],
    ["The ratings and the CCM-010 exception are example values for demonstration. Replace them with your own judgement."],
    ["Treatment options: Fix, Mitigate, Accept, Transfer. An accepted risk needs an approver and an expiry date."]],
    value_input_option="RAW")

NAVY = {"red": 0.12, "green": 0.22, "blue": 0.42}
WHITE = {"red": 1, "green": 1, "blue": 1}
BLUE = {"red": 0, "green": 0, "blue": 1}
ws.format("A1:O1", {"backgroundColor": NAVY, "horizontalAlignment": "CENTER", "wrapStrategy": "WRAP",
                    "textFormat": {"bold": True, "foregroundColor": WHITE}})
ws.format("Q1:R1", {"backgroundColor": NAVY, "textFormat": {"bold": True, "foregroundColor": WHITE}})
for rng in ("F2:G11", "J2:J11", "L2:N11"):
    ws.format(rng, {"textFormat": {"foregroundColor": BLUE}})
ws.format("L2:L11", {"wrapStrategy": "WRAP"})
ws.format("N2:N11", {"numberFormat": {"type": "DATE", "pattern": "yyyy-mm-dd"}})
ws.format("A2:A11", {"horizontalAlignment": "CENTER"})
ws.format("C2:K11", {"horizontalAlignment": "CENTER"})
ws.format("M2:O11", {"horizontalAlignment": "CENTER"})
ws.format("A13:A15", {"textFormat": {"italic": True, "foregroundColor": {"red": 0.35, "green": 0.35, "blue": 0.35}}})
ws.freeze(rows=1)

sid = ws.id


def colour(rng, text, bg, fg, kind="TEXT_EQ"):
    return {"addConditionalFormatRule": {"index": 0, "rule": {
        "ranges": [{"sheetId": sid, "startRowIndex": rng[0], "endRowIndex": rng[1],
                    "startColumnIndex": rng[2], "endColumnIndex": rng[3]}],
        "booleanRule": {"condition": {"type": kind, "values": [{"userEnteredValue": text}]},
                        "format": {"backgroundColor": bg,
                                   "textFormat": {"bold": True, "foregroundColor": fg}}}}}}


RED_BG, RED_FG = {"red": 1, "green": 0.78, "blue": 0.81}, {"red": 0.61, "green": 0, "blue": 0.02}
YEL_BG, YEL_FG = {"red": 1, "green": 0.92, "blue": 0.61}, {"red": 0.61, "green": 0.34, "blue": 0}
GRN_BG, GRN_FG = {"red": 0.78, "green": 0.94, "blue": 0.81}, {"red": 0, "green": 0.38, "blue": 0}

widths = [80, 300, 80, 95, 85, 100, 90, 85, 90, 95, 160, 330, 120, 110, 190, 30, 250, 60]
requests = []
for idx, px in enumerate(widths):
    requests.append({"updateDimensionProperties": {
        "range": {"sheetId": sid, "dimension": "COLUMNS", "startIndex": idx, "endIndex": idx + 1},
        "properties": {"pixelSize": px}, "fields": "pixelSize"}})
requests += [
    colour((1, 11, 8, 9), "High", RED_BG, RED_FG),
    colour((1, 11, 8, 9), "Medium", YEL_BG, YEL_FG),
    colour((1, 11, 8, 9), "Low", GRN_BG, GRN_FG),
    colour((1, 11, 14, 15), "expired", RED_BG, RED_FG, "TEXT_CONTAINS"),
    colour((1, 11, 14, 15), "missing", RED_BG, RED_FG, "TEXT_CONTAINS"),
    {"setDataValidation": {"range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": 11,
                                     "startColumnIndex": 9, "endColumnIndex": 10},
                           "rule": {"condition": {"type": "ONE_OF_LIST", "values": [
                               {"userEnteredValue": v} for v in ("Fix", "Mitigate", "Accept", "Transfer")]},
                                    "showCustomUi": True, "strict": True}}},
    {"setDataValidation": {"range": {"sheetId": sid, "startRowIndex": 1, "endRowIndex": 11,
                                     "startColumnIndex": 5, "endColumnIndex": 7},
                           "rule": {"condition": {"type": "NUMBER_BETWEEN", "values": [
                               {"userEnteredValue": "1"}, {"userEnteredValue": "5"}]},
                                    "strict": True}}},
]
sheet.batch_update({"requests": requests})
print("Created the Risk Register tab.")
