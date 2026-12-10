# CCM Dashboard: Project Scope

## Objective
Automate continuous monitoring of 10 high-priority AWS security controls,
track their health over time, and use AI to explain failures and
recommend remediation.

## In scope
- 10 controls mapped to NIST CSF 2.0, ISO 27001:2022, and CIS AWS Foundations
- Automated daily evidence collection via AWS read-only APIs
- Green/Yellow/Red status, trend history, and issue log with aging/escalation
- AI-generated risk explanations and weekly executive summary

## Out of scope
- Automatic remediation (the tool is read-only by design)
- Multi-account or multi-cloud monitoring

## Status rules
- Green = control passes
- Yellow = control fails, open fewer than 7 days
- Red = control fails, open 7+ days, or any Critical control failing

## Escalation rules
- Critical: escalate after 3 days. High: after 7 days. Medium: after 14 days.
