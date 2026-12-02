# DocTrack — Document Tracking System

Django 6 + Supabase (Postgres + Storage) + Render. Implements the Document Tracking System requirements:
master data, document registration/files/search, routing, receiving, multi-level approval, release, tracking,
notifications, reports, dashboard, RBAC, audit log, lockout.

## Run locally
1. `cp .env.example .env` and fill it in (never commit `.env`). Set `DEBUG=True` for local work.
2. `pip install -r requirements.txt`
3. **If you already ran `migrate` with the old project, reset the Supabase DB first** (custom user model):
   `drop schema public cascade; create schema public;`
4. `python manage.py makemigrations accounts organization documents routing approvals releases tracking audit`
5. `python manage.py migrate`
6. `python manage.py seed_initial_data`
7. `python manage.py createsuperuser`, then in `/admin/` set your user's **Role = Administrator** and a Department.
8. `python manage.py runserver` → http://localhost:8000
9. `python manage.py test` to run the automated tests.

## First-run setup in the app (as Administrator)
Departments → Employees → Senders / Receivers → Users (assign role + department; link a Sender's user to their
Employee) → check Approval Levels (4 seeded; roles: level 1 Department Head, 2–4 Approver).
Approvals need distinct people per level (`ENFORCE_DISTINCT_APPROVERS` in settings).

## Docs
`docs/USER_MANUAL.md` · `docs/TECHNICAL.md` · `docs/DATA_DICTIONARY.md` · `docs/DEPLOYMENT.md` · `docs/TEST_PLAN.md`
