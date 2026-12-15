# Continuous Controls Monitoring (CCM) Dashboard

An automated GRC project. Every day it checks 10 security controls on a GitHub repository, scores them Green / Yellow / Red, tracks how long each failure stays open, and uses AI to explain the risk and the fix in plain English. It runs unattended on GitHub Actions.

**Live dashboard (view only):** https://docs.google.com/spreadsheets/d/1es6fx93tDcFX6OJ6Xofj-ZHAqhc4WgajDKb3xb0D56g/edit?usp=sharing

## What it does

- Reads real settings from the GitHub API with a read-only token
- Marks each control Pass or Fail and records the evidence
- Opens an issue when a control fails, keeps ageing it, and escalates by priority
- Closes the issue automatically when the control passes
- Keeps a daily History log that feeds the trend chart
- Writes risk explanations, fix steps and business impact with Gemini

## How it works

    GitHub Actions (daily, 08:00 IST)
      -> check_github.py     reads the GitHub API, writes Pass/Fail + evidence to Google Sheets
      -> update_tracking.py  opens/closes issues, adds History rows
      -> ai_summary.py       Gemini writes the explanations
      -> Google Sheet        sheet formulas turn results into Green/Yellow/Red, ages and escalation

## The 10 controls

| ID | Control | NIST CSF 2.0 | ISO 27001:2022 | CIS v8 | Priority |
|---|---|---|---|---|---|
| CCM-001 | Two-factor authentication enabled | PR.AA-03 | A.8.5 | 6.5 | Critical |
| CCM-002 | Default branch is protected | PR.PS-06 | A.8.32 | 16.1 | Critical |
| CCM-003 | Pull request reviews required | PR.PS-06 | A.8.25 | 16.1 | Critical |
| CCM-004 | Secret scanning enabled | PR.DS-01 | A.8.12 | 16.12 | Critical |
| CCM-005 | Push protection for secrets enabled | PR.DS-01 | A.8.12 | 16.12 | High |
| CCM-006 | Dependabot alerts enabled | ID.RA-01 | A.8.8 | 16.5 | High |
| CCM-007 | No open critical or high Dependabot alerts | PR.PS-02 | A.8.8 | 7.7 | High |
| CCM-008 | Workflow token is read-only by default | PR.AA-05 | A.5.15 | 6.8 | Medium |
| CCM-009 | SECURITY.md present | ID.RA-08 | A.8.8 | 16.2 | Medium |
| CCM-010 | CODEOWNERS present | GV.RR-02 | A.5.2 | 16.1 | Medium |
## Rules

- **Green:** control passes
- **Yellow:** a non-Critical control fails for fewer than 7 days
- **Red:** a Critical control fails, or any control fails for 7 or more days
- **Escalation:** Critical after 3 days, High after 7, Medium after 14

## Design decisions

- **Checks are plain code, not AI.** Results must be repeatable and provable for an auditor.
- **AI only explains.** The weekly summary numbers are calculated in Python, so the AI cannot change them.
- **Read-only by design.** The token can look but never change anything.
- **No secrets in the repo.** Keys live in GitHub Actions secrets and a local folder outside the project.

## Limitations

- Two-factor authentication (CCM-001) is not reported by the API for this token type, so it is a documented manual attestation.
- The framework mappings are a working mapping and need checking against the official documents.
- AI-written text is generated and should be reviewed.
- The monitored target is a test repository with deliberately weak settings.

## Tech

Python, GitHub REST API, Google Sheets API, Gemini API, GitHub Actions.

## Repository layout

- `src/` Python scripts
- `data/controls.csv` control inventory
- `docs/` scope and the dashboard design workbook
- `.github/workflows/daily-ccm.yml` daily automation
- `src/create_risk_register.py` builds the Risk Register tab (risk rating, treatment and exceptions)

## Screenshots

![Dashboard](docs/screenshots/6-dashboard.png)
![Status dashboard](docs/screenshots/1-status-dashboard.png)
![Issue log](docs/screenshots/2-issue-log.png)
![AI summary](docs/screenshots/3-ai-summary.png)
![Risk register](docs/screenshots/4-risk-register.png)
![Daily GitHub Actions runs](docs/screenshots/5-actions-runs.png)
