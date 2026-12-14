# CCM Dashboard: Project Scope

## Objective
Automate continuous monitoring of 10 security controls on a GitHub repository,
track their health over time, and use AI to explain failures in plain English.

## In scope
- 10 controls mapped to NIST CSF 2.0, ISO 27001:2022 and CIS Controls v8
- Daily evidence collection through the read-only GitHub API
- Green / Yellow / Red status, History for trend charts, and an Issue Log with aging and escalation
- AI-written risk explanations, fix steps and business impact (Gemini)
- Unattended daily runs with GitHub Actions

## Out of scope
- Automatic remediation (the tool is read-only by design)
- Multi-repository and multi-cloud monitoring (an AWS connector is a possible future step)

## Status rules
- Green = control passes
- Yellow = control fails, is not Critical, and has been open fewer than 7 days
- Red = a Critical control fails, or any control has failed for 7 or more days

## Escalation rules
- Critical issues escalate after 3 days, High after 7 days, Medium after 14 days

## Known limitations
- Two-factor authentication (CCM-001) is not reported by the API for this token type, so it is a documented manual attestation
- Framework mappings are a working mapping and must be checked against the official documents
- AI-written text is generated, so it is reviewed before use
