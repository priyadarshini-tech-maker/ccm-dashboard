# Control Test Procedures

Each procedure describes how one control is tested, what counts as evidence and what counts as a pass.
All tests except CCM-001 are automated inquiry of the GitHub REST API with a read-only token, run daily by
GitHub Actions. They test operating effectiveness at the time of the run. Results are written to the Status
Dashboard tab of the Google Sheet. Failures open an issue that is aged and escalated by priority.

Escalation limits: Critical 3 days, High 7 days, Medium 14 days.

---

### CCM-001 - Two-factor authentication enabled on the account
- Priority / Owner / Frequency: Critical / Account Owner / Daily
- Frameworks: NIST CSF 2.0 PR.AA-03; ISO 27001:2022 A.8.5; CIS v8 6.5
- Objective: only the person who holds the second factor can sign in to the account that administers the repository.
- Risk: a stolen or reused password gives an attacker full control of the repository and its secrets.
- Test: read the account's two_factor_authentication field with GET /user. If the API does not report it, the
  owner confirms it manually in Settings > Password and authentication.
- Evidence: API field value, or the dated manual attestation noted in the Evidence column.
- Pass criteria: two-factor authentication is enabled.
- Limitation: the fine-grained token used here does not return this field, so the result is a documented manual attestation.

### CCM-002 - Default branch is protected
- Priority / Owner / Frequency: Critical / Repo Admin / Daily
- Frameworks: NIST CSF 2.0 PR.PS-06; ISO 27001:2022 A.8.32; CIS v8 16.1
- Objective: changes to the main branch go through a controlled process, not direct pushes.
- Risk: unreviewed or malicious code reaches production, and history can be rewritten.
- Test: GET /repos/{repo}/branches/{branch}/protection and GET /repos/{repo}/rules/branches/{branch}.
- Evidence: HTTP status and the rule list returned.
- Pass criteria: a branch protection rule or an active ruleset applies to the default branch.
- Limitation: tests that a rule exists, not that every rule setting is strong.

### CCM-003 - Pull request reviews required before merge
- Priority / Owner / Frequency: Critical / Repo Admin / Daily
- Frameworks: NIST CSF 2.0 PR.PS-06; ISO 27001:2022 A.8.25; CIS v8 16.1
- Objective: a second person reviews every change before it is merged.
- Risk: defects and unauthorised logic are merged without peer review.
- Test: check required_pull_request_reviews in the branch protection response, or a pull_request rule in the rulesets.
- Evidence: the protection or ruleset response.
- Pass criteria: pull request reviews are required on the default branch.
- Limitation: does not check the number of required approvers.

### CCM-004 - Secret scanning enabled
- Priority / Owner / Frequency: Critical / Security Lead / Daily
- Frameworks: NIST CSF 2.0 PR.DS-01; ISO 27001:2022 A.8.12; CIS v8 16.12
- Objective: credentials committed to the repository are detected.
- Risk: leaked tokens and keys let attackers reach other systems.
- Test: GET /repos/{repo} and read security_and_analysis.secret_scanning.status.
- Evidence: the status value.
- Pass criteria: status is "enabled".
- Limitation: tests the setting, not whether any alerts are open.

### CCM-005 - Push protection for secrets enabled
- Priority / Owner / Frequency: High / Security Lead / Daily
- Frameworks: NIST CSF 2.0 PR.DS-01; ISO 27001:2022 A.8.12; CIS v8 16.12
- Objective: pushes that contain secrets are blocked before they reach the repository.
- Risk: a secret that is pushed once stays in history and may be copied before it is found.
- Test: read security_and_analysis.secret_scanning_push_protection.status from GET /repos/{repo}.
- Evidence: the status value.
- Pass criteria: status is "enabled".
- Limitation: a user can bypass push protection with a documented reason.

### CCM-006 - Dependabot alerts enabled
- Priority / Owner / Frequency: High / Security Lead / Daily
- Frameworks: NIST CSF 2.0 ID.RA-01; ISO 27001:2022 A.8.8; CIS v8 16.5
- Objective: known vulnerabilities in third-party dependencies are identified.
- Risk: the project ships with known flaws that attackers can exploit.
- Test: GET /repos/{repo}/vulnerability-alerts. HTTP 204 means enabled and 404 means disabled.
- Evidence: the HTTP status code.
- Pass criteria: HTTP 204.
- Limitation: the test repository has no dependency files, so no alerts can appear.

### CCM-007 - No open critical or high Dependabot alerts
- Priority / Owner / Frequency: High / Engineering Lead / Daily
- Frameworks: NIST CSF 2.0 PR.PS-02; ISO 27001:2022 A.8.8; CIS v8 7.7
- Objective: serious known vulnerabilities are fixed promptly.
- Risk: critical flaws stay open and are exploited.
- Test: GET /repos/{repo}/dependabot/alerts?state=open and count alerts with severity critical or high.
- Evidence: the number of open critical and high alerts.
- Pass criteria: the count is zero. If CCM-006 fails, this control fails because it cannot be confirmed.
- Limitation: depends on CCM-006 being enabled.

### CCM-008 - Workflow token is read-only by default
- Priority / Owner / Frequency: Medium / Repo Admin / Daily
- Frameworks: NIST CSF 2.0 PR.AA-05; ISO 27001:2022 A.5.15; CIS v8 6.8
- Objective: automated workflows get only the permissions they need (least privilege).
- Risk: a compromised workflow can change code, releases or settings.
- Test: GET /repos/{repo}/actions/permissions/workflow and read default_workflow_permissions.
- Evidence: the permission value.
- Pass criteria: the value is "read".
- Limitation: a workflow file can still request wider permissions for a single job.

### CCM-009 - SECURITY.md policy file present
- Priority / Owner / Frequency: Medium / Security Lead / Daily
- Frameworks: NIST CSF 2.0 ID.RA-08; ISO 27001:2022 A.8.8; CIS v8 16.2
- Objective: outside researchers know how to report a vulnerability.
- Risk: vulnerabilities are disclosed publicly or never reported.
- Test: GET /repos/{repo}/contents/ for SECURITY.md in the root, .github and docs folders.
- Evidence: the path where the file was found.
- Pass criteria: the file exists.
- Limitation: tests that the file exists, not that the contact route works.

### CCM-010 - CODEOWNERS file present
- Priority / Owner / Frequency: Medium / Engineering Lead / Daily
- Frameworks: NIST CSF 2.0 GV.RR-02; ISO 27001:2022 A.5.2; CIS v8 16.1
- Objective: every part of the code has a named owner who reviews changes.
- Risk: changes to sensitive code are not reviewed by the right people.
- Test: GET /repos/{repo}/contents/ for CODEOWNERS in the root, .github and docs folders.
- Evidence: the path where the file was found.
- Pass criteria: the file exists.
- Limitation: tests that the file exists, not that the owners are current.
