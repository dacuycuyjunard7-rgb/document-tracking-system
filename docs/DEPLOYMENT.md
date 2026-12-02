# Backup, Deployment and Security Checklist (Labs 58-62)

## Deploy to Render
1. Push to GitHub (commit the generated `*/migrations/` folders; never commit `.env`).
2. Render → New Web Service → this repo. Build command `./build.sh`. Start command `gunicorn config.wsgi`.
3. Environment: everything in `.env.example`, with `DEBUG=False` and a **new** random `SECRET_KEY`.
4. Render → New Cron Job (same repo/env): `python manage.py flag_overdue`, daily.
5. After first deploy, open the Render shell: `python manage.py createsuperuser`, then in `/admin/` give it the Administrator role.
6. Supabase: create a **private** bucket named `documents`; enable Row Level Security on every table (no policies).

## Backup and restore (Lab 58)
- Database: `pg_dump "<supabase connection string>" -Fc -f dts_$(date +%F).dump` · restore: `pg_restore -d "<target>" --clean dts_YYYY-MM-DD.dump`.
- Files: download the `documents` bucket (Supabase dashboard or `supabase` CLI) alongside each DB dump — the DB stores only paths.
- Test a restore into a scratch Supabase project and open a few documents to prove files and records match.

## Security checklist (Lab 59)
- [ ] `DEBUG=False`, unique `SECRET_KEY` in Render env only
- [ ] HTTPS only (Render), secure/HttpOnly cookies (set automatically when DEBUG is False)
- [ ] Bucket private; downloads only via signed URL after permission check
- [ ] No public sign-up; account lockout works (5 failures / 15 min)
- [ ] SQL injection: all queries use the Django ORM (no raw SQL)
- [ ] Upload validation: type whitelist + 10 MB limit + UUID file names
- [ ] RLS enabled on all tables; service key never exposed to the browser
- [ ] Try URLs of documents you should not see → expect 403 and an "Unauthorized access attempt" audit entry

## Post-deployment test (Lab 62)
Login → Register → Route → Receive → Review → Submit → Approve (all levels) → Release → Track → Report.
