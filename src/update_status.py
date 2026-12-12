from datetime import date

import gspread
from gspread.exceptions import SpreadsheetNotFound, WorksheetNotFound
from google.oauth2.service_account import Credentials

KEY_FILE = r"D:\secrets\ccm-sheets-key.json"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1es6fx93tDcFX6OJ6Xofj-ZHAqhc4WgajDKb3xb0D56g/edit"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# Made-up results for now. Later, real AWS checks will fill this in.
# Format: "Control_ID": ("Pass" or "Fail", "evidence text")
RESULTS = {
    "CCM-001": ("Pass", "AccountMFAEnabled = 1"),
    "CCM-002": ("Fail", "1 of 3 console users without MFA"),
    "CCM-003": ("Pass", "Account-level S3 Public Access Block is ON"),
    "CCM-004": ("Pass", "Multi-region trail logging = True"),
    "CCM-005": ("Fail", "Security group allows 0.0.0.0/0 on port 22"),
    "CCM-006": ("Pass", "All access keys younger than 90 days"),
    "CCM-007": ("Fail", "1 of 2 EBS volumes unencrypted"),
    "CCM-008": ("Fail", "MinimumPasswordLength = 6 (standard: 14)"),
    "CCM-009": ("Pass", "No users inactive for 90+ days"),
    "CCM-010": ("Fail", "Bucket has no versioning"),
}

creds = Credentials.from_service_account_file(KEY_FILE, scopes=SCOPES)
client = gspread.authorize(creds)

try:
    sheet = client.open_by_url(SHEET_URL)
    ws = sheet.worksheet("Status Dashboard")
except SpreadsheetNotFound:
    print("ERROR: Cannot open the sheet. Check SHEET_URL and sharing with the robot.")
    raise SystemExit(1)
except WorksheetNotFound:
    print("ERROR: There is no tab named 'Status Dashboard'.")
    raise SystemExit(1)

# Read the control IDs from column A so every result lands on the right row
ids = ws.col_values(1)[1:]  # skip the header row
today = date.today().isoformat()

results_col, checked_col, evidence_col = [], [], []
for cid in ids:
    if cid not in RESULTS:
        print(f"ERROR: {cid} is in the sheet but not in RESULTS.")
        raise SystemExit(1)
    result, evidence = RESULTS[cid]
    results_col.append([result])
    checked_col.append([today])
    evidence_col.append([evidence])

last_row = len(ids) + 1
ws.batch_update(
    [
        {"range": f"D2:D{last_row}", "values": results_col},
        {"range": f"G2:G{last_row}", "values": checked_col},
        {"range": f"H2:H{last_row}", "values": evidence_col},
    ],
    value_input_option="USER_ENTERED",
)

print(f"Updated {len(ids)} controls on {today}.")
for cid in ids:
    print(f"  {cid}: {RESULTS[cid][0]}")