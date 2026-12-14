import json
import os
from datetime import date
from pathlib import Path

import gspread
import requests
from google.oauth2.service_account import Credentials
from gspread.exceptions import SpreadsheetNotFound, WorksheetNotFound

GITHUB_TOKEN_FILE = r"D:\secrets\gh_token.txt"
SHEETS_KEY_FILE = r"D:\secrets\ccm-sheets-key.json"
SHEET_URL = "https://docs.google.com/spreadsheets/d/1es6fx93tDcFX6OJ6Xofj-ZHAqhc4WgajDKb3xb0D56g/edit"
REPO = "priyadarshini-tech-maker/ccm-test-repo"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

# The API may not report 2FA for this kind of token. If so, this manual check is used.
# Set to False if two-factor authentication is NOT enabled on your account.
MANUAL_2FA_CONFIRMED = True

token = os.environ.get("GH_AUDIT_TOKEN", "").strip()
try:
    if not token:
        token = Path(GITHUB_TOKEN_FILE).read_text(encoding="utf-8-sig").strip()
except FileNotFoundError:
    print("ERROR: Token file not found:", GITHUB_TOKEN_FILE)
    print("Run: dir D:\\secrets   and check the exact file name.")
    raise SystemExit(1)

HEADERS = {
    "Authorization": f"Bearer {token}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


def api(path, params=None):
    try:
        r = requests.get("https://api.github.com" + path, headers=HEADERS, params=params, timeout=30)
    except requests.RequestException as e:
        print("Network error:", e)
        return None, None
    try:
        body = r.json() if r.content else None
    except ValueError:
        body = None
    return r.status_code, body


code, repo = api(f"/repos/{REPO}")
if code == 401:
    print("ERROR: GitHub rejected the token (401). Check the token file or create a new token.")
    raise SystemExit(1)
if code != 200:
    print(f"ERROR: Cannot read {REPO} (HTTP {code}). Check the repo name and the token's repository access.")
    raise SystemExit(1)

branch = repo["default_branch"]
sa = repo.get("security_and_analysis") or {}


def status_of(feature):
    return (sa.get(feature) or {}).get("status")


def file_exists(paths):
    for p in paths:
        c, _ = api(f"/repos/{REPO}/contents/{p}")
        if c == 200:
            return p
    return None


# ---- Fetch protection data once ----
prot_code, prot = api(f"/repos/{REPO}/branches/{branch}/protection")
rules_code, rules = api(f"/repos/{REPO}/rules/branches/{branch}")
has_rules = isinstance(rules, list) and len(rules) > 0
results = {}

# CCM-001 two-factor authentication
_, user = api("/user")
tfa = user.get("two_factor_authentication") if isinstance(user, dict) else None
if tfa is True:
    results["CCM-001"] = ("Pass", "API reports two_factor_authentication = true")
elif tfa is False:
    results["CCM-001"] = ("Fail", "API reports two-factor authentication is OFF")
elif MANUAL_2FA_CONFIRMED:
    results["CCM-001"] = ("Pass", "Manual attestation: 2FA confirmed in account settings (API did not report it)")
else:
    results["CCM-001"] = ("Fail", "2FA could not be verified")

# CCM-002 branch protection
if prot_code == 200 or has_rules:
    results["CCM-002"] = ("Pass", f"Branch '{branch}' has protection or a ruleset")
elif prot_code == 404:
    results["CCM-002"] = ("Fail", f"No branch protection or ruleset on '{branch}'")
else:
    results["CCM-002"] = ("Fail", f"Could not verify branch protection (HTTP {prot_code})")

# CCM-003 pull request reviews
pr_rule = has_rules and any(r.get("type") == "pull_request" for r in rules)
if (prot_code == 200 and isinstance(prot, dict) and "required_pull_request_reviews" in prot) or pr_rule:
    results["CCM-003"] = ("Pass", "Pull request reviews are required")
else:
    results["CCM-003"] = ("Fail", "Pull request reviews are not required")

# CCM-004 / CCM-005 secret scanning and push protection
s = status_of("secret_scanning")
results["CCM-004"] = ("Pass" if s == "enabled" else "Fail", f"secret_scanning status = {s or 'not reported'}")
s = status_of("secret_scanning_push_protection")
results["CCM-005"] = ("Pass" if s == "enabled" else "Fail", f"push protection status = {s or 'not reported'}")

# CCM-006 Dependabot alerts enabled
va_code, _ = api(f"/repos/{REPO}/vulnerability-alerts")
dependabot_on = va_code == 204
if dependabot_on:
    results["CCM-006"] = ("Pass", "Dependabot alerts are enabled")
elif va_code == 404:
    results["CCM-006"] = ("Fail", "Dependabot alerts are disabled")
else:
    results["CCM-006"] = ("Fail", f"Could not verify Dependabot alerts (HTTP {va_code})")

# CCM-007 no open critical or high alerts
if not dependabot_on:
    results["CCM-007"] = ("Fail", "Cannot confirm: Dependabot alerts are not enabled")
else:
    a_code, alerts = api(f"/repos/{REPO}/dependabot/alerts", {"state": "open", "per_page": 100})
    if a_code == 200 and isinstance(alerts, list):
        bad = [a for a in alerts if (a.get("security_advisory") or {}).get("severity") in ("critical", "high")]
        results["CCM-007"] = ("Pass" if not bad else "Fail", f"{len(bad)} open critical/high alerts")
    else:
        results["CCM-007"] = ("Fail", f"Could not read alerts (HTTP {a_code})")

# CCM-008 workflow token permissions
w_code, w = api(f"/repos/{REPO}/actions/permissions/workflow")
if w_code == 200 and isinstance(w, dict):
    dwp = w.get("default_workflow_permissions")
    results["CCM-008"] = ("Pass" if dwp == "read" else "Fail", f"default_workflow_permissions = {dwp}")
else:
    results["CCM-008"] = ("Fail", f"Could not read workflow permissions (HTTP {w_code})")

# CCM-009 / CCM-010 policy files
f = file_exists(["SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md"])
results["CCM-009"] = ("Pass" if f else "Fail", f"Found {f}" if f else "No SECURITY.md file")
f = file_exists(["CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS"])
results["CCM-010"] = ("Pass" if f else "Fail", f"Found {f}" if f else "No CODEOWNERS file")

# ---- Show results in the terminal ----
print(f"\nChecked {REPO} (default branch: {branch})\n")
for cid in sorted(results):
    print(f"{cid}  {results[cid][0]:4}  {results[cid][1]}")

# ---- Write results to the Google Sheet ----
if os.environ.get("GOOGLE_SHEETS_KEY_JSON"):
    creds = Credentials.from_service_account_info(
        json.loads(os.environ["GOOGLE_SHEETS_KEY_JSON"]), scopes=SCOPES)
else:
    creds = Credentials.from_service_account_file(SHEETS_KEY_FILE, scopes=SCOPES)
client = gspread.authorize(creds)
try:
    ws = client.open_by_url(SHEET_URL).worksheet("Status Dashboard")
except (SpreadsheetNotFound, WorksheetNotFound):
    print("ERROR: Cannot open the 'Status Dashboard' tab.")
    raise SystemExit(1)

ids = ws.col_values(1)[1:]
missing = [i for i in ids if i not in results]
if missing:
    print("ERROR: These IDs are in the sheet but have no check:", missing)
    raise SystemExit(1)

today = date.today().isoformat()
last = len(ids) + 1
ws.batch_update(
    [
        {"range": f"D2:D{last}", "values": [[results[i][0]] for i in ids]},
        {"range": f"G2:G{last}", "values": [[today] for _ in ids]},
        {"range": f"H2:H{last}", "values": [[results[i][1]] for i in ids]},
    ],
    value_input_option="USER_ENTERED",
)
passed = sum(1 for i in ids if results[i][0] == "Pass")
print(f"\nSheet updated on {today}: {passed} passed, {len(ids) - passed} failed.")
