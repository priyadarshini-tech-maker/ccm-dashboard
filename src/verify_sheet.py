import gspread
from google.oauth2.service_account import Credentials

KEY = r"D:\secrets\ccm-sheets-key.json"
URL = "https://docs.google.com/spreadsheets/d/1es6fx93tDcFX6OJ6Xofj-ZHAqhc4WgajDKb3xb0D56g/edit"
creds = Credentials.from_service_account_file(KEY, scopes=["https://www.googleapis.com/auth/spreadsheets.readonly"])
sh = gspread.authorize(creds).open_by_url(URL)

print("Sheet:", sh.title)
print("\n-- Dashboard cards (Total, Green, Yellow, Red, Compliance, Open, Escalated)")
print(sh.worksheet("Dashboard").get("B5:H5"))
print(sh.worksheet("Dashboard").get("B2")[0][0][:110])

print("\n-- Control Inventory (first 3)")
for r in sh.worksheet("Control Inventory").get_all_values()[1:4]:
    print(r[0], "|", r[1], "|", r[5])

print("\n-- Status Dashboard")
for r in sh.worksheet("Status Dashboard").get_all_values()[1:]:
    print(r[0], r[2], r[3], "days:", r[4], r[5], r[6])

print("\n-- Issue Log")
for r in sh.worksheet("Issue Log").get_all_values()[1:]:
    if r and r[0]:
        print(r[0], r[1], r[3], "opened", r[4], r[6], "age", r[7], "limit", r[8], r[9])

h = sh.worksheet("History").get_all_values()[1:]
h = [r for r in h if r and r[0]]
print("\n-- History rows:", len(h), "| dates:", sorted({r[0] for r in h}))
