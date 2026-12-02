# Technical Documentation (Lab 64)

## Architecture
Django 6 (server-rendered templates + small vanilla JS) · Supabase Postgres (database) · Supabase Storage
(private bucket for uploads) · Render (web service + daily cron job).

Apps: `accounts` (User/Role, lockout) · `organization` (departments, employees, senders, receivers, seed command) ·
`documents` (documents, files, numbering, UI) · `routing` · `approvals` · `releases` · `tracking` (status engine,
history, notifications, overdue job) · `audit` (append-only log) · `reports` · `core` (permissions, generic CRUD).

## Workflow
```
Register → Route → Receive → Under review → Submit for approval → (Level 1..N) → Approved
        → For release → Released → Completed → Archived
Return / Reject can happen at receiving or approval. Rejected → Archived only.
```
All status changes go through `tracking.services.change_status()`, which validates `TRANSITIONS`, writes
`TrackingHistory` + `AuditLog` and locks approved documents. Business rules live in the service modules
(`routing/services.py`, `approvals/services.py`, `releases/services.py`), not in views, so the six rules hold
whatever calls them:
1. No routing of unregistered documents · 2. Only authorized approvers approve · 3. No release until all approvals
complete · 4. Rejected documents are never released · 5. Every routing writes routing history · 6. Every status
change writes tracking history.

## Access control
`core/permissions.py` is the single source of truth: `visible_documents()` (Public → everyone; Confidential →
involved users + administrators; Clerk/Management see non-confidential), `can_handle`, `can_receive`, `can_decide`,
`can_release`. Files are only served through `file_download`, which checks `can_view` first and uses a
60-second Supabase signed URL.

## ERD (simplified)
```mermaid
erDiagram
  Department ||--o{ Employee : has
  Employee ||--o| Sender : is
  Department ||--o{ Receiver : has
  Role ||--o{ User : has
  Sender ||--o{ Document : submits
  DocumentType ||--o{ Document : classifies
  DocumentStatus ||--o{ Document : current
  Document ||--o{ DocumentFile : has
  Document ||--o{ Routing : routed_by
  Routing ||--o{ RoutingHistory : logs
  Document ||--o{ Approval : requires
  ApprovalLevel ||--o{ Approval : level
  Approval ||--o{ ApprovalAction : decisions
  Document ||--o{ Release : released_as
  Document ||--o{ TrackingHistory : timeline
  User ||--o{ Notification : receives
  User ||--o{ AuditLog : performs
```
Field-level detail: see `DATA_DICTIONARY.md`.

## Configuration (environment variables)
`SECRET_KEY`, `DEBUG`, `DB_NAME/USER/PASSWORD/HOST/PORT` (use the Supabase **pooler**), `SUPABASE_URL`,
`SUPABASE_SERVICE_KEY`, `SUPABASE_BUCKET`. Without the Supabase keys, uploads go to `./uploads` (development only).

## Scheduled job
`python manage.py flag_overdue` (Render Cron Job, daily) marks routings past due and notifies the holding office.
