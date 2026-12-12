from datetime import datetime

import gspread
from gspread.exceptions import SpreadsheetNotFound, WorksheetNotFound
from google.oauth2.service_account import Credentials

KEY_FILE = r"D:\secrets\ccm-sheets-key.json"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1es6fx93tDcFX6OJ6Xofj-ZHAqhc4WgajDKb3xb0D56g/edit"
ROBOT_EMAIL = "ccm-writer@ccm-dashboard-517409.iam.gserviceaccount.com"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

creds = Credentials.from_service_account_file(KEY_FILE, scopes=SCOPES)
client = gspread.authorize(creds)

try:
    sheet = client.open_by_url(SHEET_URL)
except SpreadsheetNotFound:
    print("ERROR: Google could not find or open the sheet.")
    print("1) Check SHEET_URL: copy the whole address from your sheet's browser tab.")
    print("2) Share the sheet with this email as Editor:", ROBOT_EMAIL)
    print("3) The file must be a real Google Sheet, not an .xlsx file.")
    raise SystemExit(1)

print("Connected to:", sheet.title)
print("Tabs:", [ws.title for ws in sheet.worksheets()])

stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
try:
    settings = sheet.worksheet("Settings")
except WorksheetNotFound:
    print("ERROR: There is no tab named 'Settings'. Check the Tabs list above.")
    raise SystemExit(1)

settings.update(range_name="E1:F1", values=[["Last script run", stamp]])
print("Wrote timestamp to Settings tab:", stamp)