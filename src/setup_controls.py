import csv
from pathlib import Path

import gspread
from google.oauth2.service_account import Credentials
from gspread.exceptions import SpreadsheetNotFound, WorksheetNotFound

KEY_FILE = r"D:\secrets\ccm-sheets-key.json"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1es6fx93tDcFX6OJ6Xofj-ZHAqhc4WgajDKb3xb0D56g/edit"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

HEADER = ["Control_ID", "Control_Name", "NIST_CSF_2.0", "ISO_27001_2022",
          "CIS_Controls_v8", "Priority", "Owner", "Test_Method", "Frequency"]

CONTROLS = [
    ["CCM-001", "Two-factor authentication enabled on the account", "PR.AA", "A.8.5", "6.5", "Critical", "Account Owner", "GET /user (two_factor_authentication)", "Daily"],
    ["CCM-002", "Default branch is protected", "PR.PS", "A.8.32", "16.1", "Critical", "Repo Admin", "GET branch protection and rulesets", "Daily"],
    ["CCM-003", "Pull request reviews required before merge", "PR.PS", "A.8.32", "16.1", "Critical", "Repo Admin", "Branch protection: required_pull_request_reviews", "Daily"],
    ["CCM-004", "Secret scanning enabled", "PR.DS", "A.8.12", "16.12", "Critical", "Security Lead", "GET repo: security_and_analysis.secret_scanning", "Daily"],
    ["CCM-005", "Push protection for secrets enabled", "PR.DS", "A.8.12", "16.12", "High", "Security Lead", "GET repo: secret_scanning_push_protection", "Daily"],
    ["CCM-006", "Dependabot alerts enabled", "ID.RA", "A.8.8", "16.5", "High", "Security Lead", "GET /vulnerability-alerts", "Daily"],
    ["CCM-007", "No open critical or high Dependabot alerts", "ID.RA", "A.8.8", "7.7", "High", "Engineering Lead", "GET /dependabot/alerts?state=open", "Daily"],
    ["CCM-008", "Workflow token is read-only by default", "PR.AA", "A.5.15", "6.8", "Medium", "Repo Admin", "GET /actions/permissions/workflow", "Daily"],
    ["CCM-009", "SECURITY.md policy file present", "ID.RA", "A.6.8", "17.3", "Medium", "Security Lead", "GET /contents/SECURITY.md", "Daily"],
    ["CCM-010", "CODEOWNERS file present", "GV.RR", "A.5.2", "16.1", "Medium", "Engineering Lead", "GET /contents/CODEOWNERS", "Daily"],
]

MAPPING = {
    "CCM-001": ('PR.AA-03', 'A.8.5', '6.5'),
    "CCM-002": ('PR.PS-06', 'A.8.32', '16.1'),
    "CCM-003": ('PR.PS-06', 'A.8.25', '16.1'),
    "CCM-004": ('PR.DS-01', 'A.8.12', '16.12'),
    "CCM-005": ('PR.DS-01', 'A.8.12', '16.12'),
    "CCM-006": ('ID.RA-01', 'A.8.8', '16.5'),
    "CCM-007": ('PR.PS-02', 'A.8.8', '7.7'),
    "CCM-008": ('PR.AA-05', 'A.5.15', '6.8'),
    "CCM-009": ('ID.RA-08', 'A.8.8', '16.2'),
    "CCM-010": ('GV.RR-02', 'A.5.2', '16.1'),
}
for _row in CONTROLS:
    _row[2], _row[3], _row[4] = MAPPING[_row[0]]

# 1) Save the inventory in the project folder (this goes to GitHub)
csv_path = Path(__file__).resolve().parent.parent / "data" / "controls.csv"
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([HEADER] + CONTROLS)
print("Saved", csv_path)

# 2) Update the Google Sheet
creds = Credentials.from_service_account_file(KEY_FILE, scopes=SCOPES)
client = gspread.authorize(creds)
try:
    sheet = client.open_by_url(SHEET_URL)
    inv = sheet.worksheet("Control Inventory")
    dash = sheet.worksheet("Dashboard")
except SpreadsheetNotFound:
    print("ERROR: Cannot open the sheet. Check SHEET_URL and sharing with the robot.")
    raise SystemExit(1)
except WorksheetNotFound as e:
    print("ERROR: A tab is missing:", e)
    raise SystemExit(1)

inv.update(range_name="A1:I11", values=[HEADER] + CONTROLS)
dash.update(
    range_name="B2",
    values=[['="GitHub repo: ccm-test-repo   |   As of "&TEXT(Settings!B3,"dd mmm yyyy")'
             '&"   |   10 controls mapped to NIST CSF, ISO 27001, CIS   |   SAMPLE HISTORY DATA"']],
    value_input_option="USER_ENTERED",
)
print("Updated the Control Inventory tab and the Dashboard subtitle.")