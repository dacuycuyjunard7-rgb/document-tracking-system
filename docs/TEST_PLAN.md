# Test Plan and Bug Log (Labs 53-57)

Automated: `python manage.py test` (see `tracking/tests.py`).

| Lab | Test | Where |
|---|---|---|
| 53 Unit | Numbering, routing validation, approval rules, release rules | `RegistrationTests`, `RuleTests` |
| 54 Integration | Sender→Document→Routing→Receiver→Approval→Release→Tracking→Reports | `FullWorkflowTests` |
| 55 End-to-end | Register → route to Dean → receive → review → 4-level approval → release → complete | `test_register_to_completed` |
| 56 UAT | Run the manual script below with real users | this file |
| 57 Bugs | Record in the table below | this file |

## UAT script
1. Clerk registers "Request for Faculty Development Training" with a PDF.
2. Clerk routes it to the Dean's office, due in 3 days.
3. Dean's receiver receives it, starts review, submits for approval.
4. Approvers 1–4 approve in order (try approving out of order and as the wrong role — both must be refused).
5. Clerk releases it to HR; HR acknowledges; clerk completes it.
6. Check the document page timeline, the Routing/Approval/Release reports, and the dashboard counts.

## Bug log
| Bug ID | Module | Problem | Severity | Correction | Status |
|---|---|---|---|---|---|
| BUG-001 | | | | | |
